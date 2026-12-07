"""Single entry point that connects the trained models to the application."""
from __future__ import annotations
import os
import sys
import warnings
from pathlib import Path
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

# Add base path
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ai_integration import predict_ticket as integration_predict

# These are required by the UI
TYPES = ["Change", "Incident", "Problem", "Request"]
PRIORITIES = ["Low", "Medium", "High"]
SENTIMENTS = ["Negative", "Neutral", "Positive"]

def warm_up():
    # Empty function just to prevent errors if called
    pass

def analyze_ticket(subject: str, description: str, queue: str | None = None) -> dict | None:
    """Predict type, priority and sentiment using the unified integration module."""
    try:
        result = integration_predict(subject, description, queue or "Customer Service")
        return {
            "ticket_type": result.get("type", "Request"),
            "predicted_priority": result["priority"],
            "sentiment": result["sentiment"],
            "sentiment_confidence": result["sentiment_confidence"],
            "confidence": result["sentiment_confidence"],
            "model_version": "type:rules priority:rules sentiment:vader+rules",
            "queue_assumed": queue is None
        }
    except Exception as e:
        print(f"Error in analyze_ticket: {e}")
        return None
