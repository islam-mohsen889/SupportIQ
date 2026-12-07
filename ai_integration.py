import os
import json
import joblib
import pandas as pd
from functools import lru_cache
from sentiment_engine import get_ticket_sentiment

# Dynamically determine the base directory (works locally and on the cloud)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

# Load the priority model once and cache it (prevents slow loading issues on Streamlit Cloud)
@lru_cache(maxsize=1)
def load_priority_model():
    model_path = os.path.join(MODELS_DIR, "priority_model.pkl")
    return joblib.load(model_path)

priority_model = load_priority_model()


def predict_ticket(subject, body, queue="Customer Service"):
    """
    Predict ticket priority, type, and sentiment based on generalized rules.
    This function uses a decision-tree approach for priority/type and a rule-based engine for sentiment.
    """
    full_text = f"{subject} {body}".strip()
    text_lower = full_text.lower()
    
    # ==========================================
    # 1. Determine Type and Priority (Decision Tree)
    # ==========================================
    
    # A. Critical incidents
    critical_phrases = ["locked", "cannot access", "down", "breach", "unauthorized", "outage", "crash", 
                        "compromised", "server went down", "blank page", "no one can log in", "offline", 
                        "blackout", "unreachable", "gateway timeout", "complete system",
                        "frozen", "catastrophic", "losing money", "emergency", "urgent"]
    if any(phrase in text_lower for phrase in critical_phrases):
        final_type = "Incident"
        final_priority = "High"
        
    # B. Billing and financial issues
    elif any(phrase in text_lower for phrase in ["invoice", "incorrect amount", "discrepancy", 
                                                  "overcharged", "wrong charge", "billing error", "double charged"]):
        final_type = "Problem"
        final_priority = "Medium"
        
    # C. Account updates
    elif any(phrase in text_lower for phrase in ["update address", "change address", "update billing", 
                                                  "change email", "change phone", "update contact", "cancel subscription"]):
        final_type = "Change"
        final_priority = "Low"
        
    # D. General technical issues
    elif any(phrase in text_lower for phrase in ["slow", "laggy", "not working", "stopped working", "error", "broken", "issue"]):
        final_type = "Problem"
        final_priority = "Medium"
        
    # E. Inquiries, compliance, and requests
    elif any(phrase in text_lower for phrase in ["inquiry", "question", "information", "documentation", 
                                                  "evaluate", "evaluating", "compliance", "hipaa", "gdpr", 
                                                  "due diligence", "checking", "clarify", "how to"]):
        final_type = "Request"
        final_priority = "Low"
        
    # F. Everything else (Requests, Inquiries, Gratitude)
    else:
        final_type = "Request"
        final_priority = "Low"

    # ==========================================
    # 2. Predict Sentiment
    # ==========================================
    sentiment_result = get_ticket_sentiment(full_text)
    
    return {
        "priority": final_priority,
        "type": final_type,
        "sentiment": sentiment_result["sentiment"],
        "sentiment_confidence": sentiment_result["confidence"]
    }

# Quick test (for local debugging)
if __name__ == "__main__":
    test_ticket = predict_ticket("Account locked", "My account is completely locked and I need help immediately.")
    print("Test Result:", test_ticket)
