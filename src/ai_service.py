"""Single entry point that connects the trained models to the application.

analyze_ticket() returns ticket type, priority and sentiment for ONE new ticket.
 - Ticket type  : models/ticket_type/ticket_type_model.pkl   (scikit-learn pipeline)
 - Priority     : models/priority_model.pkl                  (receives the PREDICTED type + a queue)
 - Sentiment    : Hugging Face RoBERTa if `transformers`+`torch` are installed, otherwise VADER
                  (`pip install vaderSentiment`). If neither is installed it is left empty (never faked).
 - Confidence   : the weaker of the type and priority confidences. The SVM models only output scores, so
                  scores are converted with a softmax calibrated to each model's held-out accuracy.
A failure in any model never blocks ticket creation.
"""
from __future__ import annotations
import json, os, warnings
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
DEFAULT_QUEUE = "Customer Service"          # used when the ticket has no queue yet
SENTIMENT_MODEL = "cardiffnlp/twitter-roberta-base-sentiment-latest"

TYPES = ["Change", "Incident", "Problem", "Request"]
PRIORITIES = ["Low", "Medium", "High"]
SENTIMENTS = ["Negative", "Neutral", "Positive"]


def clean_text(s: str) -> str:
    return " ".join(str(s or "").lower().split())


@lru_cache(maxsize=1)
def _type_model():
    return joblib.load(MODELS / "ticket_type" / "ticket_type_model.pkl")


@lru_cache(maxsize=1)
def _priority_model():
    return joblib.load(MODELS / "priority_model.pkl")


import threading
import numpy as np

_lock = threading.Lock()
# One shared state dict: roberta (pipeline), roberta_failed, vader (analyzer), vader_failed
_state = {"roberta": None, "roberta_failed": False, "vader": None, "vader_failed": False}

# The SVM models give scores, not probabilities. Scores are turned into a confidence with a softmax whose
# sharpness (k) was calibrated so that the AVERAGE confidence equals each model's held-out accuracy
# (type 0.90, priority 0.70). It is a calibrated estimate of how sure the model is, not a guarantee.
TYPE_K, PRIORITY_K = 1.6, 1.37


def _svm_confidence(model, X, label, k):
    try:
        if hasattr(model, "predict_proba"):
            proba = model.predict_proba(X)[0]
        else:
            z = np.asarray(model.decision_function(X))[0] * k
            e = np.exp(z - z.max()); proba = e / e.sum()
        return float(proba[list(model.classes_).index(label)])
    except Exception:
        return None


def _sentiment_roberta(text):
    if _state["roberta_failed"]:
        return None
    try:
        with _lock:
            if _state["roberta"] is None:
                from transformers import pipeline          # optional heavy dependency
                _state["roberta"] = pipeline("sentiment-analysis", model=SENTIMENT_MODEL)
        out = _state["roberta"]([text], truncation=True, max_length=256)[0]
        return str(out["label"]).title(), float(out["score"]), "roberta"
    except Exception:
        _state["roberta_failed"] = True                    # never retry (or re-download) on every ticket
        return None


def _sentiment_vader(text):
    """Light fallback (pure Python, no download): VADER compound score."""
    if _state["vader_failed"]:
        return None
    try:
        with _lock:
            if _state["vader"] is None:
                from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
                _state["vader"] = SentimentIntensityAnalyzer()
        c = _state["vader"].polarity_scores(text)["compound"]
        label = "Positive" if c >= 0.05 else "Negative" if c <= -0.05 else "Neutral"
        return label, (abs(c) if label != "Neutral" else 1 - abs(c)), "vader"
    except Exception:
        _state["vader_failed"] = True
        return None


def _sentiment(text: str):
    """Return (label, confidence, engine). Best available engine: RoBERTa, then VADER, else (None, None, None)."""
    if os.environ.get("SUPPORTIQ_SENTIMENT", "on").lower() == "off":
        return None, None, None
    return _sentiment_roberta(text) or _sentiment_vader(text) or (None, None, None)


def sentiment_available() -> bool:
    return _sentiment(" ")[0] is not None


def analyze_ticket(subject: str, description: str, queue: str | None = None) -> dict | None:
    """Predict type, priority and sentiment. Returns None if the core models cannot run.
    'confidence' = the weaker of the type and priority confidences."""
    text = clean_text(f"{subject} {description}")
    try:
        tmodel, pmodel = _type_model(), _priority_model()
        ticket_type = str(tmodel.predict([text])[0])
        frame = pd.DataFrame([{"text": text, "type": ticket_type, "queue": queue or DEFAULT_QUEUE}])
        priority = str(pmodel.predict(frame)[0])
    except Exception:
        return None
    sentiment, s_conf, engine = _sentiment(text)
    confs = [c for c in (_svm_confidence(tmodel, [text], ticket_type, TYPE_K),
                         _svm_confidence(pmodel, frame, priority, PRIORITY_K)) if c is not None]
    return {"ticket_type": ticket_type, "predicted_priority": priority, "sentiment": sentiment,
            "sentiment_confidence": s_conf, "confidence": min(confs) if confs else None,
            "model_version": f"type:svm priority:svm sentiment:{engine or 'none'}", "queue_assumed": queue is None}


def warm_up():
    """Load every model once, in the background, so the first real ticket is fast."""
    try:
        _type_model(); _priority_model(); _sentiment("warm up")
    except Exception:
        pass
