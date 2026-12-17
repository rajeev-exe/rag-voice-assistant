# Resume ledger

## Phase 0
Resumed `main` at `24e05cb`. The worktree already contained uncommitted Reader, evaluation, UI, screenshots and regression changes; they were preserved rather than reverted. `HANDOFF.md` records the historical isolated 897-chunk build and later 734-chunk managed corpus. The only requested fixture found in the repository was `nasa_systems_engineering_handbook.pdf`; the resort handbook, answer sheet and `test_set.jsonl` were absent.

Existing resume evidence:

- `HANDOFF.md` records 38 unit tests passed, four launcher health endpoints returning HTTP 200, and a prior evidence-only query/Reader AppTest check.
- `HANDOFF.md` also records that real Groq/OpenRouter generation, browser playback, real microphone capture and live transcription remain unverified.
- `reader/` contains 18 allowlisted documents and `axiom/reader.py` supplies the app reader.
- Current managed index differs from the historical baseline: `HANDOFF.md` records one NASA document and 734 chunks, while the isolated historical run recorded 897 chunks.
- The worktree is dirty before this run (`HANDOFF.md`, `README.md`, `app.py`, `axiom/core.py`, `docs/FINAL_IMPLEMENTATION_REPORT.md`, regression/routing tests, new reader modules, screenshots and test files).

Phase 0 completed: repository state, diff, recent commits and progress notes were inspected. Existing work is retained. The next checkpoint will contain only this progress update.

Learning questions: Why checkpoint local changes? Why isolate test indexes? Why compare only like-for-like corpora?

## P1 partial
Display at most three passages with query-term matches, extract up to three matching sentences, retain raw text in expanders and report routing fallback reasons. A lexical gate can miss paraphrases. Fixed word windows respect page boundaries. Header removal and structure-aware chunk comparison remain open. Baseline tests passed (38). Live synthetic provider probe succeeded on Groq.

Learning questions: What does a valid citation prove? Which paraphrases can lexical filtering miss? Why preserve raw chunks?

## P2 partial
Show startup library access, file reads and expanded question status. Visual verification pending. Learning questions: Can startup finish before a repaint? Why count completed pages? When does the embedding model load?

## P3 styling
Replaced orange CSS and set the framework dark theme. Added focus rings and blur with opaque fallback. Learning questions: Which colors come from Streamlit? Which panels remain readable without blur? How is reduced motion respected?

## P4 and Phase 1
Installed faster-whisper and streamlit-webrtc in the existing venv. The local microphone branch loads tiny.en on CPU, applies VAD and supports partial and editable final text. Physical microphone still unverified. Browser verified three workspace screens, Reader Next and a public NASA query with visible search status and source expanders. Confirmed localhost:8501. Current NASA benchmark in eval/resume_nasa.json. In-memory chunk experiment: 220-word windows with 35-word overlap yielded 734 chunks; choosing the last sentence end between words 141 and 220 yielded 762. Both BM25 runs had hit@1 .50, hit@5 .75 and MRR@5 .592. Retained existing chunking.
Learning questions: What bounds interim decoding cost? Why use voice activity detection? What does a simulated microphone verify?

## Phase 2 partial
Browser file-backed WebRTC microphone produced partial and final English text during capture; recognition errors included “Just knock” for “ask not”. Added explicit local-only browser speech voices, speed/replay/stop and sentence display. Measured retrieval stages, session feedback and on-demand PCA map. Cosine match score = round(100 × cosine), clamped to 0–100. For the 16 development NASA questions, the 10th percentile and median of the best gold-page cosine were .677 and .741. Below .677 is hidden; .677 to below .741 is Partial, then Strong. Other-page 95th percentile .694 shows overlap. These are provisional thresholds and can miss paraphrases or misclassify new domains. BM25 alone has no percentage.
Learning questions: How does PCA lose information? Why can a high cosine return the wrong fact? Why restrict speech to local voices?

## Phase 2 excerpt and reranking trial
Local reranking orders five hybrid candidates by the count of distinct matching query terms, preserving fusion order for ties. On the saved NASA results, development MRR@5 moved from .554 to .661 (16 questions); held-out MRR@5 stayed .646 (four). Kept the lightweight reranker in the UI. These scores precede display filtering. Added highlighted excerpts, source comparison, sampled chunk previews and a failed-ingestion retry label. Existing callback regression caught the added sample field; updated the exact schema assertion. Blocked the named evaluation fixtures at ingestion.
Learning questions: What does the held-out result establish? Why preserve tie ordering? Why keep full chunks accessible?

