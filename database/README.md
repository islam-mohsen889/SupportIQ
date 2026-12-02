# Database

SQLite file `supportiq.db` in the project root, created on first run (it is git-ignored).

```
python -m database.seed        # create tables, indexes, departments and demo accounts
```
Override the location with the `SUPPORTIQ_DB` environment variable (the tests do this).

| Table | Purpose |
|---|---|
| users | user_id, name, email, password_hash (PBKDF2-SHA256, random salt), role (`customer` / `agent` / `manager`) |
| departments | department_id, department_name |
| tickets | ticket_id, user_id, department_id, subject, description, channel, status, created_at, updated_at |
| predictions | ticket_type, predicted_priority, sentiment, model_version, confidence |
| ticket_history | status changes and the link from a ticket to its latest prediction (`prediction_id`) |

Ticket statuses: `Pending` (default for new tickets), `Open`, `In Progress`, `Resolved`, `Closed`.
