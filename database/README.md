# SupportIQ - Person 1: Database & Authentication

## Run
```
pip install -r requirements.txt
python -m tests.test_db
streamlit run app/pages/login_page.py
```
Run the commands from the SupportIQ root folder.
If you used an older version of this project, delete `supportiq.db` first.

## Demo accounts (password: 123456)
customer@test.com, agent@test.com, manager@test.com

## Tables (follow the ERD)
| Table | Columns |
|---|---|
| users | user_id, name, email, password_hash, role |
| departments | department_id, department_name |
| tickets | ticket_id, user_id (FK), department_id (FK), subject, description, channel, status, created_at, updated_at |
| ticket_history | history_id, ticket_id (FK), user_id (FK), prediction_id (FK), old_status, new_status, note, changed_at |
| predictions | prediction_id, ticket_type, predicted_priority, sentiment, model_version, confidence, created_at |

## Functions for the team
| Function | File |
|---|---|
| create_ticket(ticket_data)  # keys: user_id, subject, description, channel, department_id | database/tickets.py |
| get_ticket(ticket_id) | database/tickets.py |
| get_tickets_by_customer(user_id) | database/tickets.py |
| get_all_tickets() | database/tickets.py |
| set_ticket_department(ticket_id, department_id) | database/tickets.py |
| update_ticket_status(ticket_id, new_status, user_id, note=None) | database/tickets.py |
| save_prediction(ticket_id, ticket_type, predicted_priority, sentiment, model_version=None, confidence=None, user_id=None) -> prediction_id | database/predictions.py |
| get_prediction(ticket_id) | database/predictions.py |
| get_ticket_history(ticket_id) | database/history.py |
| get_all_departments() / get_department_by_name(name) | database/departments.py |
| get_user_by_id(user_id) / get_users_by_role(role) | database/users.py |
| require_role('agent', 'manager') | auth/permissions.py |
| st.session_state["user"]  # dict: user_id, name, email, role | - |

The agent's resolution text is stored in `note` of `update_ticket_status` (ticket_history).

## How a prediction is linked to a ticket (per the ERD)
PREDICTION is connected to TICKET_HISTORY ("Generates"), not directly to TICKET.
`save_prediction` creates the prediction and a ticket_history row (note "AI analysis") that points to it.
`get_ticket` / `get_all_tickets` / `get_prediction` return the latest prediction of each ticket.
