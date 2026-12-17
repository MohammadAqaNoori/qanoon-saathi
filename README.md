# Qanoon Saathi

A legal-awareness platform for Pakistan: search the law, ask questions and get answers that quote real sections, prepare documents, find where to complain, book a lawyer and track a court case.
Built for CSC-336 Web Technologies, COMSATS University Islamabad.

**Stack:** React 18 + Vite + Tailwind 4 · FastAPI + SQLAlchemy 2 + Alembic · PostgreSQL 16.
**AI:** deliberately not connected yet. Every AI feature has a rule-based version that works today, and one file (`backend/app/ai/provider.py`) is where a model plugs in. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

| Module | What it does |
|---|---|
| 1 Accounts | Citizen / lawyer / admin roles, email verification, password reset, rotating sessions |
| 2 Assistant | Chat that retrieves and quotes sections, with sources, guardrails, ratings and flags |
| 3 Law library | Browse and search statutes (section number, keywords, fuzzy), bookmarks with notes |
| 4 Documents | Rent agreement, affidavit, NOC, power of attorney and more; contract checker; PDF and Word export |
| 5 Lawyers | Verified directory, availability, booking with no double-booking, reviews, notifications |
| 6 Case tracker | Hearings timeline, calendar, secure file uploads, sharing with a lawyer, reminders |
| 7 Judgments | Search, linked statute sections, similar judgments, research folders with notes |
| 8 Where to complain | Questionnaire → right office, evidence checklist, application draft, step tracker |
| 9 Admin | Lawyer verification, law upload with preview, users, audit log, analytics |
| 10 Know your rights | Guides in English and Urdu, glossary, quizzes, scenarios, law of the day |

---

## Run it on Windows (recommended path: Docker)

1. Install **Docker Desktop** and start it.
2. In the project folder:
   ```powershell
   copy .env.example .env
   notepad .env        # set POSTGRES_PASSWORD, and JWT_SECRET (see the comment in the file)
   docker compose up --build
   ```
3. In a second terminal, load the demo data:
   ```powershell
   docker compose exec api python scripts/seed_demo.py
   ```
4. Open http://localhost:5173

## Run it without Docker (development)

Windows gotchas that cost time: use **Python 3.12 or 3.13** (3.14 and the MSYS2 Python cannot install PyMuPDF), build the venv with the full path to that python, activate with `.\.venv\Scripts\Activate.ps1` and check `(.venv)` shows in the prompt, then always run `python -m pip` / `python -m alembic` / `python -m uvicorn`. API docs open at http://localhost:8000/api/docs.

You need Python 3.12+, Node 20+ and PostgreSQL 16 (the Windows installer from postgresql.org is fine).

```powershell
# 1. database (psql as the postgres user)
CREATE USER qs WITH PASSWORD 'qs_dev_pw' CREATEDB;
CREATE DATABASE qanoon OWNER qs;
\c qanoon
CREATE EXTENSION IF NOT EXISTS pg_trgm;   -- needs a superuser; the migration also tries it

# 2. backend
cd backend
python -m venv .venv ; .venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env
# default is port 5432; if yours differs set DATABASE_URL in .env, e.g.
#   DATABASE_URL=postgresql+psycopg://qs:qs_dev_pw@localhost:5432/qanoon
alembic upgrade head
python scripts/seed_demo.py
uvicorn app.main:app --reload

# 3. frontend (new terminal)
cd frontend
npm install
npm run dev          # http://localhost:5173, proxies /api to port 8000
```

Verification emails are printed in the API terminal when SMTP is not configured; the demo accounts are already verified.

### Demo accounts (password `DemoPass#2026`)

| Role | Email |
|---|---|
| Admin | admin@qanoon.demo |
| Citizen | citizen@qanoon.demo, citizen2@qanoon.demo |
| Lawyer (verified) | sara@qanoon.demo, bilal@qanoon.demo |

The demo data is fictional. The two judgments are labelled **[Sample]** and say so in their text; replace them with real reported judgments from the admin screen once you have permission to publish them.

## Loading the real laws

The law library starts empty (or with whatever you ingest). Put your statute files (`.txt`, `.pdf`, `.docx`) in a folder, then from `backend/`:

