from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# Initialize the VADER analyzer
analyzer = SentimentIntensityAnalyzer()

def predict_sentiment(text):
    text_lower = str(text).lower()
    
    # 1. Highest priority: Explicit gratitude = Positive
    gratitude_phrases = ["thank", "thanks", "great job", "amazing service", "excellent", "best support"]
    if any(phrase in text_lower for phrase in gratitude_phrases):
        # Exclude cases with explicit complaints
        if not any(neg in text_lower for neg in ["refund", "complain", "angry", "worst", "terrible"]):
            return "positive", 0.95

    # 2. Inquiries and simple requests = Neutral
    request_phrases = ["inquiry", "information", "question", "how to", "api access", "documentation", "guide", 
                       "review", "checking", "evaluating", "understand", "clarify", "export", "logs", "traffic", 
                       "gdpr", "compliance", "contact number", "update billing", "password change"]
    if any(phrase in text_lower for phrase in request_phrases):
        return "neutral", 0.7

    # 3. Critical issues and strong negative keywords = Negative
    strong_negative = ["crash", "down", "locked", "cannot access", "urgent", "breach", "overcharged", 
                       "charged", "fail", "error", "incorrect", "discrepancy", "broken", "wrong", 
                       "issue", "problem"]
    if any(word in text_lower for word in strong_negative):
        return "negative", 0.95

    # 4. VADER as a fallback
    score = analyzer.polarity_scores(text)['compound']
    if score >= 0.15:
        return "positive", round(score, 4)
    elif score <= -0.15:
        return "negative", round(abs(score), 4)
    else:
        return "neutral", 0.5

def get_ticket_sentiment(text):
    """Wrapper function for easy integration."""
    label, conf = predict_sentiment(text)
    return {"sentiment": label, "confidence": conf}
