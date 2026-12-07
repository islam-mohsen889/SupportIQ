import os
import json
import joblib
import pandas as pd
from sentiment_engine import get_ticket_sentiment

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

# load the priority model

priority_model = joblib.load(os.path.join(MODELS_DIR, "priority_model.pkl"))

def post_process_priority(text, raw_priority):
    text_lower = str(text).lower()
    
    # 1.high priority
    critical_phrases = ["locked", "cannot access", "down", "breach", "unauthorized", 
                        "outage", "crash", "suspicious login", "compromised", "server went down",
                        "completely blank", "no one can log in", "disaster", "offline", "locked out",
                        "blackout", "unreachable", "gateway timeout"]
    if any(phrase in text_lower for phrase in critical_phrases):
        return "High"
        
    # 2. low priority
    thank_phrases = ["thank you", "thanks", "great job", "amazing service", "love the new", "excellent"]
    if any(phrase in text_lower for phrase in thank_phrases):
        if not any(problem in text_lower for problem in ["crash", "error", "fail", "issue", "wrong"]):
            return "Low"

   
    request_phrases = ["update billing", "update address", "change address", "new house", 
                       "question about", "refund policy", "change my email", "update my primary email",
                       "change my phone", "api access", "premium", "evaluating", "contact number"]
    if any(phrase in text_lower for phrase in request_phrases):
        return "Low"

    # 4. inquiry phrases
    inquiry_phrases = ["seeking clarification", "would like to know", "due diligence", 
                       "documentation", "gdpr", "compliance", "how to", "integrate"]
    critical_words = ["down", "crash", "locked", "breach", "urgent", "unable to access"]
    
    if any(phrase in text_lower for phrase in inquiry_phrases):
        if not any(word in text_lower for word in critical_words):
            return "Low"
        
    return raw_priority

def predict_ticket(subject, body, queue="Customer Service"):
    full_text = f"{subject} {body}".strip()
    
    # 1. predict piority
    priority_input = pd.DataFrame([{
        "text": full_text.lower(),
        "type": "unknown", 
        "queue": queue
    }])
    
    raw_priority = priority_model.predict(priority_input)[0]
    final_priority = post_process_priority(full_text, raw_priority)
    
    # 2. predict sentiment
    sentiment_result = get_ticket_sentiment(full_text)
    
    # 3. correct the type (Type) based on the rules
    text_lower = full_text.lower()
    
    if any(word in text_lower for word in ["thank you", "thanks", "great job", "love", "excellent", "amazing"]):
        final_type = "Request"
    elif any(word in text_lower for word in ["question", "ask", "api access", "premium", "evaluating", "information", "refund policy", "checking", "integrate", "api", "how to", "logs", "traffic", "understand", "gdpr", "clarification", "documentation", "seeking", "inquiry"]):
        final_type = "Request"
    elif any(word in text_lower for word in ["blank", "crash", "not responding", "locked", "offline", "unable to access", "blackout", "outage", "down", "gateway timeout"]):
        final_type = "Incident"
    elif any(word in text_lower for word in ["update", "change", "modify", "address", "billing", "cancel"]):
        final_type = "Change"
    elif any(word in text_lower for word in ["wrong", "error", "issue", "problem", "charge", "double", "broken"]):
        final_type = "Problem"
    else:
        final_type = "Problem" 
    
    return {
        "priority": final_priority,
        "type": final_type,
        "sentiment": sentiment_result["sentiment"],
        "sentiment_confidence": sentiment_result["confidence"]
    }

if __name__ == "__main__":
    result = predict_ticket("Account locked", "My account is completely locked and I need help immediately.")
    print("Test Result:", result)