```powershell
python scripts/ingest_laws.py C:\path\to\laws --dry-run --report report.json   # parse only, look at the report
python scripts/ingest_laws.py C:\path\to\laws                                   # load into the database
python scripts/ingest_laws.py C:\path\to\laws --ocr                             # also read scanned PDFs (needs Tesseract + Poppler)
```

The report lists, for every act, how many sections were found and which numbers are missing, so parsing problems are visible instead of silent. Known act names, years and categories live in `backend/scripts/acts_manifest.json`; add entries there for files the script guessed wrongly. Single acts can also be uploaded from **Admin → Law library**, with a preview before saving. Re-running is safe: it updates sections in place.

Then load the educational content (the demo seed does this too): `python scripts/load_content.py`.

## Optional AI

Works without it. To switch on AI-written answers set `AI_ENABLED=true` and `ANTHROPIC_API_KEY` in `backend/.env` and restart. No model training is needed. See `docs/AI.md`.

## Test everything

Run these in order. Each step says what a pass looks like.

**1. Backend (automated, about 1 minute)**

```powershell
cd backend
python -m pytest -q
```
Expect `106 passed`. Create the test database once first: `CREATE DATABASE qanoon_test OWNER qs;` then `CREATE EXTENSION pg_trgm;` inside it (Docker users: `docker compose exec db psql -U qs -c "CREATE DATABASE qanoon_test OWNER qs"`). Tests never touch your real data. `tests/test_security.py` walks the whole API and fails if a route that needs a login does not, or if an admin route accepts a normal user.

**2. Frontend builds cleanly**

```powershell
cd frontend
npm run build
```
Expect `built in ...` with no errors.

**3. Browser smoke test (opens every screen as a citizen and as an admin)**

With the app running and the demo data loaded:
```powershell
pip install playwright
python -m playwright install chromium
python e2e/smoke.py            # or: python e2e/smoke.py http://localhost:8080 for Docker
```
Expect `Smoke test passed`.

**4. Manual walk-through (10 minutes, as `citizen@qanoon.demo`)**

1. Laws: search "bail", open a section, bookmark it, change the default category in Profile and reopen Laws.
2. Lawyers: filter by area, book a free slot, then log in as `sara@qanoon.demo` and confirm the request.
3. Cases: create a case, add a hearing, attach a file to that hearing, open the calendar tab.
4. Complaints: run the guide for "police", save it, tick a step, download the application.
5. Judgments: search by topic, then by citation, then tick "find similar cases" and describe a situation; save one to a folder.
6. Rights: read a guide in English and Urdu, take the quiz, check "Your quiz strengths".
7. Ask: ask "what is section 497", rename the conversation, search the conversation list; ask something personal like "should I plead guilty" and confirm it is redirected to a lawyer.
8. Admin (`admin@qanoon.demo`): overview charts, approve a lawyer, suspend and restore a user, check the audit log.

## Security in one page

- Passwords are hashed with Argon2id. Accounts lock after repeated failures; login, reset and registration answers do not reveal whether an email exists.
- Access tokens last 15 minutes and live only in browser memory. The refresh token is an HttpOnly, SameSite=Strict cookie scoped to `/api/auth`, rotated on every use; replaying an old one revokes the whole session family.
- Authorisation is enforced in the query (`WHERE owner = current user`), so another person's record is a plain 404. Roles come from the database on every request, so suspending a user takes effect at once.
- Request bodies are validated with allow-lists (no mass assignment); uploads are checked for extension, magic bytes and size and stored under random names; downloads are sent as attachments.
- Rate limits on login, search, uploads, booking and chat. Security headers on every response. Production refuses to start without a strong `JWT_SECRET` and secure cookies. Errors returned to users never contain stack traces.
- Known limits: the rate limiter is in-memory (use Redis if you run several API processes); email is printed, not sent, until SMTP is configured.

## Project layout

```
backend/app/        routers/ (one file per module), models.py, security.py, deps.py, ingest.py, chat/, complaints/, documents/, content/, ai/
backend/migrations/ Alembic migrations
backend/scripts/    ingest_laws.py, seed_demo.py, load_content.py
backend/tests/      pytest suite
frontend/src/       pages/ (one folder per module), components/, lib/
docs/               ARCHITECTURE.md, API.md
```

> Qanoon Saathi explains the law and helps people prepare. It is not a lawyer and does not give legal advice.