## Phase 3
Both authorized providers answered public probes. Synthetic injection and unavailable-information probes passed; conflicting breakfast times led to refusal. Isolated browser upload, embedding, query, fallback banner and source rendering succeeded. The PCA map rendered. A hot server retained an old retriever method after the API signature changed, causing a query TypeError. Restarting the local launcher restored the NASA query; verified expanded evidence and map in Chromium. Eleven real retrieval weak cases and dispositions are in reader/11_AI_EVALUATION_AND_TESTING.md. No resort or test-sheet data were indexed.
Learning questions: Which candidate misses can reranking fix? What does a refusal on conflicting evidence leave unresolved? Why retest after restarting a hot server?

## Scope and validation refinements
Added local low-confidence transcript confirmation, evidence playback, limited conflicting-number comparison, in-app guide links and five excerpt/fixture regressions plus a numeric disagreement regression. A conflict is marked only for otherwise identically worded excerpts from distinct documents. General contradiction detection remains open.
Learning questions: Which conflicts escape literal comparison? What happens without a local synthesis voice? Why validate a Reader link against an allowlist?

## Phase 4
Updated the Reader with stage-by-stage tables, provider setup, blueprint differences, failure analysis, local voice verification and a 100-question interview bank with expanded spoken answers and 25 priority questions. Chromium verified Previous, Next and an allowlisted chapter deep link. At 390 px viewport width the Observatory had no horizontal page overflow. Startup loading appeared in a browser animation frame. The physical Chromium microphone request returned NotSupportedError; the file-backed stream verified edit and submit through to cited results. Re-running the historical 0687f84 tree produced exactly 34 passing tests. Current suite: 44 passing.
Learning questions: When does a source link provide evidence? Which answers require a human reviewer? Why separate device verification from browser simulation?

## Display verification
Default source previews now use at most two matching sentences and prefer complete sentences. The local reranker trial retained the same MRR after common-word cleanup. Added actual vector write progress, explicit semantic retry, sampled chunk motion and a timed journey display. A fresh isolated end-to-end upload verified ready status, evidence-only routing, match display and source rendering.
Learning questions: Why keep counts visible after a short stage? Which phrase needs the full chunk? Why distinguish writing vectors from computing them?

## Additional voice and source checks
An isolated two-document run verified numerical disagreement display, extraction and chunk counts, retrieval journey rendering and answer/source export. Broader semantic disagreements require manual review. The local decoder recognized the museum ticket and spoken-injection test phrases and misheard a ticket ID, an ambiguous question and “verification.” See the voice chapter for actual output. A direct file decoder test exposed PyAV 19 incompatibility with faster-whisper's metadata_errors argument. PyAV 16.1.0 decoded the same file and the file-backed browser microphone again reached edited submission and a cited answer. Runtime and browser-test dependencies are recorded separately.
Learning questions: What changed when noise was added? How can a dependency satisfy pip but fail at runtime? Why distinguish a decoded instruction from an executed instruction?

## Verification scope and files

Plain-language generated answers, source extracts, local streaming speech, real progress, the Explorer and Reader are present. Recognition quality, physical audio and out-of-domain match scores remain open. The resort handbook, expected-answer PDF and 38-question JSONL are absent. No resort per-question scores, mixed-corpus results or planted-page-7 results are available. An isolated public probe covers a similar instruction only.

The first full NASA UI probe missed the transient extraction label and timed out even though the persisted index and a separate query succeeded. Extraction and chunk counts are now retained in separate visible elements. An isolated two-source browser test verified both retained counts. An actual browser playback-control test with a simulated voice exercised sentence progression, stop, replay and speed. The browser did not emit verified audible speech.

### Absolute document paths

