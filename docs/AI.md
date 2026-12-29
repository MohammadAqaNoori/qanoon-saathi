# AI in Qanoon Saathi

## What it does today
The app works fully without AI (rules + search). AI is an optional layer that only *rewords* what the search found.

| Feature | Without AI | With AI on |
|---|---|---|
| Ask (chat) | Quotes the best-matching sections | Plain-language answer written from those sections, with [1] [2] citations |
| Contract check | Rule-based risky-clause flags | Same flags plus a short plain summary |
| Document clause helper | Fixed sentence template | A drafted clause marked "for lawyer review" |

## Turn it on
1. Get an API key at console.anthropic.com (paid, pay per use; a chat answer costs a fraction of a cent on the default small model).
2. In `backend/.env` set `AI_ENABLED=true` and `ANTHROPIC_API_KEY=...` (optionally `AI_MODEL=`). Restart uvicorn.
3. Ask a question in the chat. Answers made with AI are flagged `ai: true` in the stream's `meta` event.

## Do I need to train a model? No.
Training a model on your law folder is not needed and would be worse: a trained model can quietly invent sections. This project uses **retrieval**: your laws are loaded into PostgreSQL (`scripts/ingest_laws.py`), the app finds the right sections, and the model is only allowed to explain those. So "my data" = ingest the full law folder. More laws in the database means better answers; no training run is involved.

## Safety is in code, not in the prompt (`app/chat/engine.py`, `app/ai/provider.py`)
- Emergency, self-harm and "should I sue / will I win" questions are handled by fixed wording before any model is called. Emergencies and self-harm never reach the model.
- If search finds no matching section, the model is not called at all (no improvising).
- The model only sees the retrieved sections; the source list shown to the user comes from the database, not from the model's text.
- A disclaimer is added by the server to every AI answer.
- Questions, passages and documents are passed as tagged data and the system prompt tells the model to ignore instructions inside them (prompt-injection defence). The model has no tools and no database access.
- Any failure (network, bad key, rate limit, empty reply) silently falls back to the rules answer. Error details and the key are never shown to users.
- Rate limits on chat, clause and contract endpoints still apply, which also caps cost.

## Limits to know
- Urdu questions are redirected to the Urdu guides; AI answers can be requested in Urdu when the profile language is Urdu, but quality should be reviewed by a native reader before relying on it.
- Anything sent to AI (the question and the retrieved sections, or the uploaded contract text) leaves your server and goes to Anthropic. Tell users in your privacy notice, and keep AI off for confidential uploads if that matters.
- Review flagged / thumbs-down answers in Admin → Answers; that is your quality loop.

## Swapping providers
Implement `LLMProvider` in `app/ai/provider.py` (5 methods) and return it from `get_provider()`. No other file changes.
