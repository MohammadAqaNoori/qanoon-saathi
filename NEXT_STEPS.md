# Qanoon Saathi — improvement roadmap

## Step 1: Connect the AI ✅ Done
All five `LLMProvider` methods are now wired to real endpoints.

| Method | Where it fires | Status |
|---|---|---|
| `answer` | `POST /api/chats/{cid}/messages` | Was already wired |
| `summarise_contract` | `POST /api/documents/analyze` | Was already wired |
| `draft_clause` | `POST /api/documents/clause` | Was already wired |
| `summarise_judgment` | `GET /api/judgments/{jid}` → `ai_summary` field | ✅ Wired now |
| `explain_section` | `GET /api/laws/sections/{id}/explain` | ✅ New endpoint added |

**To activate:** in `backend/.env` (copy from `.env.example`) set:
```
AI_ENABLED=true
ANTHROPIC_API_KEY=sk-ant-...
```
Then restart the backend. No code changes needed.

---

## Step 2: Ingest more laws ⬜ Next
The dev database only has 4 acts. The ingestion tool is fully built.

Priority acts to add (source files needed as .txt / .pdf / .docx):
- Pakistan Penal Code 1860 (PPC)
- Code of Civil Procedure 1908 (CPC)
- Contract Act 1872
- Transfer of Property Act 1882
- Family Laws Ordinance 1961 (MFLO)
- West Pakistan Family Courts Act 1964
- Evidence Act 1984 (Qanun-e-Shahadat)
- Specific Relief Act 1877
- Consumer Protection Act (provincial variants)
- Cyber Crime Act 2016 (PECA)

**How to ingest:**
```powershell
cd backend
python scripts/ingest_laws.py C:\path\to\law-files --dry-run --report report.json
# review report.json, then:
python scripts/ingest_laws.py C:\path\to\law-files
```

---

## Step 3: Semantic search with pgvector ⬜
Add vector similarity search alongside existing keyword search so plain-language queries ("my landlord locked me out") find relevant sections even without the right legal keywords.

Tasks:
- [ ] Add `pgvector` extension to PostgreSQL
- [ ] Add `embedding vector(1536)` column to `sections` table (new Alembic migration)
- [ ] Add a background script to generate embeddings for all sections via OpenAI or a local model
- [ ] Modify `retrieve()` in `chat/engine.py` to merge vector hits with FTS hits

---

## Step 4: Urdu query support in chat ⬜
Currently Urdu questions are redirected to static guides. The chat should search the law library for Urdu queries too.

Tasks:
- [ ] Detect Urdu queries (already done in `guard()`)
- [ ] Translate query to English before retrieval (via AI translation call), or add Urdu FTS vectors to sections
- [ ] Return AI answer in Urdu (already supported — `answer()` takes a `language` param)
- [ ] Add Urdu text to `Section.body` for the most important sections (long-term)

---

## Step 5: Real judgment corpus ⬜
The two sample judgments are placeholders. The judgment search and "find similar cases" features need real data.

Sources:
- Supreme Court of Pakistan public portal (scpk.gov.pk)
- PLD / SCMR published reports (require permission to republish)
- Use Admin → Judgments to upload one at a time with the PDF extractor

---

## Step 6: Mobile responsiveness ⬜
Most Pakistani users will access this on a phone. Audit and fix the React pages for small screens.

Priority pages: Chat, Law search, Section view, Complaint navigator, Lawyer booking.
