# RAG Bridge handoff

This is a partial implementation, not the complete acceptance target. See docs/REQUIREMENTS.md for traceability. Pending: transactional index state; reliable progress callbacks; document/category filters; full retrieval trace; answer evaluation and validated 20+ question set; TTS; real voice and generation tests; proper browser inspection; 100-question interview bank; production security; memory guard; complete UI metrics and monitoring; accessibility; deployment verification. Advanced multi-tenant features and FastAPI remain deferred.

Local source PDFs and generated knowledge are intentionally ignored by Git. Existing NASA and blueprint PDFs were ingested locally. Do not upload them or private data to a public service without checking rights and authorization.

## Verified in this session

- Python 3.14.10; 15 unit tests passed. Provider tests were mocked.
- Ingested NASA: 297 pages with extracted text, 897 chunks; blueprint: 10 pages, 23 chunks; IT policy: 1 page, 1 chunk. Total 3 documents, 308 pages with text, 921 chunks.
- CPU FastEmbed BAAI/bge-small-en-v1.5 built 921 × 384 vectors in 104.2 seconds, peak process RSS 406.1 MiB (includes model download/initialization; Linux `getrusage` maximum RSS). No application-wide peak measured.
- On the four-question existing NASA seed and three-document index: BM25 mean page recall@5 0.750, median 7.36 ms; dense 0.750, 13.11 ms; hybrid 0.750, 13.29 ms. Timing excludes model/index initialization. These labels were not independently verified in this session; sample is too small for meaningful comparison.
- Streamlit health endpoint returned HTTP 200; each of eight available pages loaded without an AppTest exception; an evidence-only query displayed five sources. Visual browser inspection was not performed.
- Groq generation and transcription have not been exercised with real credentials; speech synthesis is not implemented.

## Next steps

1. Replace two-file manifest/chunk updates with transactional storage; add crash recovery and concurrent reader tests. Track embedding model/version and fingerprint in vector metadata.
2. Add document filtering, reproducible metric output and manually verified held-out source labels; measure P95 only with adequate sample sizes.
3. Split UI/query/voice orchestration into testable shared services; implement bounded context, richer traces and speech playback.
4. Verify external calls with a user-configured free account, and run a real browser accessibility and usability review. Never transmit private documents without authorization.
5. Complete the interview bank and documentation; provide read-only deployment using explicitly distributable material only.

## Current session update

- No Groq key is configured; real generation and transcription remain blocked. Browser speech controls were added but actual browser execution and audio playback were not verified.
- Corpus writes now use a single atomic JSON snapshot, with the original files used as an import fallback until the first update. A simulated replace failure preserves the old snapshot; full power-loss and concurrency testing remain. Vectors are invalidated before corpus changes. Existing index and vectors were preserved.
- Document/category scope, searchable chunks, 11 navigation sections, session-state pipeline cards and Linux memory/disk observability were added. Monitor events and industrial styling remain partial.
- Added `eval/nasa_reference.json`: 20 answerable cases with excerpts checked against extracted NASA pages and two refusal prompts. Four answerable cases are designated held out, but they were authored in the same session and have not been independently reviewed. See `eval/latest_results.json` and `eval/held_out_results.json`; answer quality/refusal remains unmeasured. The prior `eval/session_results.json` baseline was not changed.
- Added a 100-question interview bank and demonstration script. Twenty-five unit tests passed; all 11 sections passed AppTest loading; four launcher health checks returned HTTP 200 and test servers were stopped. AppTest peak RSS was 168.1 MiB; the earlier embedding build peaked at 406.1 MiB.
- Next: real Groq and browser tests with a permitted account/browser; independently review labels and add multi-passage examples; evaluate faithfulness and refusal; improve progress events, ranking trace, vector model/version compatibility and concurrent reader behavior; complete accessibility and visual review. See `docs/FINAL_IMPLEMENTATION_REPORT.md`.

## Voice Assistant interface session

