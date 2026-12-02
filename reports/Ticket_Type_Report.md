# Ticket Type Classification — Evaluation Report

**Project:** SupportIQ  
**Task:** Model 1 — Ticket Type Classification  
**Notebook:** `notebooks/03_Ticket_Type.ipynb`  
**Saved model:** `models/ticket_type/ticket_type_model.pkl`

---

## 1. Objective

Predict the type of a customer support ticket from its text, so the system can classify new tickets automatically at submission time.

| Item | Value |
|---|---|
| Input (X) | `text` — cleaned ticket subject + body |
| Target (y) | `type` |
| Classes | Incident, Request, Problem, Change |
| Dataset | `data/processed/cleaned_dataset.csv` (output of the cleaning/preprocessing stage) |

## 2. Data

- Total rows: **16,326**
- Train / test split: **80 / 20**, stratified, `random_state=42` → **13,060** train / **3,266** test

| Class | Count |
|---|---|
| Incident | 6,565 |
| Request | 4,661 |
| Problem | 3,397 |
| Change | 1,703 |

The classes are imbalanced (Incident is about 4× Change), so `class_weight="balanced"` was used for Logistic Regression and Linear SVM, and **Macro-F1** is used as the main comparison metric alongside accuracy.

## 3. Method

1. Text is vectorized with **TF-IDF** (unigrams + bigrams, `sublinear_tf=True`).
2. Three classifiers were compared, each inside a scikit-learn `Pipeline` together with the vectorizer. This means TF-IDF is fitted only on the training part of each cross-validation fold, which avoids leakage.
3. The best model was tuned with `GridSearchCV` (5-fold stratified, scoring = Macro-F1).
4. The final model was evaluated once on the held-out test set.

## 4. Model comparison (before tuning, held-out test set)

| Model | Accuracy | Precision (macro) | Recall (macro) | F1 (macro) | CV F1 (macro, 5-fold) |
|---|---|---|---|---|---|
| **Linear SVM** | **0.8983** | 0.9080 | 0.9020 | **0.9049** | **0.8893** |
| Logistic Regression | 0.8686 | 0.8790 | 0.8852 | 0.8812 | 0.8663 |
| Complement Naive Bayes | 0.7872 | 0.8762 | 0.7197 | 0.7104 | 0.7046 |

**Selected model: TF-IDF + Linear SVM.** It is best on every metric, and the gap to Complement Naive Bayes is large, mostly in recall.

### Hyperparameter tuning

Best parameters found by grid search: `C = 3`, `min_df = 1`, `ngram_range = (1, 2)`  
Best cross-validation Macro-F1: **0.8994**

## 5. Final results (tuned Linear SVM, test set)

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Change | 0.997 | 0.982 | 0.990 | 341 |
| Incident | 0.877 | 0.899 | 0.888 | 1313 |
| Problem | 0.799 | 0.759 | 0.778 | 680 |
| Request | 0.994 | 1.000 | 0.997 | 932 |
| **Accuracy** | | | **0.908** | 3266 |
| **Macro avg** | 0.917 | 0.910 | **0.913** | 3266 |

Confusion matrix: `reports/figures/ticket_type_confusion_matrix.png`

![Confusion matrix](figures/ticket_type_confusion_matrix.png)

Model comparison table (CSV): `reports/ticket_type_model_comparison.csv`

## 6. Error analysis

The model made **302 errors** out of 3,266 test tickets (9.2%).

| Actual → Predicted | Errors |
|---|---|
| Problem → Incident | 163 |
| Incident → Problem | 130 |
| All other combinations | 9 |

- **293 of the 302 errors (97%)** are confusion between **Problem** and **Incident**. Change and Request are almost perfectly separated (F1 ≈ 0.99).
- The most influential words per class (from a Logistic Regression fitted for interpretation) show why:
  - **Change:** improve, enhance, update, revise, enhancement
  - **Request:** could you, detailed, information on, details, about
  - **Incident:** incident, issue, outage, several, recent
  - **Problem:** despite, facing, problem, due to, might, outdated
- Change and Request have distinctive vocabulary (asking for something, or asking to modify something). Incident and Problem both describe something that is broken and share words such as "issue" and "have", so the model has little lexical signal to separate them. In ITIL terms an Incident is an individual disruption and a Problem is its underlying cause, which is often not visible from the wording of a single ticket. This is a likely explanation, not something we tested separately.
- Misclassified tickets are slightly shorter on average (about 379 characters vs. 408 for all test tickets), so very short tickets are somewhat harder.

## 7. Limitations

1. **Domain and style.** The training tickets are long, formal, email-style messages. Short or informal sentences can be misclassified. For example, the sentence "I would like to change my subscription plan" was predicted as *Incident* in our quick test, although it reads like a Request or Change. The Streamlit app should show the prediction as a suggestion for the agent, not as a final decision.
2. **Problem vs. Incident.** F1 for Problem (0.778) is clearly the weakest result and is the main target for improvement.
3. **Near-duplicate tickets.** If similar ticket texts appear in both the train and test sets, test scores can be slightly optimistic. We did not run a separate near-duplicate check between the two sets.
4. **Single split.** Final numbers come from one 80/20 split; cross-validation scores (about 0.89–0.90 Macro-F1) are consistent with them.

## 8. Possible improvements

- Add ticket metadata (e.g., queue, priority, channel) as extra features, if they are available when the ticket is created.
- Try character n-grams in TF-IDF.
- Try a transformer model (DistilBERT) as an optional advanced experiment, mainly to improve Problem vs. Incident.

## 9. How to use the saved model

The saved file is a full scikit-learn `Pipeline` (TF-IDF + classifier), so no separate vectorizer file is needed. Text must be cleaned with the same function used in training.

```python
import joblib
from src.text_preprocessor import clean_text

model = joblib.load("models/ticket_type/ticket_type_model.pkl")
ticket_type = model.predict([clean_text(ticket_text)])[0]
# -> "Incident" | "Request" | "Problem" | "Change"
```

**Requirement:** the model was trained with `scikit-learn==1.6.1`; use the same version (see `requirements.txt`) to avoid version warnings or incompatibilities.

## 10. Deliverables

| File | Description |
|---|---|
| `notebooks/03_Ticket_Type.ipynb` | Full experiment notebook with outputs |
| `models/ticket_type/ticket_type_model.pkl` | Final model (TF-IDF + Linear SVM pipeline) |
| `models/ticket_type/labels.pkl` | List of class labels |
| `reports/ticket_type_model_comparison.csv` | Model comparison table |
| `reports/figures/ticket_type_confusion_matrix.png` | Confusion matrix |
| `reports/Ticket_Type_Report.md` | This report |