- `/home/rajeev/Documents/Project current/RAG Model/reader`
- `/home/rajeev/Documents/Project current/RAG Model/PROGRESS.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/00_START_HERE.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/01_PROJECT_OVERVIEW.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/02_INSTALLATION_AND_EXECUTION.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/03_FREE_API_CONFIGURATION.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/04_PIPELINE_01_KNOWLEDGE_STUDIO.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/05_PIPELINE_02_AI_ASSISTANT.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/06_PIPELINE_03_VOICE_INTELLIGENCE.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/07_PYTHON_CODE_WALKTHROUGH.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/08_AI_MODELS_AND_ALGORITHMS.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/09_SYSTEM_DESIGN_AND_ARCHITECTURE.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/10_AI_ORCHESTRATION_AND_AGENTIC_RAG.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/11_AI_EVALUATION_AND_TESTING.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/12_INTERVIEW_QUESTIONS_AND_ANSWERS.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/13_PROJECT_DEMONSTRATION_SCRIPT.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/14_CURRENT_STATUS_AND_LIMITATIONS.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/15_TROUBLESHOOTING.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/16_FUTURE_PRODUCT_ROADMAP.md`
- `/home/rajeev/Documents/Project current/RAG Model/reader/17_LEARNING_CHECKLIST.md`
- `/home/rajeev/Documents/Project current/RAG Model/eval/session_current_nasa.json`
- `/home/rajeev/Documents/Project current/RAG Model/eval/resume_nasa.json`
- `/home/rajeev/Documents/Project current/RAG Model/requirements-browser-test.txt`

## Final isolated NASA browser run

The repeat upload after retaining the extraction label showed extraction and embedding in Chromium. Ready reported 734 chunks, 734 × 384 vectors and 126.6 seconds. The isolated Streamlit server process had a 553,072 KiB RSS high-water mark (540.1 MiB) at ready, including the UI server. A question about logical decomposition then displayed the sources. This measurement uses the Medium profile; the earlier 110.8 seconds and 383.2 MiB belong to the separate historical run.

Learning questions: What work is included in end-to-end ingestion time? How does server RSS differ from total machine memory? Why can a smaller index still take longer in another run?

The current session first inspected c748112 and created the inventory checkpoint 24e05cb. The broader Phase 0 handoff above also describes the view after that first inventory commit. Existing screenshots and VS Code settings were left outside the commits.

## P1 generic display cleanup

Display cleanup now removes standalone page numbers, NASA and generic copyright/confidential footer text, and joins hyphen line breaks before sentence selection. A focused test covers a generic footer and a NASA running header. Full suite: 45 passing.

Learning questions: Why remove page noise before sentence ranking? Which footer text can contain a valid source sentence? What should remain in the full-chunk expander?

## Current run · item 1 microphone diagnosis
Working tree at start was clean except pre-existing untracked `.vscode/` and `screenshots/`. HEAD was d073f98, matching the supplied checkpoint. The app enables the WebRTC component with no ICE servers and requests microphone capture in its browser iframe. Prior headless Chromium returned `NotSupportedError` for `getUserMedia`. The runtime container has no attached ALSA device nodes visible in its device namespace, while the host has ALSA capture devices. This points to headless/container device exposure rather than a Python transcription exception. It does not establish that Rajeev's physical microphone or regular browser works.

Added an in-app status that checks browser API support, enumerated audio inputs and permission. It gives separate guidance for unsupported context, no input, denied permission and other capture errors. Audio capture remains local. Python compilation passed. The manual browser result still must be checked on the user's machine. Physical microphone status: Unverified.

Manual check: launch the app, enable Use live local microphone, allow microphone access for 127.0.0.1, choose the real input and press START. Confirm partial words appear while speaking, pause for final text, edit it, and submit. If the status reports an error, follow its browser/device instructions and record the exact displayed error.

Learning questions: Which process owns browser microphone permission? How can container device access differ from host access? Why can simulated frames not verify a physical microphone?

## Current user task · Item 1 false refusal
Inspected the live retrieval path, router and generation prompt. The question returns page 13 at cosine 0.9035, so the UI's .677 cutoff retains it. Router payload includes the question and selected chunk text with source/page and [S1] IDs, bounded to 12,000 characters. The generation instruction requires cited factual claims and asks for an exact refusal only when evidence is insufficient. Groq's request uses 800 output tokens. Response parsing reads `choices[0].message.content`, accepts the exact refusal, and otherwise replaces an answer lacking valid supplied citation IDs with that refusal.

Replayed the same question against the currently configured Groq route and the same selected NASA context. Groq returned a correct cited definition with model openai/gpt-oss-20b. Therefore the fixed cutoff and current parser did not cause this replay's refusal. The original refusal is consistent with an intermittent model refusal. Added a conservative recovery for that exact provider refusal: return a query-matching sentence verbatim from the already retrieved evidence with its source ID. It cannot introduce facts outside the supplied chunk. Empty evidence still returns the refusal. Unit regression covers the page-13 definition and an unsupported no-evidence query. Targeted routing suite: 12 passed.

