# Qanoon Saathi — build progress

Stack: React + Tailwind (frontend), FastAPI + SQLAlchemy + Alembic (backend), PostgreSQL.
AI features are stubbed for now (`/api/ai/*` returns "not enabled"); pgvector is added in the AI phase.

## Dev environment
- Postgres dev DB: `postgresql+psycopg://qs:qs_dev_pw@localhost:5432/qanoon`
- Backend: `cd backend && alembic upgrade head && uvicorn app.main:app --reload`
- Frontend: `cd frontend && npm run dev`

## Chunks
- [x] 1. Skeleton, 30-table schema, Alembic migration, Docker files
- [x] 2. Module 1 auth/RBAC (14 passing tests), frontend shell + design system, landing, auth pages, profile, dashboard
- [x] 3. Module 3 knowledge base: ingestion script (scripts/ingest_laws.py + acts_manifest.json), FTS + trigram + exact-number search API, browse/section/bookmark pages. Dev DB holds CrPC, Constitution, CMRA, Punjab Arms Rules only; the user's full folder (PPC, Contract Act, tax, companies, etc.) must be ingested on their machine: `python scripts/ingest_laws.py <folder> --dry-run --report report.json`, then without --dry-run
- [x] 4. Module 4 documents
- [x] 5. Module 5 lawyers + booking
- [x] 6. Module 6 case tracker
- [x] 7. Module 7 judgments
- [x] 8. Module 8 complaint navigator
- [x] 9. Module 9 admin
- [x] 10. Module 10 rights hub
- [x] 11. Module 2 chat (retrieval-only; AI integration is the remaining phase, see docs/ARCHITECTURE.md)
- [x] 12. Tests, security pass, deployment

## Notes for the next chunk
- Backend tests: `cd backend && python -m pytest -q` (needs Postgres and a qanoon_test database; conftest truncates tables).
- Add routers in `backend/app/routers/` and include them in `app/main.py`. Use `Depends(current_user)` / `require_roles(...)`.
- Always filter user-owned rows by `user.id` from the session in the query itself (see secure-coding rules).
- Frontend routes: add to `src/App.jsx`; placeholder pages come from `ComingSoon`. Reuse `src/components/ui.jsx`.
- Design tokens are in `src/index.css` (@theme). Headings Literata, UI Instrument Sans, Urdu Noto Nastaliq.
- Next: Chunk 3 = Module 3 (acts/sections ingestion script, seed data, FTS search endpoint, browse/section pages, bookmarks), then public `/laws` route and landing search.

## Ingestion notes
- Parser: monotonic section-number chain (gap <= 12), OCR digit repair, omitted-range handling, main-pass-wins merge so schedules cannot overwrite sections.
- Manifest `text_fixes` corrects typos in source files (e.g. Constitution Art. 25/25A swap). `stop_at_last` cuts trailing annexes. `cut_schedules` is opt-in.
- Tests use a separate DB (`qanoon_test`); the dev DB `qanoon` is never truncated by tests.
- Dev services die when the container idles: restart Postgres with `su postgres -c "pg_ctl -D /tmp/pgdata -o '-p 5433 -k /tmp' start"`.
