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

## Proposed next milestone

Verify the lexical baseline against the NASA seed questions, inspect misses, and add meaningful retrieval tests before changing retrieval logic. Expand the evaluation set and validate page labels before treating results as representative.

## Resume decisions
Retained fixed page windows after the sentence-boundary BM25 trial tied the baseline. Kept the lightweight term-overlap reranker on development improvement with unchanged four-question held-out MRR. Both experiments and the display thresholds are recorded in PROGRESS.md. Streaming uses local WebRTC and CPU tiny.en with VAD. Installed distribution metadata identifies faster-whisper, CTranslate2 and streamlit-webrtc as MIT, and aiortc and PyAV as BSD-3-Clause. Playwright for browser verification is Apache-2.0. Review the model card, bundled codec libraries, transitive dependencies and corpus terms before commercial redistribution.