Learning questions: What exact content reaches the provider? What failure can a deterministic extractive recovery handle? Why does a retrieval score not establish answer correctness?

## Current user task · Item 2 shared library scope
Existing uploads are already appended to the same persistent corpus with per-document chunk IDs and source/page metadata. Duplicate SHA-256 detection and document removal are implemented. Replaced the multi-select that implied no selection semantics with an explicit “All documents” default and optional single-file search. Both typed and voice paths use the shared active scope. Targeted store and routing tests passed. Running browser verification of the selector remains pending.

Learning questions: Which store operation prevents duplicate chunks? Why default to all documents? How do chunk IDs preserve source identity?

## Current user task · false-refusal guard
Ran the full suite first: 47 tests passed before edits. Tightened extractive recovery so it only returns a sentence when every meaningful question term appears in that sentence after simple word-form normalization. Added the NASA-salary regression. The related NASA definition no longer triggers an answer to salary, while the page-13 definition and empty-evidence refusal regressions pass. Targeted routing suite: 13 passed. This conservative rule may decline valid paraphrases.

Learning questions: Why is topical similarity insufficient? Which morphology does this small normalizer handle? Why prefer a safe refusal on an uncovered question?

## Current user task · Item 3 single page
Changed the default interface to one RAG Assistant page with upload/library, conversation, document scope and local voice companion controls on the same scrollable page. Navigation links target those sections. Developer Observatory remains separate. Chromium on the running localhost app verified the page title, document, conversation and voice sections and confirmed legacy AI Assistant/Voice Intelligence workspace navigation is absent. Full 48-test suite passed. Items 4–7 are not complete yet.

Learning questions: How can anchors reduce navigation friction? Which components share a single conversation state? Why keep diagnostics separate?

## Current user task · Item 4 voice modes
Added three modes with Live voice assistant as default, a prominent listening toggle, and conditional recorder or file picker for Push to talk and Upload audio file. Live mode uses the local transcription path without requiring Groq. Python compilation passes. Chromium verified the default mode and microphone toggle. The automated dropdown-switch browser script timed out, and AppTest cannot initialize the WebRTC media component. Push-to-talk/file-mode interaction is therefore Partial pending browser validation. Physical microphone stays Unverified.

Learning questions: Which audio leaves the machine in each mode? What does the large listening toggle control? Why can AppTest fail for browser media components?

## Current user task · Item 5 spoken operation commands
Added a single configurable command tuple and case-insensitive terminal phrase stripping. Finalized local transcripts ending in one of the three specified phrases automatically submit the remaining question. Added an explicit Send button for manual submission. Unit tests pass for all phrases, punctuation and non-terminal occurrences. Running browser microphone recognition and command-triggered retrieval were not verified, so this item is Partial.

Learning questions: Why require the command at the end? What does removing command text protect retrieval from? How can an unclear transcript affect auto-send?

## Current user task · Item 6 score-based speech
Added a score-band policy using the best retrieved cosine score rounded to the displayed whole-percent value. The >=90 path only supplies a non-refusal provider answer containing a citation ID to speech controls. Scores 50–89 produce the related-passage sentence; below 50 produce no score and the not-clearly-mentioned message. Unit tests cover 90, 50, 49 and unsupported generated text. The UI path was not browser-verified and existing speech controls require a user Play action, so automatic read-aloud is not complete. Item 6 is Partial.

Learning questions: Which source score is used? Why require a cited generated answer in addition to the score? How can browser autoplay rules affect speech?

## Current user task · Item 7 companion
Added an opening greeting that reports actual indexed document count, plus Clear conversation and End session actions. Conversation remains in Streamlit session state and retains the existing follow-up heuristic. Compilation and full 51-test suite passed. Browser verification of these controls and spoken state guidance is pending. Session companion is Partial.

Learning questions: What should persist when a conversation is cleared? Which library state can be reported accurately? What does the follow-up heuristic remember?

## Current user task · browser verification follow-up
Attempted to verify the new single-page document selector and NASA question in Chromium against localhost:8501. The server health endpoint returned `ok`, but the rendered document contained only Streamlit's skip-to-content text and the selector did not appear. This browser check failed and is not counted as verification. The server log showed only the existing `st.components.v1.html` deprecation notices. Restart the app and inspect browser console/server logs before treating the page as Working. Items 1 and 2 browser verification remain pending.

