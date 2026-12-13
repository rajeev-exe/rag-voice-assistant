# Requirements and status

| ID | Requirement and acceptance criterion | Component / verification | Status |
|---|---|---|---|
| R1 | Extract PDF, TXT, MD with source and physical page metadata | core.ingest; tests and NASA extraction | Verified for text, NASA extraction sampled only |
| R2 | Keep persistent local chunks, reject exact duplicates, invalidate vectors on changes | Store; unit tests | Verified for small fixtures |
| R3 | Retrieve evidence without external service | BM25; unit tests and seed evaluation | Verified |
| R4 | Dense and hybrid search with CPU embeddings | Dense, Retriever; real model execution | Verified on 921-vector index; see HANDOFF.md |
| R5 | Hosted response with existing citation IDs; evidence fallback | generate, UI; mocked citation tests | Partial; external API unverified |
| R6 | Audio transcription and grounded answer | voice UI and Groq HTTP | Partial; no credentials or TTS verification |
| R7 | Single-user interface and separate launcher commands | app.py, run.py | See HANDOFF.md |
| R8 | Quantify retrieval, generation, refusal and resources | eval and diagnostics | Partial; seed retrieval only |
| R9 | Secure multi-user deployment and isolation | Not implemented | Not implemented |

NASA-inspired practice: define stakeholder needs and measurable criteria, select a simple design, verify each component, validate the end-to-end workflow with actual users, record risks and configuration. This project is not NASA certified or affiliated.

| ID | Requirement and acceptance criterion | Component / verification | Status |
|---|---|---|---|
| R10 | Restrict query results to selected documents and categories | Retriever scope and UI; regression test | Verified using fixtures and automated scoped UI query; dense scoping not separately tested |
| R11 | Corpus metadata and chunks commit together | Store snapshot; simulated replacement failure | Verified for simulated interruption; power-loss and concurrent-reader stress not verified |
| R12 | Audible voice answer with play and stop | Browser speech controls | Implemented; actual browser execution unverified |
| R13 | At least 20 source-checked evaluation questions | `eval/nasa_reference.json` | 20 answerable plus two refusal prompts; extracted-text review only; held-out labels need independent review |

| ID | Requirement and acceptance criterion | Component / verification | Status |
|---|---|---|---|
| R14 | Three primary knowledge, assistant and voice workspaces | app.py, Streamlit AppTest | Implemented; visual browser review pending |
| R15 | External evidence stays local until explicitly authorized per provider | routing.py, mocked tests | Verified with mocks; live integration not tested |
| R16 | Show real page and embedding progress | ingestion and embedding callbacks | Implemented; NASA integration run recorded in HANDOFF.md |
| R17 | Genuine live interim transcription, audio-reactive orb and continuous voice conversation | Browser voice service | Not implemented |
| R18 | Actual screenshots of running application and voice flows | Browser QA | Blocked: browser unavailable |
