# IntelliDesk — AI-Assisted IT Service Ticketing System

A ServiceNow-style IT helpdesk platform that automatically categorizes, prioritizes, and
routes support tickets using NLP, with role-based dashboards for employees, IT agents, and
admins, plus SLA tracking and auto-escalation.

---

## What's included (MVP + stretch)

**MVP**
- Ticket submission (subject, description, optional screenshot attachment)
- Auto-classification — TF-IDF + Naive Bayes predicts **category** (Password Reset / VPN /
  Hardware / Software / Access Request / Network) and **priority** (Low/Medium/High/Critical)
- Auto-routing — ticket assigned to the least-loaded agent in the right queue
- Ticket lifecycle: `Open → In Progress → Resolved → Closed`
- Role-based views: Employee / IT Agent / Admin
- SLA tracking with target hours per priority, "approaching/breached" flags
- Analytics dashboard: tickets by category/priority/status, avg resolution time, SLA
  compliance %, agent workload

**Stretch features**
- Auto-escalation — a background job (APScheduler) detects SLA breaches and automatically
  reassigns the ticket to a senior agent in the same queue
- Similar ticket suggestion — TF-IDF cosine similarity against resolved tickets, shown on
  the ticket detail page
- Knowledge base auto-suggestion — deflection-style KB article suggested for categories
  like Password Reset / VPN / Network
- Full audit log — every status change, reassignment, category override, and escalation is
  logged with timestamp and actor in `ticket_history`
- Jenkins CI/CD pipeline — not included (see "Extending" below for how to add one)

---

## Architecture

```
Frontend (React + Vite)
        │  JWT bearer auth
        ▼
Backend API (FastAPI)
   ├── Auth router        — register/login, JWT issuance, bcrypt hashing
   ├── Ticket router       — CRUD, status transitions, attachments
   ├── Users router        — list agents/users (admin/agent only)
   ├── Analytics router    — aggregate stats
   ├── Ticket service      — auto-classify → auto-route → SLA target → audit log
   ├── SLA engine          — APScheduler background job, breach detection + escalation
   └── ML classifier        — TF-IDF + Naive Bayes (category + priority), keyword fallback
        │
        ▼
Database — SQLite by default (zero setup); swap to MySQL via one env var
```

### Database schema

- `users` — id, name, email, hashed_password, role (employee/agent/admin), queue (agent's
  category), is_senior, created_at
- `tickets` — id, subject, description, attachment_path, category, priority, status,
  predicted_category, predicted_priority, classification_confidence, submitted_by,
  assigned_to, sla_target_hours, sla_breached, escalated, created_at, updated_at, resolved_at
- `sla_rules` — priority → target_resolution_hours (Critical=4h, High=24h, Medium=48h, Low=72h)
- `ticket_history` — ticket_id, changed_by, field_changed, old_value, new_value, timestamp
  (this is the audit log)

---

## The ML piece

1. **Dataset** (`backend/app/ml/generate_dataset.py`) — programmatically generates ~250
   realistic IT tickets across all 6 categories, with priority derived from category bias +
   keyword-based escalation rules (e.g. "entire office", "urgent" → Critical). Outputs
   `app/ml/data/tickets_dataset.csv`.
2. **Training** (`backend/app/ml/train_model.py`) — trains two independent
   `TfidfVectorizer + MultinomialNB` pipelines (category and priority) using scikit-learn,
   with an 80/20 stratified train/test split. Saves both models as `.joblib` plus a
   `metrics.json` with accuracy and a full classification report.
   - **Category model accuracy: 90.2%** on held-out test tickets
   - **Priority model accuracy: 94.1%** on held-out test tickets
3. **Serving** (`backend/app/ml/classifier.py`) — loads the trained models at runtime and
   exposes `classify_ticket(subject, description)`. If models haven't been trained yet, it
   transparently falls back to a keyword-rule classifier so the app never breaks.
