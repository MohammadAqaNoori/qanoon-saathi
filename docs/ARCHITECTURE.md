# Architecture

```
Browser (React SPA)
   │  JSON over HTTPS, access token in the Authorization header, refresh token in an HttpOnly cookie
   ▼
FastAPI (backend/app)                         APScheduler (hourly hearing reminders, same process)
   │  routers → dependencies (auth, roles, rate limits) → SQLAlchemy sessions
   ▼
PostgreSQL 16   (full-text search, trigram index, JSONB, partial indexes)
```

## Backend

| Piece | Where | Notes |
|---|---|---|
| Routers | `app/routers/*.py` | One per module. Every router uses `Depends(current_user)` or a role dependency. |
| Models | `app/models.py` | 30 tables. UUID keys, `timestamptz`, indexed foreign keys, CHECK constraints for enums. |
| Auth | `app/security.py`, `app/deps.py`, `routers/auth.py` | Argon2id, JWT access (15 min), rotating refresh tokens with reuse detection. |
| Ingestion | `app/ingest.py` | Rule-based statute parser used by both the CLI and the admin upload. Produces a quality report. |
| Retrieval | `app/chat/engine.py` | Exact section references, then strict-AND full-text, then looser OR matching with a relevance filter. |
| Guardrails | `app/chat/engine.py: guard()` | Emergency / self-harm / "will I win?" handling, written in code so they hold for any model. |
| Complaint rules | `app/complaints/catalog.py` | Data-driven forum recommendations; adding a category is adding one entry. |
| Reminders | `app/reminders.py` | Scans the partial index `ix_hearings_due`; marks `reminded_at` so each hearing is reminded once. |

### Database decisions worth knowing

- **No double booking:** a partial unique index `uq_appt_slot_live` on `appointments(slot_id) WHERE status IN ('pending','confirmed')`. The race is decided by the database, not by application checks (tested with concurrent requests).
- **Search:** `sections.search` is a generated `tsvector` (title weighted above body) with a GIN index; titles also have a trigram index for fuzzy matches. Exact numbers ("497", "article 10A") are looked up first.
- **Ownership in the query:** helpers like `_chat`, `_access`, `_own` take the current user and filter on it, so unauthorised access is indistinguishable from "not found".
- **Soft deletes only where history matters:** shares are revoked (kept for audit); everything else is deleted for real so users can erase their data.

## Frontend

React Router with a public layout (landing, laws, auth) and an authenticated app layout whose navigation depends on the role. `lib/api.js` keeps the access token in memory, retries once after a 401 using the refresh cookie, and has `streamPost` for the chat's server-sent events. Design tokens (colours, type) are in `src/index.css`; shared components in `components/ui.jsx`.

## Where AI plugs in (not connected yet)

`backend/app/ai/provider.py` defines `LLMProvider` with five methods: `answer`, `explain_section`, `draft_clause`, `summarise_contract`, `summarise_judgment`. Today `get_provider()` returns `NoAIProvider`, which raises `AINotEnabled`; each caller catches that and falls back:

| Feature | Without AI (today) | With a provider |
|---|---|---|
| Chat answer | Quotes the best-matching sections | Same retrieved sections go to `answer()`; the reply is still shown with the same source list |
| Draft clause (Documents) | Cleans up the user's instruction | `draft_clause()` |
| Contract check | Pattern-based key terms and risk flags | `summarise_contract()` adds a plain-language summary; flags stay as a safety net |
| Judgment summary | Manual facts / issue / decision fields | `summarise_judgment()` fills them |

To switch on AI: implement `LLMProvider` (for example with the Anthropic SDK), return it from `get_provider()` when `AI_ENABLED=true`, add the key to `.env`. For better retrieval, add the `pgvector` extension and an `embedding vector(…)` column on `sections` and merge vector hits with the full-text hits in `retrieve()`. Safety rules (guardrails, citations, never answering without sources) stay in code, not in the prompt.

## Testing

`backend/tests` (pytest, separate `qanoon_test` database, migrations applied automatically). Beyond per-module tests there are cross-cutting checks in `test_security.py` driven by the OpenAPI schema, so new routes are covered automatically.
