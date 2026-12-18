# Feature status — V9 code audit

Implemented means present in code; verification limits are separate. See [DIAG_V9.md](DIAG_V9.md) and [V9_RESULTS.md](V9_RESULTS.md).

| Feature | Status | Evidence / limit |
|---|---|---|
| Intent router before retrieval | Implemented | Deterministic persona, general, document, comparison and ambiguous routes; unclear scope asks a question |
| General knowledge | Partial | Opt-in authorized LLM with explicit document disclaimer; calculator when unavailable; no live data |
| Grounded synthesis | Implemented | Authorized hosted providers or explicitly enabled local Ollama; citation/support checks; labelled fallback |
| Hybrid BM25 + dense + RRF | Implemented | Existing CPU BGE singleton and batch size 8; V9 matched comparison evaluation is lexical only |
| Reranking | Partial | Heading/definition priority; cached cross-encoder remains optional; no independent reranker benchmark |
| Navigation hygiene | Implemented | TOC/list/index pages, dot leaders and repeated headers excluded from search; originals retained for navigation |
| Comparison | Partial | Independent subject retrieval plus heading candidates; verified phase-purpose sources; arbitrary comparison parsing remains heuristic |
| Adaptive profile context | Implemented | Source-derived resume metadata and bounded small-document context; RAG_CONTEXT_CHARS defaults to 12000 |
| Conversation memory | Partial | Bounded trace state, last entity/document/topic/scope and six recent assistant turn IDs; cookie workspace + conversation scoping; concurrent same-conversation ordering not guaranteed |
| Typo/name handling | Partial | Explicit typos and concept mappings; ambiguous fuzzy names require confirmation; no general spelling model |
| Evidence sufficiency | Partial | Requested-topic coverage and entity checks; one corrective retry and parent expansion; support is a proxy, not entailment |
| Text / Markdown / DOCX / PDF | Implemented | API fixtures cover all four; UTF-8 and BOM-marked UTF-16; no arbitrary legacy encoding detection |
| Page references | Partial | Physical pages preserved; NASA phase-purpose labels checked directly, other printed-page labels unreviewed |
| Privacy | Partial | Temporary runtime/workspaces, session cookie and conversations; no production authentication or tenant-isolation claim |
| Ollama | Partial | Existing adapter integrated behind OLLAMA_ENABLED=false, loopback URL and named preinstalled model; no live local model test or combined RAM test |
| Voice | Partial | Shared ask path, English recognition and speech output callbacks; physical audio not verified |
| Markdown answers | Partial | Safe DOM Markdown subset: paragraphs, bullets, bold, code and overflow tables; not full CommonMark |
| Observatory / Reader in new UI | Implemented | Compact overlays use actual final traces and existing Reader routes |
| Evaluation | Partial | Actual key-question API replay, synthetic fixtures, public NASA hosted synthesis; correctness and citation entailment not independently graded |
| Weighted RRF / semantic answer cache | Missing | Existing RRF and exact-answer cache retained |

License note: no new dependencies or model downloads. Existing BGE and any user-chosen Ollama model require their license review before commercial reuse; no license is implied by a model being available locally.

Conversation operations use server-owned current-chat history and rebase actual citation IDs. Text and voice use bounded turn IDs and a 64-entry runtime deduplication cache. Physical voice remains unverified.

Final release verification: 95 Python tests and the production TypeScript/Vite build passed. Actual resume and full NASA browser sequences, source inspection, history and layout checks passed. Conversation summaries and prior-answer citation/simplification/expansion are implemented against server-owned history. The original floating-only input is replaced by an accessible composer without changing the stage design. Measured microphone RMS drives deformation; recognition/output callback tests and recorded-UI mocks are separate from still-unverified physical voice behavior. See V9_RESULTS.md for exact denominators and NOT VERIFIED items.
