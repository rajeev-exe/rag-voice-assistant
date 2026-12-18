# Implementation guide (for maintainers and buyers)

## Build order used
1. Parsing and chunking with real offsets.
2. Embeddings and BM25, then RRF fusion.
3. Generation with citations and an evidence policy.
4. Evaluation set and metrics (measure before tuning).
5. Voice pipeline.
6. Single-stage UI driven by backend events.

## Rebuilding it yourself
- **Chunker:** headings -> paragraphs -> sentences; keep bullets and table rows whole; 10–15% overlap;
  store char offsets and assert `text[start:end] == chunk`.
- **Embeddings:** FastEmbed `BAAI/bge-small-en-v1.5`; batch 16–32; cache by chunk hash; keep the model
  loaded as a lazy singleton; never delete weights during session cleanup.
- **BM25:** build incrementally per document.
- **Fusion:** `rrf = sum(1 / (60 + rank))` across the two lists.
- **Evidence:** do not refuse on a score threshold; check coverage, retry once, then decide.
- **Events:** emit `chunk_created`, `embedding_batch`, `index_progress`, `ingest_ready` from the real pipeline.

## Frontend contract
The UI only understands the events in `frontend/src/api/events.ts`. To change backends, edit
`frontend/src/api/live.ts` (endpoints and field mapping). Modes: `mock` and `live`.

## Operations
- Start: `.venv/bin/python run.py all --port 8501`
- Environment: `.env` holds provider keys; never commit it.
- Model cache: `~/.cache/rag-bridge-fastembed`.
- Restart clears all session data by design.

## Adding an LLM provider
Add a provider class beside the existing Groq/Gemini/OpenRouter ones, register it in the provider list,
add a setting, and cover it with a test that uses a fake response.

## Optional local LLM (Ollama)
Not required. Useful for offline use, privacy and rate-limit relief. On 8 GB RAM use a small quantized
model (about 1B–3B parameters) and expect slower answers than hosted providers. Keep it behind a setting.

## Checklist before selling or deploying
- [ ] Choose a license
- [ ] Remove personal documents and test fixtures with private data
- [ ] Rotate and remove all API keys from history
- [ ] Add authentication if used by more than one person
- [ ] Re-run evaluation and replace the numbers in the README with your own
