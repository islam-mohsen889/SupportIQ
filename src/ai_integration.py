
import pandas as pd
import joblib
import json
import torch
from transformers import pipeline

BASE = "/content/drive/MyDrive/SupportIQ/models"

# Load Ticket Type Model
ticket_type_model = joblib.load(
    f"{BASE}/ticket_type/ticket_type_model.pkl"
)

# Load Priority Model
priority_model = joblib.load(
    f"{BASE}/priority/priority_model.pkl"
)

# Load Priority Metadata
with open(f"{BASE}/priority/priority_model_meta.json") as f:
    priority_meta = json.load(f)

# Load Horizon Sentiment Model
device = 0 if torch.cuda.is_available() else -1

sentiment_pipeline = pipeline(
    "sentiment-analysis",
    model="Horizon-Labs/multilingual-sentiment-base",
    device=device
)


def predict_ticket(text, queue="Customer Service"):

    # Ticket Type
    ticket_type = ticket_type_model.predict([text])[0]

    # Priority
    priority_input = pd.DataFrame([{
        "text": text,
        "type": ticket_type,
        "queue": queue
    }])

    priority = priority_model.predict(priority_input)[0]

    # Sentiment
    sentiment_result = sentiment_pipeline(
        text,
        truncation=True,
        max_length=256
    )[0]

    return {
        "ticket_type": ticket_type,
        "priority": priority,
        "sentiment": sentiment_result["label"].lower(),
        "sentiment_confidence": round(
            sentiment_result["score"], 4
        )
    }
