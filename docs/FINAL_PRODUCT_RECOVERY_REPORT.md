# RAG Bridge Final Product Recovery Report

Status date: 2026-12-14

## Outcome

This recovery restored the core customer workflow and verified it in Chromium:

1. Open RAG Bridge.
2. Upload a synthetic document.
3. Select a processing profile.
4. Build local chunks and embeddings.
5. Ask a document question.
6. Receive a grounded answer with a source citation.
7. Submit the same question through the voice workspace.

The active customer knowledge base was reset to empty. No NASA, blueprint, demo
IT-policy, Resume, or derived knowledge data remains in the active store.

## Frontend architecture decision

The existing Streamlit frontend was retained as the working fallback. The P0
failure was caused by workspace routing and widget identity, not by the inability
of Streamlit to invoke the Python RAG engine. A broad React/FastAPI rewrite would
not have resolved that root cause and would have duplicated backend logic.

The application now exposes Knowledge Studio, AI Assistant, and Voice
Intelligence as primary workspaces. The upload branch is reachable on startup.

## Implemented and verified

- Empty knowledge-base startup.
- Actual file picker and multiple-file selection.
- Stable uploader widget identity.
- Low, Medium, High, and High Precision visible and selectable.
- Real profile values passed to `Store.add`.
- Local extraction, chunking, embedding, persistence, and cache invalidation.
- Browser upload/index/query workflow.
- Synthetic grounded answer: “Ananya Rao” from a Meridian Engineering document.
- Source citation and source export.
- Groq provider readiness with `openai/gpt-oss-20b`.
- Chromium fake-device microphone capture and WebSocket relay lifecycle.
- Primary workspace navigation.
- Branded onboarding and orange industrial palette.
- Full unit suite: 64 tests.
- Browser smoke: upload, query, export, voice submission, Reader navigation.
- Duplicate launcher prevention.

## Implemented but not verified

- Real hardware microphone permission and audio-device selection.
- Real speech synthesis playback.
- Live extraction/chunk/embedding browser capture.
- Full observatory and Reader redesign.
- React migration.

## Blocked / external

- Real microphone and speaker behavior depends on the user's browser permission
  and device availability.
- Browser SpeechSynthesis availability depends on installed local voices.

## Actual provider and voice configuration

- Generation provider: Groq.
- Actual model: `openai/gpt-oss-20b`.
- Provider test: completed successfully with synthetic evidence.
- Local embedding model: `BAAI/bge-small-en-v1.5`.
- Local voice fallback: faster-whisper `tiny.en`, CPU/int8.
- Recorded-audio fallback: Groq `whisper-large-v3-turbo`, only when authorized.
- Browser playback: `SpeechSynthesis`, only when a local English voice exists.

## Files changed for recovery

- `app.py`: workspace routing, primary navigation, branding, empty state,
  four profiles, stable uploader identity, background ingestion worker.
- `tests/browser_smoke.py`: profile selection, upload, query, export, voice
  submission, Reader navigation.
- `docs/PRODUCT_DEFECT_REPORT.md`: root causes and verification.
- `docs/FINAL_PRODUCT_RECOVERY_REPORT.md`: this report.

## Actual screenshots

The browser capture set is in `screenshots/final/`. The 01-04, 08-17 captures
are genuine Chromium screenshots. The live extraction/chunking/embedding captures
remain incomplete because the current ingestion completes faster than the
browser can reliably observe the intermediate stage; no fabricated progress
screenshots were added.

## Startup and verification

```bash
.venv/bin/python run.py all --port 8501
```

Local URL: `http://127.0.0.1:8501`

The launcher prevents duplicate Streamlit servers. The existing relay uses
`ws://127.0.0.1:8502`.

## Final knowledge state

The synthetic test document used for browser verification was removed from the
active customer store. The final store is reinitialized to 0 documents,
0 chunks, and no valid vectors.