- Current interface: three Streamlit workspaces, chat session, shared document scope, recorded voice and browser play/stop, and a Developer Observatory. `legacy_app.py` preserves the previous interface. Streamlit callbacks report actual completed extraction pages and embedding counts; remaining-time estimates are indicative. The decorative voice orb is not audio-reactive.
- Four chunk profiles are recorded on new document metadata. Corpus updates invalidate vectors. Newly generated vector metadata records the model and chunk-ID fingerprint; legacy vectors without metadata retain the prior shape-only check. Full incremental embedding, memory-pressure guard and concurrent-reader stress tests remain.
- Groq/OpenRouter routing is default-off and requires separate environment flags. OpenRouter accepts only `openrouter/free` or `:free` IDs and requests a zero prompt/completion price ceiling. No keys were configured and no live provider request was sent. Groq free-plan eligibility is not programmatically guaranteed. `run.py test-providers` tests the configured route with synthetic evidence only after explicit authorization.
- An isolated temporary NASA store produced 297 page events, 897 chunks, and 897 × 384 vectors; embedding generated 113 progress events in 98.5 s, total 110.8 s, process peak RSS 383.2 MiB. Reopening it and querying hybrid for logical decomposition returned 5 hits, with first hit on physical page 72. Temporary test data were removed; the existing index was preserved.
- Current evaluation on 20 answerable questions: BM25 page hit@1/3/5 .400/.750/.750, MRR@5 .567, median 5.99 ms; dense .400/.450/.550, .439, 11.99 ms; hybrid .500/.700/.800, .595, 12.48 ms. This set is exploratory and incomplete; generation and refusal remain unmeasured. See `eval/session_voice_ui_results.json`; prior results were preserved.
- All four UI launch modes returned HTTP 200; Streamlit AppTest loaded three workspaces and executed a text query. Browser tooling and microphone access were unavailable, so no requested screenshots, recording, visual QA, voice playback or live transcription tests exist.
- Remaining: live browser/microphone QA; authentic interim transcription and real audio-reactive visualization; actual voice loop; real provider access and answer/refusal validation; complete source-drawer/conversation features; genuine stream generation; bounded corrective retrieval; profile comparison; polished mobile testing; authenticated production deployment. No enterprise security claim is appropriate.

## Reading Studio and verification session

- Current managed index is **one NASA document and 734 chunks**, which differs from the historical three-document/921-chunk baseline. Rebuilt a 734 × 384 vector index in 99.3 seconds, peak process RSS 478.4 MiB. Existing documents and user changes were preserved.
- 38 unit tests passed. Four launcher health endpoints returned HTTP 200. An evidence-only query and the Reader's next navigation ran in Streamlit AppTest. This is not browser visual or microphone verification. Provider keys were not configured; no live request was sent.
- New current-corpus evaluation `eval/session_current_nasa.json`, n=20: BM25 hit@1/3/5 .500/.650/.750, MRR@5 .592, median 4.85 ms; dense .300/.450/.500, .377, 9.92 ms; hybrid .450/.700/.800, .573, 10.73 ms. Labels are incomplete and differ in corpus/chunking from prior runs; no answer quality or refusal claims follow.
- Added 18 allowlisted `reader/` files and an in-app Reader, plus a chunk-size histogram, exact shared-boundary inspection, retrieval-mode comparison and answer/source export. Explicit extraction/chunk progress events are tested. No calibrated match percentages, relevance categories, factual-support checks, reranking, audio waveform, live transcription or contradiction detection were added.
- The requested `Lakeview_Resort_Handbook_UPLOAD.pdf`, `RAG_Test_Sheet_DO_NOT_UPLOAD.pdf` and `test_set.jsonl` were absent. No resort data were ingested or test results invented. NASA/resort mixing and planted-instruction tests remain blocked. The local conflicting-document test verifies retrieval of both passages, not contradiction handling.
- Existing uncommitted `app.py` edits and untracked screenshots predated this session and have been preserved. A pre-work empty checkpoint was created; avoid inadvertently staging the user's screenshots or unrelated app changes.

## Product recovery session — 2026-12-14

### Implemented and verified

- Reproduced the upload failure in Chromium: the initial `RAG Assistant`
  workspace hid the only upload branch.
- Added Knowledge Studio, AI Assistant, and Voice Intelligence as primary
  workspaces; Knowledge Studio is now the initial workspace.
