"""Use the trained priority model from the terminal.

Examples:
  python src/predict.py --subject "Refund" --description "I was charged twice, need it fixed now"
  python predict.py --subject "Login" --description "Cannot sign in" --type Incident --queue "Technical Support"
"""
import argparse, json, re
from pathlib import Path

import joblib
import pandas as pd

BASE = Path(__file__).resolve().parents[1]   # project root (models/ lives there)
model = joblib.load(BASE / "models" / "priority_model.pkl")
meta = json.load(open(BASE / "models" / "priority_model_meta.json"))


def clean_text(s):
    s = re.sub(r"\{[^}]*\}", " ", str(s).lower())
    s = re.sub(r"[^a-z0-9\s']", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm(c):
    return re.sub(r"[^a-z0-9]", "", str(c).lower())


ap = argparse.ArgumentParser()
ap.add_argument("--subject", default="")
ap.add_argument("--description", default="")
ap.add_argument("--type", dest="ticket_type")   # Incident / Request / Problem / Change
ap.add_argument("--queue")                      # e.g. "Technical Support"
ap.add_argument("--product")
ap.add_argument("--channel")
ap.add_argument("--age", type=float)
a = ap.parse_args()

given = {"type": a.ticket_type, "queue": a.queue, "product": a.product, "channel": a.channel, "age": a.age}
row = {"text": clean_text(f"{a.subject} {a.description}")}
for col in meta["cat_cols"] + meta["num_cols"]:
    key = next((k for k in given if norm(k) in norm(col)), None)
    row[col] = given.get(key) if key else None

frame = pd.DataFrame([row])
print("Predicted priority:", model.predict(frame)[0])
if hasattr(model, "predict_proba"):
    for c, p in sorted(zip(model.classes_, model.predict_proba(frame)[0]), key=lambda x: -x[1]):
        print(f"  {c:10s} {p:.1%}")
