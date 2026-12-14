# React and live voice implementation checkpoint

## Acceptance status

The local document-to-answer workflow passed in Chrome. The microphone-to-answer transport passed with synthetic audio, a local Gemini-protocol fixture and an instrumented synthesis sink. Physical microphone recognition, Google account access, audible playback and free-account text generation remain open acceptance tests. No provider credentials were exercised during this implementation.

## Start the product

From the repository root with the existing virtual environment and built frontend:

```sh
.venv/bin/python -m uvicorn axiom.platform_api:app --host 127.0.0.1 --port 8510
```

Open http://127.0.0.1:8510. For a fresh checkout, install requirements.txt in the project virtual environment and run `(cd frontend && npm ci && npm run build)` using Node 22.12 or newer. The installed build in this checkout used the available Codex Node runtime and host npm CLI. Built assets and node_modules are ignored. The older Streamlit product and its port-conflict-aware launcher remain available through `.venv/bin/python run.py all`.

## Implemented architecture

| Area | Files and behavior |
|---|---|
| React | frontend/src/main.tsx, style.css, index.html and the frontend build manifests. React and TypeScript manage the library, history, shared conversation, Markdown, tables, code, citations and voice controls. FastAPI serves the compiled assets on the same loopback origin. |
| Microphone | frontend/src/speech.ts and frontend/public/pcm.js. Browser audio uses echo cancellation and a mono 16 kHz context. An AudioWorklet emits 100 ms signed little-endian PCM frames and flushes a short tail on manual end. Capture has a socket backpressure limit. |
| Live relay | axiom/platform_api.py and axiom/dictation.py. Binary browser WebSocket frames become base64 PCM in Google v1beta BidiGenerateContent realtimeInput messages over TLS. Setup waits for provider acknowledgement. Send and receive tasks share a five-minute deadline. The browser replaces interim text, appends VERBATIM final segments and retains editable text separately from the retrieval query. The relay sends no document vocabulary. |
| Routing | axiom/platform_api.py and axiom/routing.py. Typed and voice turns share the chat service. Authorized generation streams provider content as provisional text, then validates citation IDs before recording or speaking the final reply. A failed provider can reset the preview. Evidence-only mode uses excerpts from the local store. |
| Knowledge | Existing Store extracts PDF, TXT and Markdown. All four profiles select actual chunk size and overlap. A bounded progress queue carries extraction, chunk and index events to Knowledge Pulse. The React path uses BM25 and overlapping query terms. A pronoun follow-up can include one prior question. Document removal invalidates vectors and marks historical passages unavailable. The existing dense and hybrid implementation remains in the earlier application. |
| History | SQLite under the library's parent directory. The chats table stores ID, title, creation/update timestamps and pin. Messages carry ID, chat foreign key, modality, role, text, creation timestamp, JSON citation references, provider and model. A transaction saves both sides. Cascade deletion removes messages. Save history can be disabled. Search includes message bodies. Markdown and JSON exports run locally. Audio frames stay in memory. |
| Speech output | Browser SpeechSynthesis uses completed answers with citation markers stripped. Voice selection, rate, mute, replay and push-to-interrupt are available. Cloud capture reports real frame energy and uses a silence timeout. Browser recognition uses interim results and a pause in result updates. Recognition support depends on browser and vendor. |
| Configuration and learning | .env.example, .gitignore, requirements.txt, README.md, HANDOFF.md, DECISIONS.md, docs/API_SETUP.md and reader/06_PIPELINE_03_VOICE_INTELLIGENCE.md were updated. |