- Restored the actual file picker and stable uploader widget identity.
- Exposed all four processing profiles as selectable radio controls.
- Added a bounded background ingestion worker and polling fragment for actual
  extraction/chunk/embedding events.
- Reset the authorized customer knowledge store to empty.
- Verified browser upload, index, grounded query, citation export, voice text
  submission, and Reader navigation.
- Verified a synthetic Meridian Engineering document in Chromium with Groq
  `openai/gpt-oss-20b`; the answer cited `Ananya Rao` from `[S1]`.
- Verified Chromium fake-device microphone capture, permission grant,
  WebSocket 8502 connection, local fallback, and stop lifecycle.
- Verified all 64 Python tests and duplicate-launch prevention.

### Architecture decision

The Streamlit frontend was retained. The P0 root cause was workspace routing and
widget lifecycle, not an inability to invoke the Python RAG engine. A React/
FastAPI migration was deferred because it would duplicate backend logic without
resolving the verified failure.

### Remaining external checks

- Real microphone permission and actual audio-device behavior.
- Real browser SpeechSynthesis playback.
- Reliable live-stage screenshot capture; the browser capture was incomplete.
- Full observatory/Reader redesign and React migration.

### Final reset requirement

Remove synthetic test data from the active store before handoff. The final
customer application must start with 0 documents, 0 chunks, and no valid vectors.

## React and voice checkpoint

Start the React application using the React conversation workspace instructions in README.md. The prior Streamlit launcher remains available. See docs/NEXT_GENERATION_IMPLEMENTATION_REPORT.md for browser verification, account requirements and outstanding acceptance tests.

## Session workspace

Launch with `.venv/bin/python run.py all --port 8501`. The launcher reuses a healthy React runtime. FastAPI serves the React build and relays live audio on the same port. Port 8502 belongs to the legacy relay. The active path is run.py → axiom/platform_api.py → session_history, session_search, Store, Retriever and provider routing. The React composer and voice panel share one chat stream. app.py, legacy_app.py and components/ remain fallback or test entry points. No first-party files were deleted.

Uploads, vectors and SQLite history belong to the current backend runtime. Refresh retains saved turns. Restart cleans the temporary library; local cleanup cannot determine external provider retention. Previously created persistent legacy data is outside this cleanup. Physical microphone recognition and audible playback still require device testing.

Continued verification: Chromium exercised two-file synthesis, conversation rename
and delete, and the launcher reused the same runtime ID. The active runtime was
then restarted to leave documents and conversations empty.

## V3 active handoff

Start the current React app from the repository root with `.venv/bin/python run.py all --port 8501`. A healthy instance is reused. Set `RAG_LOCAL_SPEECH=true` before starting a fresh process to select the verified tiny.en rolling recognizer. Application restarts discard private session data. Preserve existing running workspaces when testing; the browser scripts launch separate loopback runtimes.

The active implementation and measured results are in [the ten-question map](docs/interview-map.md), [the evaluation results](eval/synthetic/results.json), [the three-way comparison](eval/synthetic/placement.json), and [the device matrix](docs/voice-tests.md). Evidence-only and hosted generation share the same ownership partition and turn trace. The optional RAGAS adapter builds synthetic EvaluationDataset inputs when RAGAS is installed. This integration has not been run with a judge.

**Exact next acceptance task:** On the target Fedora laptop, open the voice overlay, activate the physical microphone, ask the calibration question, hear the validated answer and interrupt it. Repeat with a spoken ID, noise and a long mid-sentence pause. Record the final transcript, playback-start event and actual device outcome in docs/voice-tests.md. Current Chromium evidence covers real recognition from a file-backed microphone and separate playback callbacks from a synthetic sink.

Remaining engineering work includes stronger claim entailment, accurate reference resolution over enumerated alternatives, broader table/relationship grammars and robust caption/PDF layout extraction. OCR branches need testing with installed Tesseract. The current comparison uses a small synthetic corpus and the profile ablation uses short documents. Larger held-out corpora and varied audio recordings are needed for generalization claims. Automatic acoustic barge-in, semantic answer caching, production identity, managed vector backends and large-scale capacity tests remain open. Hosted transcription was not exercised in the V3 device run.

