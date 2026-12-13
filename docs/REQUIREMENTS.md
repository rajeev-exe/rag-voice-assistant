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
