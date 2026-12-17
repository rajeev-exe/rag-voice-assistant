# Active React architecture

Launch one loopback FastAPI worker with `.venv/bin/python run.py all --port 8501`. The React bundle and live WebSocket share that port. Port 8502 belongs to the legacy relay. A second launcher probes the running application.

| Pipeline | Entry and data flow | Observable output |
|---|---|---|
| Knowledge | `platform_api.upload_stream` → `Store.add` → `parsing.pages` → `core.ingest` → `SessionSearch.prepare` → atomic snapshot replacement | Extraction and chunk counts, completed embedding batches, elapsed time, document map |
| Intelligence | `platform_api.chat_events` → `intelligence.intelligence` → workspace retriever → optional rerank → budgeted context → provider or local excerpts → citation and support checks | Retrieval attempts, ranks, context IDs, provider, model, support status, timings |
| Voice | React `capture` → browser recognition or PCM worklet and same-origin WebSocket → mutable interim and committed final text → same chat endpoint → browser synthesis → resume | Transcript, observed amplitude, turn state and available latency boundaries |

A server-issued HttpOnly cookie selects one temporary document library, index, exact-answer cache and SQLite history. Conversations within that browser workspace share documents and have separate histories. Evidence-only answers can be reused for the same runtime, owner, chat, scope, corpus version, model configuration, original question and previous subject. Hosted answers bypass the cache. Semantic answer caching remains deferred.

Exact cosine search uses local BGE-small weights, one encoder lock and batches of eight. BM25 remains usable without weights. Optional model loads in the active app use cached weights only. A snapshot replacement retains the old active version if parsing or new embedding preparation fails. Same-name updates replace active chunks; an identical hash skips processing. Historical message text survives a document change until chat deletion or runtime shutdown.

Prompt-like text in selected evidence triggers a warning and exclusion. Server-issued local ownership, structured prompts, source-ID checks and numerical checks address different failure modes. Human review remains necessary for semantic entailment. This configuration supports local browser workspaces. SSO, enterprise tenants and independent security assurance remain outside the verified scope.

Legacy Streamlit components retain their previous storage and authorization model. The runtime cleanup applies to the active React launcher.