The V1–V12 mocked browser event suite passed, including low-confidence review, manual interruption, numeric/ID read-back, shortened speech, recognition-error recovery and two submitted questions. Investigate the optional Whisper process's shutdown semaphore warning before long-duration device soak testing.

## V4 voice-first accuracy recovery · 2026-12-17

## V6 measured checkpoint · 2026-12-17

Branch `v6-perf`; baseline commit `39ff432`. The terminal is a Flatpak editor shell. `flatpak-spawn --host` reaches Fedora 44 with Node 24.23.0 and npm 11.21.3. Python and `.venv` are 3.14.10. Vite 7.3.8, TypeScript 5.9.3 and React 19.3.1 build on the host. The backend served the exact new production index `index-BnTfnRyd.js` at the checkpoint. The BGE-small ONNX model was downloaded through FastEmbed's official registered Qdrant distribution to `~/.cache/rag-bridge-fastembed`; a local query embedding had 384 dimensions. The application now loads that cache offline and warms the singleton in a background startup thread. BM25, dense and hybrid each returned the labelled synthetic chunk. Groq and OpenRouter completed synthetic provider checks; Gemini timed out after 30 seconds, so its availability is unresolved. No private resume content was sent to a provider.

The actual `/home/rajeev/Documents/Resume_FEB.pdf` has 2 pages, not 3. Baseline isolated profile (3 old chunks): read 1.09 ms, save 0.10, extraction 43.76, cleaning 0.01, chunking 0.08, model load 1075.86, embedding 1037.36, BM25/index 0.49; total 2158.75 ms, peak 340.5 MiB. Baseline NASA (297 pages, 734 old chunks): extraction 12391.07 ms, model load 601.41, embedding 112846.08, index 71.61; total 125926.59 ms, peak 733.5 MiB. The profiler is `eval/profile_upload.py` and prints all stages. It excludes network transit and React rendering; these were measured separately.

With the model prewarmed and the new sentence/section span chunker, the resume produced 11 chunks. Warm isolated profile: read 0.09 ms, save 0.07, extraction 33.70, cleaning/sections 0.28, chunking 0.45, model load 0, embedding 542.39, index 0.46; total 577.44 ms, peak 298.7 MiB. A separate warm FastAPI upload took 689.2 ms and peaked at 367.5 MiB. The earlier warm API measurements were 660.9 and 904.5 ms with the prior chunker; these are separate runs, not a controlled repeated-trial distribution. NASA was not reprofiled after the change.

The chunker now groups exact source spans on sentence boundaries, records character offsets, chunk index and parent section id, and detects short visible PDF headings. All 11 resume chunks matched offsets in the PDF-extracted text. The developer chunk map shows actual backend chunks and renders at most 50 buttons at a time. Chromium measured 46.4 ms from opening the 3-chunk map to its first row. The idle orb animation and animated shadow were removed; active microphone amplitude drives transform through a ref and requestAnimationFrame, stopping in hidden or idle states. Chromium landing measurement was 59 fps before and 58 fps after; no frame-rate gain is claimed. One baseline long task was 74 ms. Production build id after UI changes is `index-BnTfnRyd.js` only if the build index still reports that name; check `frontend/dist/index.html` for the current exact asset.

The three reported resume queries were reproduced in Chromium on the actual PDF and returned cited non-refusal answers after document-derived alias matching and generic typo correction. A later section-aware API replay confirmed answered statuses for `Tell about Raj.`, `Tell about Rajiv Gandhi.`, `his skills` and `his projects`, and a partial document summary for the typo query. These statuses do not independently establish answer correctness. Screenshots are under `screenshots/v6/`. Python suite: 84 passed. The last frontend build passed TypeScript and Vite. The three local browser runtime servers used for testing were stopped; session data was cleared by backend shutdown.

Step 6 deletion is pending: vulture, knip and depcheck are absent, and no file is proven unused. No files were deleted. Step 7 advanced feature comparison is pending. Also pending: independent NASA page/answer evaluation after the new chunker, render and long-task before/after under matched workload, live microphone/speaker verification, Gemini provider diagnosis, and a complete held-out query comparison. Preserve the 8-chunk initial embedding batch limit from AGENTS.md; do not increase it to 16–32 without revisiting that instruction. Exact startup: `.venv/bin/python run.py all --port 8501`.

