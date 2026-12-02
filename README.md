# SupportIQ - Customer Support Intelligence Platform

Customers raise support tickets; machine-learning models classify each ticket (type, priority, sentiment); agents review and resolve them; managers see the whole picture.

## Features
- **Three roles** - customer, agent, manager - each with its own workspace and welcome screen.
- **AI on every new ticket** - ticket *type* and *priority* come from trained scikit-learn models; *sentiment* from a Hugging Face model (optional install).
- **Human in the loop** - agents confirm or correct the AI result; every change is kept in the ticket history.
- **Statuses** - Pending (default), Open, In Progress, Resolved, Closed, all shown in the statistics.
- **Privacy** - sentiment is visible to agents and managers only.
- **Dashboards** - donut and bar charts, live search by ticket number or subject, status filters.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m database.seed                                # creates supportiq.db + demo accounts
streamlit run app/main.py
```
Python 3.9 - 3.13. The first run needs internet only if you enable sentiment.

### Sentiment
`pip install -r requirements.txt` already installs **VADER** (light, rule-based, offline, English). For higher quality, also run `pip install -r requirements-sentiment.txt`: the app then uses a Hugging Face RoBERTa model (downloaded on first use) and falls back to VADER if it cannot load. Set `SUPPORTIQ_SENTIMENT=off` to disable sentiment.

Confidence for type and priority comes from the SVM decision scores, converted with a softmax calibrated so the average confidence matches each model's held-out accuracy (type 0.90, priority 0.70). It is an estimate of how sure the model is, not a guarantee. Agents and managers see it; customers do not.

Tickets created before sentiment was installed can be refreshed with **Re-run AI analysis** on the ticket page (agent).

## Demo accounts (password `123456`)
`customer@test.com` - `agent@test.com` - `manager@test.com`
**Demo only.** Change or remove them before any public deployment (the password is a well-known one and browsers will warn about it).

## Tests
```bash
pip install -r requirements-dev.txt
python -m pytest -q          # or: python -m tests.test_project
```
The suite uses a temporary database and covers schema, auth, tickets, AI predictions, agent review, role checks and SQL-injection safety.

## How a ticket flows
1. Customer submits a ticket -> saved with status **Pending**.
2. `src/ai_service.py` predicts type -> priority (uses the predicted type) -> sentiment, and stores them in `predictions`.
3. Agent opens the ticket, reviews/corrects the AI result, updates the status with a note.
4. Manager monitors volume, priority and sentiment and routes tickets to departments.

## Project structure
```
app/         Streamlit UI: main.py, theme.py, ui.py, data.py (cached reads), views/ (login, customer, agent, manager)
auth/        login, registration, role checks
database/    SQLite access, schema.sql, seed
services/    customer and agent operations
src/         ai_service.py (used by the app), predict.py (CLI), text_preprocessor.py
models/      trained models (.pkl) + metadata
notebooks/   EDA, cleaning, ticket type, priority, sentiment experiments
reports/     model reports and figures      Docs/  diagrams and data dictionary
data/        raw and processed datasets     tests/ test suite
```

## Models
| Task | Model | Result on held-out data |
|---|---|---|
| Ticket type | Linear SVM + TF-IDF | accuracy 0.90, macro-F1 0.90 |
| Priority | Linear SVM (text + type + queue) | accuracy 0.70, macro-F1 0.70 |
| Sentiment | VADER (default) or pre-trained RoBERTa (optional) | not retrained here |

See `reports/` for details.

## Known limitations
- Models were trained on **English** tickets. Messages in other languages (e.g. Arabic) give unreliable predictions.
- The priority model needs a *queue*; new tickets have none, so `Customer Service` is assumed, which lowers accuracy slightly.
- The schema has no agent-assignment column, so the agent workspace is a shared queue.
- Pickled models require `scikit-learn==1.6.1`.

## Data
`data/raw/customer_support_tickets.csv` is the source dataset used for training; `data/processed/` holds the cleaned English versions. Add the dataset's source and licence here before publishing the repository publicly.