The selected cloud transcription model is gemini-transcribe-live-1. Google documents interim and committed events and both free and paid prices. Account-specific eligibility remains unverified. The React UI offers feature-detected browser recognition with a separate disclosure. Groq openai/gpt-oss-20b and OpenRouter openrouter/free are the default generation routes when explicitly authorized and marked free-verified. The actual returned model is recorded when supplied. [Google protocol](https://aistudio.google.com/docs/live-api/live-transcribe) · [Google pricing](https://aistudio.google.com/docs/pricing#gemini-transcribe-live-1) · [Browser recognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition)

## Local verification

- TypeScript type check and Vite production build passed. The production bundle was checked for the nonempty provider-key values from all local configuration entries.
- Python unittest discovery passed 65 tests. tests/test_platform_stream.py checks incremental provider deltas, returned model identity and final rejection of an invalid citation using a mocked provider.
- tests/react_browser.py ran installed Google Chrome 158 with Playwright, a temporary index and external inference disabled. It selected a real file under each profile, inspected processing results, asked a grounded question, opened supporting passages, reloaded and reopened the conversation, checked mobile width, and exercised deletion.
- tests/react_voice_fixture.py uses Chrome's synthetic microphone, a real AudioContext/AudioWorklet, a real local WebSocket and an in-process provider double. It checks bounded PCM frames, visible interim replacement, final submission, the same conversation across dictation and Voice Live, a document-grounded answer passed to synthesis without citation markers, and cancellation. No completed audio upload is involved.
- A fixture run sampled 1,332.8 MiB summed RSS across 13 processes including Chrome, Playwright, the Python test/server and the sampling process. Shared pages can count more than once. This is one snapshot with synthetic text and no dense encoder loaded. Peak memory, production concurrency, WER, true transcription latency, actual first-token latency and speech-to-playback time remain unmeasured.
- Existing NASA retrieval measurements remain in eval/. This checkpoint adds no independently validated benchmark, measured retrieval improvement or claim-support score.

Reproduce from the project root after building:

```sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/python tests/react_browser.py
PYTHONPATH=. .venv/bin/python tests/react_voice_fixture.py
```

## Screenshots

screenshots/react contains real Chrome captures 01 (home), 02 (studio), 03 (upload result), 05 (completed Knowledge Pulse), 06 (chat), 07 (history), 09 (source drawer), 11 (voice workspace at rest) and 18 (mobile). The synthetic uploads processed too quickly for a verified mid-chunk capture. No screenshots of simulated cloud inference, recognition or audible playback are presented. The remaining requested screenshots depend on live account access or pending React features.

## Required configuration and device verification

The existing local .env contains duplicate provider key names. The loader takes the first value, which is empty for each provider. Later entries contain values. Rotate exposed keys, consolidate each provider to one entry locally, verify account billing and model eligibility, and apply the flags in docs/API_SETUP.md. Keep keys out of chat and frontend configuration. This implementation left the private file untouched.

Use a nonconfidential document and microphone. Say “Explain the difference between verification and validation.” Confirm words appear before the sentence ends. Compare final text with your speech, inspect the returned passage, listen to the answer and interrupt playback. Repeat for a second turn and a denied microphone permission. Record browser, provider and observed timings only after performing this test.

## Outstanding scope

P0 acceptance depends on the live account and human device checks above. The browser recognition alternative has been wired but its vendor service has not been exercised. Server generation cancellation depends on disconnect detection and the upstream read timeout. Evidence-ID checks do not establish claim entailment. Extended spoken sessions, overlapping UI actions and provider endpoint timing require further real-device testing.

The React workspace has one local knowledge library. Dense ingestion in React, PDF.js, per-claim checks, document comparison, controlled research, separate workspaces, Reader and Observatory parity, and the new 20-question evaluation remain outstanding. No autonomous research workflow is enabled. Separate authenticated tenants, managed retention and production deployment remain outside this implementation. Historical conversations retain their original evidence snapshots until deleted.

Dependency license declarations for frontend packages are recorded in frontend/package-lock.json. React, React DOM, react-markdown, remark-gfm and Vite declare MIT; TypeScript declares Apache-2.0. Review transitive notices, provider terms, model licenses and document redistribution rights before commercial reuse.