Learning questions: Which PDF heading patterns improve retrieval without misclassifying prose? What is the correct latency target when embedding time scales with sentence count? How can an import-graph audit prove deletion safety for dynamic FastAPI routes and lazy React views?

### Current verification addendum

The active V4 React bundle was rebuilt with the Node binary already installed under the Codex runtime. Chromium screenshots of the new landing page, knowledge-ready state, synthetic profile answer, and listening drawer are in `screenshots/v4/`. The drawer screenshot uses a fake Chromium microphone; it does not show an interim transcript. The real local-Whisper interim test from V3 remains the last verified acoustic path.

An existing local `data/knowledge/snapshot.json` contained seven chunks from `Resume_FEB.pdf`; no private content was sent to a provider. A local lexical replay reproduced false refusals. `Who is this document about?` had no BM25 candidate because its words did not appear in the resume. Other questions retrieved relevant chunks but local verbatim extracts failed the sentence-level paraphrase validator. Pronoun follow-ups ranked the name-heavy opening ahead of topical project sections. The updated engine uses the sole document's opening for a document-subject question, treats directly extracted local passages as cited evidence, searches the topic independently for pronoun follow-ups, and requires the queried name to appear in evidence. A replay with the same resume chunks returned answered status for 8 of 11 prompts, one partial summary, one correct clarification, and one unsupported-question refusal. These are statuses; answer correctness was not independently graded. The actual uploaded PDF bytes were not available in this runtime; the snapshot is a prior extraction.

The actual NASA PDF was re-extracted in memory to 897 chunks. With the available BM25 mode, the 15 requested prompts yielded 11 answered statuses, one partial summary, and three refusals (including Bitcoin). The two supported refusals were the simple-English logical-decomposition paraphrase and the comparison follow-up; generic-language and follow-up rewriting were subsequently adjusted but the full NASA extraction was not repeated. These results do not establish answer correctness or reference-page recall. The local BGE cache is missing (`/tmp/fastembed_cache/bge-small-en-v1.5`), so dense and hybrid retrieval cannot be verified in the current runtime. The earlier page-level NASA benchmark in `eval/resume_nasa.json` is exploratory and predates these changes.

English settings now exist on browser recognition, local Whisper, Groq recorded transcription and Gemini setup, but the original Hindi-character incident was not captured with provider metadata. Its exact origin remains unverified. The browser blocks Devanagari transcripts before submitting them to RAG. Physical microphone and audible speakers remain unverified.

Current test evidence: 82 Python tests passed before the final small follow-up-word edit; 13 focused V3 tests passed after the retrieval changes; TypeScript check and Vite build passed. Keep the isolated screenshot runtime stopped after use. Exact startup: `.venv/bin/python run.py all --port 8501`.

Learning questions: How should a sole-document subject query retrieve an identity without exposing contact details? Which source-bound checks should supplement local verbatim extraction? How can missing local model weights be restored without changing the application's session-only privacy contract?

Verified:
- Resume_FEB.pdf extracted 3,914 characters across 2 pages with 4 chunks and no replacement characters. Its profile text contains the name, education, skills and professional experience.
- The resume false-refusal cause was evidence sufficiency, not PDF extraction: `enough()` required rigid exact overlap and did not recognize profile, skills, education or project sections.
- Name/profile queries and programming-language questions now pass the real isolated Resume_FEB.pdf check. `how is rajeev` is a clarification, and pronoun follow-ups resolve when prior person context is supplied.
- Browser recognition is configured for `en-US`; Gemini Live setup now declares `en-US` and `en-IN`; Groq recorded transcription explicitly requests English and temperature zero; local Whisper already transcribes in English.
- The React landing changes are present, with a central orb and hidden-by-default text composer. VS Code reports no TypeScript or CSS diagnostics.
- Full Python suite: 80 tests passed. Python compileall passed.