## Current request · item 1 answering across documents
Reproduced the resume failure in Chromium against the existing indexed `Resume_FEB.pdf` (7 chunks). The browser returned the exact refusal even though the resume evidence contained three internships. A direct call to the current routing code answered correctly, which isolated the issue to a stale Streamlit process rather than the current full-library evidence path. Restarted the app from the current code, then verified live browser answers for internships, skills and education; an unsupported salary question returned the exact refusal. The live answer used all seven indexed chunks, despite cosine scores around 50–60%.

Extracted the small-library evidence selector into `axiom/core.py`: a corpus at or below 12,000 characters sends every chunk, while larger libraries retain the existing top-five candidates. No fixed cosine or display-sentence gate is used. Added focused unit coverage for resume evidence, NASA definition, two-file context and unsupported questions. Full suite: 56 passed. Code commit: `f7a5500`.

Learning questions: Why can a hot server keep old answer behavior? What is the cost of sending a whole small corpus? Why should retrieved text remain untrusted?

Item 1 follow-up: small-library context can include passages that were not among dense candidates. The voice score display now ignores missing cosine values instead of attempting to compare `None` with a number. Compilation passed. This does not verify playback.

## Current request · item 2 minimal chat UI
Replaced the visible Documents, Conversation and Voice sections with one clean chat page and a custom bottom composer. The composer has add/manage files, a growing text box, Medium/High processing selection, dictation and voice controls, and send. Enter sends; Shift+Enter adds a line. The plus popover lists and removes indexed files, and upload adds files to the shared library and rebuilds the local index.

Chromium verified the current app at 390 px with no horizontal overflow, a growing borderless text box, Enter submission, answer rendering, collapsed source chips without percentages, the Medium/High selector, plus-list upload/remove, and the settings popover with Developer tools and Reader. The live resume answer remained correct after the UI change. Full suite: 56 passed. Code commit: `b7dba03`.

Learning questions: How should a custom component communicate events without exposing a key? Which Streamlit component message fields must be present for a ready event? How can fixed composer positioning preserve narrow-window usability?

## Current request · item 3 live dictation
Added a local WebSocket relay for `gemini-transcribe-live-1` and a faster-whisper fallback. The browser captures PCM, streams it to `127.0.0.1:8502`, and receives interim/final text without ever receiving `GEMINI_API_KEY`. The relay sends file names and ranked document key terms as custom vocabulary hints. The composer writes interim text into its growing box, supports editing and Enter submit, and shows short missing-key, denied-microphone, connection and rate-limit messages.

Official Google Live transcription docs were checked for model, PCM format, interim/final fields and custom vocabulary. A real configured Gemini key connected to the Live API and returned a cloud-ready event. The no-key relay returned the expected fallback message and local-ready event. Chromium verified denied-microphone messaging and synthetic local/cloud relay readiness; physical microphone and audible transcription remain Unverified. Full suite: 59 passed. Code commit: `7c5de8d`.

Learning questions: Why keep API keys in a local relay rather than the browser? Which transcript event should replace versus append text? What does synthetic media prove that a physical microphone does not?

## Current request · item 4 Gemini Live conversation
Added a full-screen voice view with animated orb, live captions and End. The voice button now asks for the one-time Google privacy consent, then starts automatic-turn microphone streaming through the local relay. The server uses `gemini-4-live` and falls back to `gemini-3.8-live`, with native audio, output transcription and interrupt handling. The Live session declares `search_documents`, which executes the existing shared-library retrieval and returns evidence-only passages.

Chromium verified consent, cloud-ready status, the full-screen view, End and transcript insertion into chat. The configured Gemini key connected to `gemini-4-live`; the server setup and tool grounding tests passed. Physical microphone capture, speakers and natural conversation remain Unverified, so this item is Partial rather than Working. Full suite: 62 passed. Code commit: `56a8473`.

Learning questions: Which Live event signals an interruption? How can tool results stay untrusted in a voice system prompt? Why must a voice transcript remain editable before it becomes chat history?

