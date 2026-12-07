"""Single entry point that connects the trained models to the application."""

from __future__ import annotations
import os
import sys
import json
import warnings
from pathlib import Path
import pandas as pd
import joblib

TYPES = ["Change", "Incident", "Problem", "Request"]
PRIORITIES = ["Low", "Medium", "High"]
SENTIMENTS = ["Negative", "Neutral", "Positive"]

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# load models
from ai_integration import predict_ticket as integration_predict

def warm_up():
    """Load every model once, in the background, so the first real ticket is fast."""
    try:
        
        joblib.load(MODELS / "priority_model.pkl")
        joblib.load(MODELS / "ticket_type" / "ticket_type_model.pkl")
    except Exception as e:
        print(f"Warning: Could not warm up models: {e}")

def analyze_ticket(subject: str, description: str, queue: str | None = None) -> dict | None:
    """Predict type, priority and sentiment using the unified integration module."""
    try:
        # use integration_predict to get the pridictions
        result = integration_predict(subject, description, queue or "Customer Service")
        

        ticket_type = result.get("type", "Unknown") 
        
        return {
            "ticket_type": ticket_type,
            "predicted_priority": result["priority"], 
            "sentiment": result["sentiment"],         
            "sentiment_confidence": result["sentiment_confidence"],
            "confidence": result["sentiment_confidence"], 
            "model_version": "type:svm priority:svm+rules sentiment:vader+rules",
            "queue_assumed": queue is None
        }
    except Exception as e:
        print(f"Error in analyze_ticket: {e}")
        return None