Measured but incomplete:
- Actual NASA isolated retrieval with 897 chunks: BM25 Recall@1/3/5 0.250/0.250/0.417, dense 0.250/0.583/0.583, hybrid 0.250/0.333/0.500 across 12 labelled cases. Printed and physical NASA page labels require independent review before treating these numbers as an answer-quality benchmark.
- Logical decomposition and the process-categories examples were retrieved in top-k. Some technical topics and Phase E need corrected source-page labels or deeper candidate review.
- Today's Bitcoin question is intentionally outside the handbook; retrieval can return weak nearby pages, and answer generation must refuse without fabricated current data.

Not verified:
- No frontend bundle was rebuilt because Node/npm is absent from the available shell. Existing `frontend/dist` was not replaced.
- No Chromium screenshot was captured for the redesigned interface.
- Physical microphone, acoustic barge-in and audible speakers remain unverified.
- No live hosted provider request or answer-judgment benchmark was completed in this environment.

Learning questions:
1. When should profile-section synonyms contribute to evidence sufficiency without weakening unsupported-answer safeguards?
2. How can printed handbook page labels be mapped unambiguously to physical PDF pages for held-out evaluation?
3. Which English transcription result is authoritative when browser, local Whisper and hosted Gemini disagree?

Exact startup: `.venv/bin/python run.py all --port 8501`

## V8 active checkpoint
Work branch `v8-stage-ui`, based on clean `v7-ui-cleanup`.
| Frontend file | Responsibility |
|---|---|
| main.tsx | Existing application orchestration, upload/chat streams, voice lifecycle, drawers |
| Sidebar.tsx | Sessions, document list and tool buttons |
| Answer.tsx | Safe Markdown, citations, answer actions and feedback |
| speech.ts | Existing browser/STT capture and audio analyser |
| Labs.tsx | Evaluation, comparison, failures and chunk inspection |
| Reader.tsx / ReaderCode.tsx | Lazy project learning reader and formatted code |
| style.css | Existing interface styles |
See docs/V8_STATUS.md for V8 decisions and measured results. Historical results above are not V8 measurements.

## V8 Phase B/C continuation checkpoint

- Phase B and C are committed on `v8-stage-ui` (`4218ad3`, `5a51d12`).
- Next exact tasks:
  1. D1: define and emit schema-versioned ingest/query events and the documented document event-log endpoints.
  2. D2/D3: add event-order/offset/batch tests and re-profile resume/NASA stages.
  3. E1-E5: implement transform lane, text canvas, replay/scrubber, chunk interactions and NASA virtualization.
  4. F1-G2: split transcript/answer/composer features and lazy observatory/settings/palette overlays.
  5. H-J: performance/accessibility/cleanup/full browser verification and final report.
- C is partial: a Canvas 2D Fibonacci sphere is wired to the voice drawer and amplitude ref, with reduced-motion fallback and unit geometry coverage. WebGL, full state motion, audio analyser/VAD, fallbacks and measured 60 fps are not complete.

## Live frontend connection — 2026-12-18

Work is on `v8-new-frontend`. Preserved the incoming UI replacement and all `frontend_old/` files. Changed only `frontend/src/api/live.ts` within frontend source; set ignored `frontend/.env` to live mode. Added Accept-negotiated SSE wrappers in `axiom/platform_api.py`, `docs/API_MAP.md`, and `tests/test_live_sse.py`. Existing NDJSON routes, launcher, static mount, retrieval/generation logic and provider integrations remain intact.

Root causes: the adapter omitted `/api/health` workspace initialization and required upload profile, expected live SSE from a JSON event-log route, and called nonexistent `/api/ask`. Upload now streams directly; chat uses a bounded per-adapter conversation ID and current upload scope. SSE answers deliver validated final text in one token event, avoiding unvalidated provisional text that this UI cannot retract. This is streamed transport, not incremental verified token generation.

Verified: TypeScript/Vite production build using already installed local packages (no install; reused ignored node_modules links). Full Python suite: 86 passed. Added real consecutive TestClient requests for ingest event order, chat/citations, refusal, ingestion error and independent workspace cookies. Chromium at localhost:8501 uploaded actual Resume_FEB.pdf (2 pages, 11 chunks), displayed a cited response to “Tell about Rajiv Gandhi”, and exercised mocked English SpeechRecognition (`en-IN`) plus speech output callback. Backend test runtime disables external inference; no private resume text was sent to hosted providers. Backend restarted to load SSE support; previous session data were cleared.

