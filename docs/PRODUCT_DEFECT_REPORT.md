# RAG Bridge Product Defect Report

Status date: 2026-12-14

## Summary

The reported upload failure was reproduced in Chromium. The application started in the
`RAG Assistant` workspace, while the upload implementation existed only in the
`Knowledge Studio` branch. The workspace list contained only `RAG Assistant`, so
the upload branch was unreachable. This explains why a browser test could not find
an upload input even though `st.file_uploader` existed in source.

The customer knowledge store was also not empty: `data/knowledge/snapshot.json`
contained `Resume_FEB.pdf`, legacy manifest/chunk files contained NASA, the LLM
project blueprint, and the demo IT policy, and fallback indexes remained available.
The authorized knowledge reset removed those files and reinitialized an empty store.

## Defect findings

| Defect | Actual root cause | Fix / status | Verification |
|---|---|---|---|
| BUG-001 Upload hidden | Initial workspace and workspace list excluded Knowledge Studio; upload branch was unreachable. | Implemented and verified: Knowledge Studio is the initial workspace and primary navigation exposes it. | Chromium browser test found an actual file input and selected files. |
| BUG-002 Upload/index failure | Upload branch was unreachable. A separate widget identity issue also allowed profile reruns to invalidate uploader state. | Implemented and verified: explicit uploader key, background ingestion worker, and persistent profile key. | Browser smoke uploaded two TXT files and produced a ready index. |
| BUG-003 Assistant understanding | Upload was inaccessible; stale fallback indexes also remained available. | Implemented and verified: empty reset, upload/index flow, cache invalidation, synthetic browser question. | Groq answered “Ananya Rao” from a synthetic Meridian document with `[S1]` source. |
| BUG-004 Microphone | Browser capture and relay lifecycle were not exercised by the existing test. | Implemented and verified with fixture microphone: fake-device capture, permission grant, WebSocket 8502 connection, local fallback, stop lifecycle. | Chromium produced no page errors and displayed local fallback / dictation finished. |
| BUG-005 Cluttered UI | Existing UI was a single legacy workspace with hidden navigation. | Partially implemented: primary workspace navigation, branded empty state, and restrained orange palette. | Desktop Chromium screenshots and navigation checks. |
| BUG-006 Only two processing modes | `st.select_slider` did not expose `High` in the actual browser DOM. | Implemented and verified: horizontal radio with Low, Medium, High, High Precision. | Chromium verified all four labels and selection. |
| BUG-007 Branding unclear | Initial title was “RAG Assistant” and the RAG Bridge wordmark was absent. | Implemented and verified: RAG Bridge / Voice Assistant header and onboarding heading. | Chromium screenshot and text checks. |
| BUG-008 Developer Observatory | Existing observatory was technically dense and mixed with Reader content. | Partially implemented: existing diagnostics remain available, but the requested tabbed redesign is incomplete. | Existing unit/browser navigation checks. |
| BUG-009 Reader organization | Reader was an expander in the observatory. | Partially implemented: allowlisted Reader remains functional. | Browser navigation to Project Overview passed. |
| BUG-010 Document understanding degraded | Stale fallback index and inaccessible upload flow. | Implemented and verified for synthetic evidence. | Browser-grounded answer and source citation passed. |
| BUG-011 Basic frontend | Streamlit was evaluated as the root cause, but the actual P0 failure was workspace routing. | Decision: retain Streamlit as the working fallback; do not perform a broad React/FastAPI rewrite without a verified need. | Browser workflow passed after routing fix. |
| BUG-012 Progress inadequate | Synchronous callbacks were not reliably delivered to the browser before ingestion completed. | Implemented and verified: bounded daemon ingestion worker and 100 ms Streamlit fragment polling. | Browser smoke completed; live stage capture was not reliable enough to claim. |
| BUG-013 Voice incomplete | The component and relay existed, but no real browser microphone test was present. | Implemented but not verified on real hardware: fixture microphone/relay lifecycle passed. | Real permission, speaker output, and actual hardware remain external checks. |
| BUG-014 Seed interference | Authorized demo files and fallback indexes remained in project storage. | Implemented and verified: scoped deletion and empty-store reinitialization. | Store reported 0 documents, 0 chunks, vectors invalid. |
| BUG-015 Tests missed usability | Existing browser test could not find the uploader and stopped at the first inaccessible control. | Implemented and verified: browser test now checks all four profiles, upload, ready state, query, source export, voice submission, and Reader navigation. | `tests/browser_smoke.py` passed. |

## Scoped deletion manifest

The following repository-local paths were deleted only after resolving them inside
the repository and confirming no project-owned app or relay process was running:

- `data/knowledge/.lock`
- `data/knowledge/chunks.json`
- `data/knowledge/manifest.json`
- `data/knowledge/snapshot.json`
- `data/knowledge/vectors.json`
- `data/knowledge/vectors.npy`
- `data/index/chunks.json`
- `data/demo_index/chunks.json`

The directories were re-created. The active store then reported 0 documents,
0 chunks, and no valid vectors.

## Remaining limitations

- Real microphone permission and audio-device behavior remain hardware/browser dependent.
- Browser SpeechSynthesis playback was not verified on a real device.
- The observatory and Reader are improved only partially; a full tabbed redesign remains.
- Live extraction/chunk/embedding screenshots were not reliably captured; the
  implementation emits actual events, but the browser capture is incomplete.
- React/TypeScript/Vite/FastAPI migration was deliberately deferred because the
  P0 failure was routing and widget lifecycle, not a backend limitation.
