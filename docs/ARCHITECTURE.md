# Architecture

Local files → pypdf / UTF-8 → page-level overlapping chunks → atomic JSON corpus snapshot → BM25 and optional FastEmbed vectors → exact cosine or RRF → selected passages → evidence-only display or Groq → citation-ID validation. Voice uses Streamlit audio input and Groq transcription before the same query function. The server runs as one local Streamlit process; it has no authentication.

`axiom/core.py` contains extraction and retrieval. `axiom/store.py` provides a single-writer local store. `axiom/generate.py` handles the generation request and validates citation identifiers. `app.py` owns UI orchestration, `run.py` launches modes, `eval/run.py` preserves the legacy four-question evaluation and `eval/compare.py` evaluates the current managed store. The existing `axiom` package name is retained for compatibility.

JSON is suitable for a small corpus, not transactional multi-user storage. BM25 scans each chunk; exact vector search scales linearly with the number of vectors. A production system would require durable transactional storage, authentication, document access control, per-tenant isolation, auditability and robust operational testing.

The current primary UI uses three workspaces and an expandable Developer Observatory. `legacy_app.py` retains the previous Streamlit interface. `axiom/config.py` loads optional `.env` values, and `axiom/routing.py` implements opt-in bounded hosted-provider fallback. `axiom/core.py` emits extraction/embedding callbacks and the UI renders those events within the Streamlit process. It does not implement a React frontend, SSE, WebSockets, live speech recognition or genuine response streaming. Vector metadata is written for new builds; legacy vectors lack this fingerprint.