Not verified: physical microphone/speakers, hosted STT/providers, independent answer correctness, the broader intelligence recovery regressions, NASA retrieval/refusal metrics or baseline comparison. Retrieval logic intentionally unchanged for this connection task. Existing `engine.ts` sets vectors equal to chunks at readiness; its display is unreliable when embeddings are unavailable. This was documented instead of changing a second frontend source file against the edit restriction. Identity questions before upload are also still blocked by that engine. No observatory/reader overlays added.

Startup: `.venv/bin/python run.py all --port 8501`. The active verification server uses `ALLOW_EXTERNAL_INFERENCE=false GENERATION_FREE_VERIFIED=false`.

Learning questions: How should the UI represent missing embeddings? When can validated answer text be streamed safely? How should conversational scope change when a second document is uploaded?

NASA ingestion follow-up: actual local handbook completed in the isolated temporary backend: 297 extraction-page events, 2,179 chunk-created events, real batches through embedding, and final ready at 252,888.9 ms. Chromium showed moving counters without page errors; final browser counters were not verified. A duplicate browser replay was stopped to avoid repeating the embedding run. Temporary port 8503 runtime was stopped; port 8501 remains active. These are ingestion observations, not retrieval-quality or answer-evaluation metrics. Mocked speech test verifies callbacks and English configuration only.

## V9 final intelligence and UI checkpoint — 2026-12-18

- Branch `v8-new-frontend`; stage design retained, frontend_old untouched. Missing frontend source was restored from the committed stage. User-supplied README/docs archive was found locally and imported, then README/features were updated against actual code. No dependencies, services or models installed; no push.
- Fixed persona routing, concept/typo/pronoun handling, bounded profile context, navigation hygiene, balanced comparison retrieval and labelled source fallback. Conversation operations read current-chat server history and actual prior citations. General AI is opt-in. Provider failures/support rejections have distinct safe diagnostics. Turn IDs deduplicate retries in a bounded runtime cache.
- Added a focused multiline composer, readable scrollable Markdown subset, source expansion, real trace/history/chunk/Reader/evaluation overlays, measured mic-amplitude response and a labelled recorded fallback. Stop cancels client work and capture; provider work already sent may finish. No simulated answer streaming or vector counts.
- Verified 95 Python tests, TypeScript/Vite build (`index-ODtnyKEB.js`), actual API resume/NASA conversations and actual production Chromium workflows. Full NASA: 297 pages, 2,179 chunks, 1,800 vectors, 208,914.8 ms. Status-based supported refusal rate 0/11 resume and 0/6 NASA/conversation; unsupported food/salary refused 2/2. The matched key document baseline already had 0/3 refusals, so no invented improvement is claimed there. Independent correctness/entailment grading remains NOT VERIFIED.
- Private local API replay disabled external inference. Actual browser resume turns used existing authorized provider settings. Public NASA screenshots are under screenshots/v9/. Mocked speech callbacks and batch-STT UI are verified separately; physical mic/speakers, live Ollama, actual Senior Analyst upload and combined Whisper/BGE/LLM peak RAM are unverified. Manual device checklist: docs/guide/05-VOICE-INTELLIGENCE.md.
- Docs: docs/DIAG_V9.md, docs/V9_RESULTS.md, docs/FEATURES.md and 12 guides under docs/guide/ (40 actual-code interview Q&As). Results: eval/v9_matched.json, eval/v9_release_api.json, eval/v9_browser_release.json. Remaining commercial work includes reproducible dependency locking, independent grading, authenticated authorization, retention/deployment hardening and exact dependency/model/data license review. Free hosted tiers are not an unlimited commercial SLA.

Learning questions: How can support checks accept paraphrases without accepting invented claims? How should summaries handle removed evidence and changed document scope? What acoustic test proves the assistant's speech is not captured as a new user turn?

Exact startup: `.venv/bin/python run.py all --port 8501`.
