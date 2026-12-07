from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

def predict_sentiment(text):
    text_lower = str(text).lower()
    
    # 1. الأولوية القصوى للاستفسارات والطلبات (حتى لو فيه شكر في الآخر)
    request_phrases = ["inquiry", "password change", "invoice", "copy of", "information", 
                       "question", "evaluate", "webhook", "integrate", "api", "contact number", 
                       "change my phone", "cancel", "would like to know", "can we", "how to", 
                       "logs", "traffic", "understand", "guide", "review", "no errors", "export", 
                       "documentation", "steps"]
    
    if any(phrase in text_lower for phrase in request_phrases):
        # لو فيه شكر صريح جداً مع الكلام الاستفساري، يبقى Positive
        if ("thank" in text_lower or "thanks" in text_lower) and not any(word in text_lower for word in ["issue", "problem", "error"]):
            return "positive", 0.90
        # غير كده، هو مجرد استفسار، يبقى Neutral
        return "neutral", 0.7
        
    # 2. لو فيه شكر صريح (بس مش استفسار) -> Positive
    if ("thank" in text_lower or "thanks" in text_lower or "great job" in text_lower) and not any(word in text_lower for word in ["refund", "complain", "angry", "worst"]):
        return "positive", 0.95

    # 3. كلمات سلبية قوية -> Negative
    strong_negative = ["crash", "down", "locked", "cannot access", "urgent", "breach", "overcharged", "charged", "fail"]
    if any(word in text_lower for word in strong_negative):
        return "negative", 0.95
    
    # 4. كلمات سلبية عادية -> Negative
    if any(word in text_lower for word in ["issue", "problem", "unable", "slow", "delay"]):
        return "negative", 0.85
        
    # 5. كلمات إيجابية -> Positive
    if any(word in text_lower for word in ["great", "excellent", "perfect", "happy", "appreciate"]):
        return "positive", 0.95
    
    # 6. VADER
    score = analyzer.polarity_scores(text)['compound']
    if score >= 0.15:
        return "positive", round(score, 4)
    elif score <= -0.15:
        return "negative", round(abs(score), 4)
    else:
        return "neutral", 0.5

def get_ticket_sentiment(text):
    label, conf = predict_sentiment(text)
    return {"sentiment": label, "confidence": conf}