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
