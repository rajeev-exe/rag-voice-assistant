# Requirements and decisions

## Milestone 1: ingestion baseline

- Implemented before this milestone: UTF-8 TXT/MD and PDF extraction, page-level metadata, overlapping word chunks and JSON persistence.
- Verified locally: TXT metadata, overlap and JSON round trip; blank PDF handling; extraction of the local NASA PDF (297 physical pages, 897 chunks, at least one chunk on each page). Eight unit tests pass with Python 3.14.10 and pypdf 7.3.1. This does not establish text extraction accuracy or retrieval quality.
- Requirement: every extracted chunk must retain its source filename, physical page number and stable content-derived document ID; TXT uses page 1. Verification: automated tests plus manual PDF inspection. Page numbers are physical PDF pages, not necessarily printed page labels.
- Requirement: blank or unextractable pages must not create empty chunks; an entirely empty corpus must be rejected by the index builder. Verification: blank PDF unit test; builder rejection remains to be tested.
- Requirement: local processing uses CPU, with no external document upload; optional embeddings use at most batch size 8. Verification: code inspection; runtime resource consumption has not been measured.
- Proposed: measure peak memory and cold/warm latency on the target laptop; set acceptance thresholds after baseline measurements. No performance target or quality claim is verified yet.
- Decision: preserve the existing lightweight parser and 180-word windows with 35-word overlap for the baseline. This is simple and traceable but does not preserve layout or understand tables.
- Risks: filename collisions can make source references ambiguous; image-only pages need OCR; whole-file hashing and in-memory chunk storage grow with corpus size. PDF extraction quality requires manual sampling.
- NASA systems engineering approach: express verifiable requirements, record design choices and risks, then verify components and validate end-to-end behavior against representative questions.

## Product recovery milestone — 2026-12-14

- Root cause: the initial `RAG Assistant` workspace excluded the only
  `Knowledge Studio` upload branch. The workspace list also omitted the three
  primary customer workspaces.
- Decision: retain Streamlit for the working fallback. The failure was routing
  and widget lifecycle, not a backend limitation. Defer React/FastAPI migration
  until a verified capability gap requires it.
- Decision: use a bounded daemon ingestion worker and a 100 ms fragment poll
  instead of synchronous callback rendering. Never fabricate elapsed or
  remaining-time values.
- Decision: reset all active and fallback customer knowledge data, while
  preserving source code, tests, virtual environment, credentials, docs,
  evaluation reports, and synthetic test fixtures.

### Learning questions

1. Why can a source file contain a working upload widget while the browser has
   no accessible upload control?
2. How do Streamlit widget keys and session-state reruns affect file selection
   and navigation?
3. What evidence distinguishes browser microphone capture, relay connection,
   and successful transcription?

### P1 UI learning questions

1. Which Streamlit capabilities are sufficient for a reliable upload and chat
   workflow, and which require custom components?
2. How should real ingestion events be transported without fabricated progress
   or artificial delays?
3. What tradeoff does retaining Streamlit introduce compared with a
   React/TypeScript/FastAPI migration?

## Proposed next milestone

Verify the lexical baseline against the NASA seed questions, inspect misses, and add meaningful retrieval tests before changing retrieval logic. Expand the evaluation set and validate page labels before treating results as representative.

## Resume decisions
Retained fixed page windows after the sentence-boundary BM25 trial tied the baseline. Kept the lightweight term-overlap reranker on development improvement with unchanged four-question held-out MRR. Both experiments and the display thresholds are recorded in PROGRESS.md. Streaming uses local WebRTC and CPU tiny.en with VAD. Installed distribution metadata identifies faster-whisper, CTranslate2 and streamlit-webrtc as MIT, and aiortc and PyAV as BSD-3-Clause. Playwright for browser verification is Apache-2.0. Review the model card, bundled codec libraries, transitive dependencies and corpus terms before commercial redistribution.

## React live transcription milestone

Added a same-origin loopback React/FastAPI entry point after inspecting the Streamlit checkout. Reused its document snapshot and provider router. The dedicated relay omits document-derived vocabulary to avoid transmitting library names or passages during recognition. Account verification stays separate from browser protocol testing. Three walkthrough questions are in reader/06_PIPELINE_03_VOICE_INTELLIGENCE.md.

## V3 milestones

## V6 environment and measured performance

Use the installed Fedora host Node through `flatpak-spawn --host`; the editor shell is a Flatpak runtime. Cache only the registered Qdrant BGE-small ONNX conversion under `~/.cache/rag-bridge-fastembed`, outside application session storage, and load it offline after download. FastEmbed lists the conversion as MIT; review the upstream BAAI model card and bundled notices before commercial reuse. Keep one CPU encoder and batch size 8. Warm it in a background startup thread because the resume profile attributed about half of cold processing to model load. The new span chunker keeps exact extracted-text offsets and complete sentences. It deliberately retains an oversized sentence as one chunk if the source has no safe boundary.

Learning questions: How do CPU cold-start and first-inference costs differ? When does a heading detector over-segment a PDF? Why must session-data cleanup leave public model weights intact?

**P0.** Partition the existing stores by local browser capability. Keep the retrieval and answer traces in the same temporary workspace. Learning questions: Which lookup first enforces ownership? What label distinguishes missing retrieval from context loss? Why can perfect recall coexist with a wrong answer?

**P1.** Share the chat engine for every transcript and use browser speech playback. Optional local transcribing uses one cached tiny.en model. Learning questions: When can interim text change? Which event approximates first audible output? How does cancellation discard stale UI events?

**P2–P3.** Stage vectors before publishing a version. Keep table and graph grammars opt-in. Learning questions: Which failures leave the old version searchable? Why must contradictory sources retain both citations? How does a two-edge join preserve provenance?

**P4.** Capture synthetic screenshots in Chromium and retain per-case measurements. Learning questions: Which voice checks used a real recognizer? Why can a single repeated audio fixture underestimate P95? Which observations require a physical speaker?

No new required runtime package. Optional cached weights used in verification include BGE-small, Xenova MiniLM reranker and faster-whisper tiny.en. Commercial redistribution still requires checking each weight conversion, upstream model card, inference package and fixture generator license. Weights and the eSpeak fixture-generation library are excluded from the repository.

The published BGE-small ONNX conversion and tiny.en conversion both list MIT. The MiniLM conversion card identifies its upstream model; review the weight files and notices before redistribution. [BGE conversion](https://huggingface.co/Qdrant/bge-small-en-v1.5-onnx-Q) · [tiny.en conversion](https://huggingface.co/Systran/faster-whisper-tiny.en) · [MiniLM conversion](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2)
