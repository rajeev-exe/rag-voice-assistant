# How RAG Bridge works

## Knowledge Studio

A PDF, TXT or Markdown document is validated and hashed with SHA-256. Identical file bytes are rejected as duplicates. PDF text is extracted by physical page with pypdf; plain text is read as UTF-8. Text is split into overlapping word windows and each chunk retains a source, page and stable document-derived ID. The four intensity profiles set window size and overlap for newly ingested documents; they are starting points, not accuracy guarantees. Metadata records the profile. Inputs are document bytes and profile; output is a local atomic JSON corpus snapshot. PDF figures, tables and scanned pages can be missed.

Callbacks from `ingest` report completed pages and the number of chunks actually produced. FastEmbed emits progress after completed vectors. The UI uses those events; it does not estimate progress during initial model loading. The optional remaining-time estimate uses elapsed time per processed page and can be inaccurate. The `Store` single-writer lock and atomic snapshot update reduce partial updates; corpus changes invalidate vectors before rebuilding. The app builds local 384-dimensional BGE-small embeddings in CPU batches of eight. Full-corpus embedding can be slow; it is not incremental. Alternatives include section-aware chunking and a transactional database, but each needs evaluation and adds complexity.

## AI Assistant

A question and optional document scope go to `Retriever.search`. BM25 ranks matching words; optional dense search compares normalized vectors using cosine similarity. Hybrid mode combines ranks using reciprocal rank fusion. The output is a list of `(Chunk, score)` pairs; scores are ranking signals, not calibrated confidence. A limited follow-up heuristic adds the preceding user question for certain short phrases. It is not a general conversational memory model or an autonomous agent.

`routing.answer` assembles up to 12,000 characters of labelled evidence and, only when explicitly authorized, calls Groq then an authorized OpenRouter free route. Returned IDs are checked against supplied evidence. An invalid ID produces refusal. This check does not prove support, eliminate prompt injection, or reliably detect all unsupported questions. On provider failure the UI clearly shows evidence-only mode. Responses are not streamed. A better alternative would independently evaluate evidence sufficiency and factual support before answering, but that is not implemented or verified.

## Voice Intelligence

The browser records audio through Streamlit's audio widget. Clicking Transcribe explicitly sends it to Groq Whisper when the separate audio flag is enabled. The returned transcript remains editable and is submitted to the same retrieval and generation code as typed questions. Browser `speechSynthesis` provides play and stop controls, if supported. No interim transcription, audio-reactive orb, auto playback, streaming, interruption loop or real microphone verification is implemented. Text remains available if audio fails. Browser voices may be local or remote depending on the browser.

## Engineering and interviews

The architecture separates local extraction, retrieval, provider routing and UI. It uses callbacks rather than server-sent events or WebSockets for in-process progress; browser updates still depend on Streamlit rendering. Tests cover invalid input, atomic replacement, scoped retrieval, no-network defaults and mocked provider failures. The exploratory reference set evaluates labelled physical-page retrieval, not answer quality. The baseline and new results are stored separately.

Think in terms of requirements, alternatives, failures and evidence. Verification checks whether the system meets its requirements; validation checks whether it solves the user's real problem. Before production, add access control and tenant isolation, independent evaluation labels, factual-support checks, durable model identity, robust concurrency and operational monitoring.

Interview prompts: Why overlap chunks? What does a citation-ID check prove? Why are BM25 and cosine scores not probabilities? When can audio or evidence leave the laptop? Why might hybrid search underperform either component? What happens if the embedding model changes? How would you verify a follow-up question? Why isn't this fixed workflow a multi-agent system?