## Current request · item 5 privacy and failures
The browser never receives `GEMINI_API_KEY`; cloud dictation and voice use the local relay. Added `ALLOW_GEMINI_LIVE=false` and a shared authorization gate that requires both `ALLOW_EXTERNAL_INFERENCE` and `ALLOW_GEMINI_LIVE`. The server refuses cloud voice when disabled and falls back to local speech for dictation. The one-time voice consent explains Google audio/document transmission and free-tier product improvement.

Verified clear messages for missing key, denied microphone, rate-limit parsing, authorization-disabled fallback and lost-connection handling. Typed chat remains available because voice failures do not change the chat route. Physical microphone and real speakers remain Unverified. Full suite: 64 passed. Code commit: `2c0009a`.

Learning questions: Which authorization setting should gate a local relay? Why is a browser-side key check insufficient? How can typed chat remain available when a live connection fails?

## Launcher port-conflict follow-up
`run.py all --port 8501` failed when a prior RAG Bridge relay or app was already running. Updated the launcher to probe the existing relay and app, reuse healthy services, and only start missing services. An occupied relay port that is not a responding RAG Bridge relay now produces a clear error instead of a traceback.

Verified from clean ports: the command started the app and relay, both health checks passed, and a second `run.py all --port 8501` reused the running services. Full suite: 64 passed.

Learning questions: Which process owns an occupied local port? Why can a health probe distinguish reuse from a stale process? How does a relay readiness check avoid a race after subprocess launch?

## Current request · Step 1 real answers

Fixed `.env` loading when the process environment contains an empty provider-key
variable: the loader now fills only absent or empty values from `.env`, preserving
existing non-empty environment precedence.

Added Gemini generation routing behind `ALLOW_GEMINI` with the current free
Flash model `gemini-3.8-flash`. The existing `GEMINI_MODEL=gemini-2.5-flash`
setting is treated as deprecated and replaced by the current model. Groq remains
the first provider, Gemini is the second fallback, and OpenRouter remains the
third fallback. Provider readiness now recognizes Gemini in the UI.

Verified with the configured account:

- A synthetic Gemini request returned `gemini-3.8-flash`.
- The live resume profile question returned a short profile.
- The experience question listed only experience.
- An unsupported Bitcoin-price question returned the exact refusal.
- A follow-up question answered from the prior resume topic.
- A two-file synthetic question combined the project manager and budget.
- The running Chromium app did not show a missing-key banner.

The live browser used Groq because it was the first available provider; Gemini
was verified separately with Groq and OpenRouter disabled. Full suite: 68 tests.
The current app is still the existing Streamlit interface; chat UI work remains
for the next step.

Learning questions: Why must an empty environment variable be distinguished
from an explicitly configured non-empty value? What is the safe fallback when
an existing Gemini model string is deprecated? How can provider fallback retain
the same grounded evidence contract?

## V3 verification

The active React path gained server-owned temporary workspaces, staged per-document reindexing, traceable hybrid ranking, a labelled failure analyzer, synthetic evaluation and comparison labs, optional local streaming transcription and experimental bounded table/graph routes. See docs/architecture.md for entry points and DECISIONS.md for milestone questions. No first-party modules were removed.

78 Python tests passed. TypeScript checking and the Vite production build passed. Browser tests exercised real file-backed microphone recognition, shared chat, clickable citations, feedback diagnostics and the synthetic lab. Separate fixtures exercised playback submission, cancellation, restart cleanup and launcher reuse. Five current Chromium captures are under screenshots/v3.

The 32-question offline benchmark has 26 questions with positive retrieval labels. Hybrid recall@5 was 1.0 and reference-phrase correctness was 31/32. The missed answer required summing two depot counts supplied in prose. Reranking improved nDCG without fixing the aggregation. The CLI returned exit code 1 for a minimum correctness threshold of 1.0. Nine small synthetic hosted comparisons recorded Groq model identity and token usage. Two plain-LLM requests returned empty answer text. The remaining plain answer missed the reference. The full-context and retrieved-context answers matched it at all three placements.

All 12 Chromium event-contract checks in tests/voice_matrix.py subsequently passed. A recognition error arriving before the start callback exposed a stale “listening” update; the recognizer now checks whether capture is still active. Real local audio verification separately finalized “What does calibration require?” and returned “Calibration requires a quartz oscillator.” The final local-speech browser run measured 495.6 MiB backend peak RSS. Python's resource tracker emitted a semaphore-cleanup warning on local speech process exit; the workspace cleanup browser check passed separately.
