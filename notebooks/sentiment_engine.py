from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

negative_keywords = ["crash", "down", "locked", "cannot access", "urgent", "breach", 
                     "issue", "problem", "unable", "slow", "failing", "error", 
                     "delay", "inconvenience", "disruption", "frustrated", "fail", "stop",
                     "mistake", "wrong", "incorrect", "misspelled", "typo", "not working",
                     "unresolved", "keep", "keeps"]

positive_keywords = ["great", "excellent", "perfect", "happy", "appreciate"]

def predict_sentiment(text):
    text_lower = str(text).lower()
    
    # 1. لو فيه شكر صريح جداً (حتى لو فيه مشكلة)، يبقى Positive
    if ("thank" in text_lower or "thanks" in text_lower or "great job" in text_lower) and not any(word in text_lower for word in ["refund", "complain", "angry", "worst"]):
        return "positive", 0.95
    
    # 2. لو فيه كلمات سلبية قوية (زي charge, overcharged, crash)، يبقى Negative
    strong_negative = ["crash", "down", "locked", "cannot access", "urgent", "breach", "overcharged", "charged", "error", "fail"]
    if any(word in text_lower for word in strong_negative):
        return "negative", 0.95
    

        # 3. لو فيه طلب بسيط، Neutral
    request_phrases = ["password change", "invoice", "copy of", "information", "question", "evaluate",
                        "webhook", "integrate", "api", "contact number", "change my phone", "cancel",
                        "would like to know", "can we", "how to", "logs", "traffic", "understand"]
    if any(phrase in text_lower for phrase in request_phrases):
        return "neutral", 0.7
        
    # 4. كلمات سلبية عادية
    if any(word in text_lower for word in ["issue", "problem", "unable", "slow", "delay"]):
        return "negative", 0.85
        
    # 5. كلمات إيجابية
    if any(word in text_lower for word in ["great", "excellent", "perfect", "happy", "appreciate"]):
        return "positive", 0.95
    
    # 6. VADER
        # 6. VADER (مع توسيع النطاق المحايد)
    score = analyzer.polarity_scores(text)['compound']
    
    # توسيع النطاق المحايد ليمتص الأسئلة الاستفسارية
    if score >= 0.15:
        return "positive", round(score, 4)
    elif score <= -0.15:
        return "negative", round(abs(score), 4)
    else:
        return "neutral", 0.5
# دالة الربط اللي ai_integration.py محتاجها
def get_ticket_sentiment(text):
    label, conf = predict_sentiment(text)
    return {"sentiment": label, "confidence": conf}