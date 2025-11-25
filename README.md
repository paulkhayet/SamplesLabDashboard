# Samples Lab – Manual Tickets Dashboard (Local)

This is a minimal Flask app that lets you **manually add, view, edit, and delete** tickets
for your Samples Lab dashboard. It matches your MySQL schema and can run locally with **SQLite**
(no setup) or with **MySQL** (production-like).

## Quick start (SQLite, zero config)

```bash
# 1) Create a virtualenv (recommended)
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2) Install dependencies
pip install -r requirements.txt

# 3) Run the app
export FLASK_APP=app:create_app
export FLASK_RUN_PORT=8000   # optional
flask run

# Open http://127.0.0.1:8000/samples_lab
```

## Use with MySQL (matching your schema)

1. Create the database and table (if not already created). A ready-to-run SQL is included: `schema.mysql.sql`

2. Set the `DATABASE_URL` environment variable. For example:
```bash
export DATABASE_URL="mysql+pymysql://paul:YOUR_PASSWORD@127.0.0.1/samples_lab?charset=utf8mb4"
```

3. Run as above:
```bash
export FLASK_APP=app:create_app
flask run
```

## Endpoints (JSON API)
- `GET /samples_lab/api/sanity` → `{ "ok": true }`
- `GET /samples_lab/api/tickets` → list tickets
- `POST /samples_lab/api/tickets` → create ticket (JSON)
- `PUT /samples_lab/api/tickets/<ticket_number>` → update ticket (JSON)
- `DELETE /samples_lab/api/tickets/<ticket_number>` → delete ticket

## Notes
- Defaults to SQLite file `.data/manual_tickets.db` in this folder if `DATABASE_URL` isn't set.
- Matches your fields; `created_at` is set on insert, `updated_at` auto-updates on write.
- `raw_json` accepts any JSON object/array (stored as text).

