# Qanoon Saathi 🇵🇰⚖️

An AI-powered legal research and assistance platform for Pakistan. Search Pakistani statutes, ask legal questions that return cited sections, analyse contracts, generate legal documents, find the right complaint authority, book a verified lawyer and track a court case — all in one place.

Built for CSC-336 Web Technologies, COMSATS University Islamabad.

**Stack:** React 19 + Vite 8 + Tailwind CSS 4 · FastAPI + SQLAlchemy 2 + Alembic · PostgreSQL 18  
**AI:** optional — every feature has a rule-based fallback that works today. Set `AI_ENABLED=true` + `ANTHROPIC_API_KEY` to upgrade to AI-written answers. See [docs/AI.md](docs/AI.md).

---

## What's inside

| Module | What it does |
|---|---|
| 1 Accounts | Citizen / lawyer / admin roles, instant registration (no email verification required), password reset, rotating JWT sessions |
| 2 AI Assistant | Chat that retrieves and quotes real statute sections with citations, guardrails, ratings, flags and streaming output |
| 3 Law library | **27 acts · 3,400+ sections** ingested from official Pakistani sources; browse, keyword/fuzzy/section-number search, bookmarks with notes, plain-language section explainer |
| 4 Documents | Rent agreement, affidavit, NOC, power of attorney, employment letter, legal notice, application; contract checker with risk flags; PDF and Word export |
| 5 Lawyers | Verified directory, availability slots, booking with database-enforced no-double-booking, reviews, in-app notifications |
| 6 Case tracker | Hearings timeline, calendar view, secure file uploads, sharing with a lawyer, automated 24-hour reminders |
| 7 Judgments | Search, statute section links, similar-case finder, research folders with notes; AI summary when enabled |
| 8 Where to complain | Questionnaire → right forum, evidence checklist, application draft, step tracker |
| 9 Admin | Lawyer verification, law upload with quality preview, user management, audit log, analytics charts |
| 10 Know your rights | **20 guides** (English + Urdu) across 12 topics, **54-term glossary**, **49 quiz questions**, **7 interactive scenarios**, law of the day |

### Law library — acts ingested

| Category | Acts |
|---|---|
| Criminal | PPC (491 sections), CrPC (479 sections) |
| Constitutional | Constitution 1973 (310 sections) |
| Evidence | Qanun-e-Shahadat 1984 (167 sections) |
| Tax | Income Tax Ordinance (147 sections), Sales Tax Act (91 sections) |
| Intellectual Property | Trade Marks Ordinance (140 sections), Copyright Ordinance (92 sections) |
| Corporate | Companies Act 2017 (503 sections), LLP Act (34 sections), Companies Regulations 2024 (31 sections) |
| Commercial | Contract Act (120 sections), Partnership Act (73 sections), Sale of Goods Act (66 sections) |
| Property | Transfer of Property Act (120 sections), Registration Act (93 sections), Stamp Act (81 sections) |
| Family | Guardians & Wards Act (48 sections), Family Courts Act (23 sections), MFLO (13 sections), Child Marriage Act (10 sections) |
| Labour | Industrial Relations Act (91 sections) |
| Consumer | Punjab Consumer Protection Act (38 sections) |
| Civil | Specific Relief Act (48 sections), Islamabad Rent Ordinance (30 sections), Exit Control Ordinance (5 sections) |

---

## Quick start (Windows — no Docker needed)

**Prerequisites:** Python 3.12, Node 20+, PostgreSQL 16+

```powershell
# 1. Database setup (run as postgres superuser)
psql -U postgres -c "CREATE USER qs WITH PASSWORD 'qs_dev_pw' CREATEDB;"
psql -U postgres -c "CREATE DATABASE qanoon OWNER qs;"
psql -U postgres -d qanoon -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;"

# 2. Backend
cd backend
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example .env        # edit POSTGRES_PASSWORD if needed
alembic upgrade head
python scripts/seed_demo.py      # demo accounts + sample data
python scripts/load_content.py   # rights guides, quiz, glossary

# 3. Ingest laws (put your .pdf/.docx/.txt statute files in a folder)
python scripts/ingest_laws.py C:\path\to\laws --dry-run --report report.json
python scripts/ingest_laws.py C:\path\to\laws

# 4. Start backend
python -m uvicorn app.main:app --reload   # http://localhost:8000/api/docs

# 5. Frontend (new terminal)
cd frontend
npm install
npm run dev    # http://localhost:5173
```