4. **Similarity** (`backend/app/ml/similarity.py`) — a second, on-the-fly TF-IDF + cosine
   similarity pass against all resolved/closed tickets, surfaced on the ticket detail page as
   "similar past tickets" (mimics ServiceNow's Similar Incidents feature).

To regenerate the dataset or retrain from scratch:
```bash
cd backend
python -m app.ml.generate_dataset   # regenerate data/tickets_dataset.csv
python -m app.ml.train_model        # retrain, overwrites model/*.joblib + metrics.json
```

---

## Running locally (no Docker)

### 1. Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env            # defaults to SQLite, works out of the box

python -m app.ml.generate_dataset   # generate training data
python -m app.ml.train_model        # train the classifiers
python -m app.seed                  # create SLA rules + demo accounts

uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://localhost:8000` (interactive docs at `/docs`).

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env            # points at http://localhost:8000 by default
npm run dev
```

Open `http://localhost:5173`.

### Demo accounts (password for all: `Password123!`)

| Role | Email |
|---|---|
| Admin | `admin@intellidesk.com` |
| Employee | `employee@intellidesk.com` |
| Agent (per queue) | `agent.passwordreset@intellidesk.com`, `agent.vpn@intellidesk.com`, `agent.hardware@intellidesk.com`, `agent.software@intellidesk.com`, `agent.accessrequest@intellidesk.com`, `agent.network@intellidesk.com` |
| Senior agent (per queue, receives escalations) | `senior.vpn@intellidesk.com`, `senior.hardware@intellidesk.com`, etc. |

You can also self-register from the login screen (`/register`) and pick a role — in a real
deployment agent/admin accounts would instead be provisioned by IT, but self-signup is left in
for demo convenience.

---

## Running with Docker Compose

```bash
docker compose up --build
```
- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

The backend image generates the dataset, trains the ML models, and seeds the database
automatically on first build/start.

---

## Switching to MySQL

By default the app uses SQLite (`sqlite:///./intellidesk.db`) so it runs with zero setup.
To use MySQL instead:

```bash
pip install pymysql
```
```bash
# backend/.env
DATABASE_URL=mysql+pymysql://intellidesk_user:password@localhost:3306/intellidesk
```
Everything else (models, migrations via `create_all`, seed script) works unchanged since the
app uses SQLAlchemy's engine abstraction.

---

## API overview

| Method | Endpoint | Who | Purpose |
|---|---|---|---|
| POST | `/api/auth/register` | anyone | create account, returns JWT |
| POST | `/api/auth/login-json` | anyone | login with email/password, returns JWT |
| GET | `/api/auth/me` | authenticated | current user |
| POST | `/api/tickets` | employee | submit ticket → auto-classified & routed |
| GET | `/api/tickets` | authenticated | role-scoped list (own / assigned / all) |
| GET | `/api/tickets/{id}` | authenticated | detail + history + similar tickets + KB suggestion |
| PATCH | `/api/tickets/{id}` | agent/admin | update status, notes, reassign, override category/priority |
| GET | `/api/users?role=agent` | agent/admin | list agents (for reassignment dropdown) |
| GET | `/api/analytics` | agent/admin | dashboard aggregates |

Full interactive documentation is auto-generated by FastAPI at `/docs`.

---

## Project structure

```
intellidesk/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, startup hooks
│   │   ├── config.py            # env-driven settings
│   │   ├── database.py          # SQLAlchemy engine/session
│   │   ├── models.py            # users, tickets, sla_rules, ticket_history
│   │   ├── schemas.py           # Pydantic request/response models
│   │   ├── auth.py              # JWT + bcrypt
│   │   ├── deps.py              # current-user & role-based access dependencies
│   │   ├── seed.py              # demo data seeding
│   │   ├── routers/             # auth, tickets, users, analytics
│   │   ├── services/            # ticket_service (routing/lifecycle), sla_engine (breach/escalation)
│   │   └── ml/                  # dataset generation, training, classifier, similarity
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── pages/                # Login, Register, SubmitTicket, MyTickets, AgentQueue,
│   │   │                          AllTickets, Analytics, TicketDetail
│   │   ├── components/           # Sidebar, AppLayout, TicketList, Badges, ProtectedRoute
│   │   ├── context/AuthContext.jsx
│   │   └── api/client.js
│   ├── Dockerfile
│   └── .env.example
└── docker-compose.yml
```

---

## Extending (ideas if you want to keep going)

- **Jenkins CI/CD**: add a `Jenkinsfile` that runs `pytest` (backend) + `npm run build`
  (frontend) on push, then `docker compose up -d --build` on a staging box.
- **Email/webhook notifications** on escalation — hook into `sla_engine.check_sla_breaches()`.
- **Richer NLP** — swap Naive Bayes for a fine-tuned DistilBERT classifier for a stronger
  accuracy story, or add active learning where agent corrections (`category_overridden`)
  feed back into retraining data.