> On Windows use `py -3.12` not `python` to target the right version. PyMuPDF requires Python 3.12 or 3.13 — 3.14 is not yet supported.

---

## Demo accounts

Password for all: **`DemoPass#2026`**

| Role | Email |
|---|---|
| Admin | admin@qanoon.demo |
| Citizen | citizen@qanoon.demo · citizen2@qanoon.demo |
| Lawyer (verified) | sara@qanoon.demo · bilal@qanoon.demo |

> When SMTP is not configured, emails (password reset, etc.) are printed to the backend terminal instead of sent.

---

## Run with Docker

```powershell
copy .env.example .env
# Edit .env: set POSTGRES_PASSWORD and JWT_SECRET (32+ chars)
docker compose up --build
# In a second terminal:
docker compose exec api python scripts/seed_demo.py
docker compose exec api python scripts/load_content.py
```

Open http://localhost:5173

---

## Enable AI

The app works fully without AI. To upgrade to AI-written answers:

1. Get an API key at [console.anthropic.com](https://console.anthropic.com) (pay-per-use, fractions of a cent per answer)
2. In `backend/.env`:
   ```
   AI_ENABLED=true
   ANTHROPIC_API_KEY=sk-ant-...
   AI_MODEL=claude-haiku-5-5
   ```
3. Restart the backend

**What turns on:** chat answers in plain language (instead of raw quoted sections), AI summary on judgment detail pages, plain-language section explainer, AI-drafted contract clause helper, AI contract analysis summary.

No model training needed — the AI only explains sections already retrieved from your database.

---

## Security highlights

- Passwords hashed with **Argon2id**; accounts lock after repeated failures
- **JWT access tokens** (15 min) in memory only; **rotating HttpOnly refresh tokens** (14 days) in a SameSite=Strict cookie scoped to `/api/auth`; replay detection revokes the entire token family
- Authorisation enforced **in the SQL query** — another user's record is a 404, never a 403
- Roles re-fetched from DB on every request; suspending a user takes effect immediately
- File uploads checked for extension, magic bytes and size; stored under random names
- Rate limits on login, search, uploads, booking and chat
- Security headers on every response; production refuses to start without a strong secret

---

## Project layout

```
backend/
  app/
    routers/        one file per module (auth, laws, chat, documents, lawyers,
                    cases, complaints, judgments, rights, admin)
    chat/           retrieval engine + guardrails
    ai/             LLMProvider interface + AnthropicProvider + NoAIProvider stub
    documents/      templates, contract analyzer, PDF/Word export
    content/        rights guides, glossary, quiz, scenarios data
    models.py       30-table SQLAlchemy schema
    security.py     Argon2id, JWT
    ingest.py       statute parser (used by CLI and admin upload)
  migrations/       Alembic
  scripts/          ingest_laws.py, seed_demo.py, load_content.py
  tests/            106 pytest tests + security sweep

frontend/src/
  pages/            one folder per module
  components/       Layout, shared UI design system
  lib/              api.js (token-in-memory, auto-refresh, SSE for chat)
  auth/             AuthContext
  notifications/    NotificationsContext

docs/               ARCHITECTURE.md, API.md, AI.md
laws/               ingested PDF source files (not committed — add your own)
```

---

## Running the tests

```powershell
# Create test DB once
psql -U postgres -c "CREATE DATABASE qanoon_test OWNER qs;"
psql -U postgres -d qanoon_test -c "CREATE EXTENSION pg_trgm;"

cd backend
python -m pytest -q   # expect 106 passed
```

`tests/test_security.py` automatically walks every route in the OpenAPI schema and fails if any protected route accepts an unauthenticated or under-privileged request.

---

> Qanoon Saathi explains the law and helps people understand it. It is not a substitute for legal advice from a qualified advocate.
