# RAG Bridge implementation report

## Status

This is an interview demonstration prototype, not a complete or production-ready enterprise product. Live hosted generation, live transcription and browser audio playback have not been verified. No Groq key is configured in the environment or local Streamlit secrets. Groq publicly documents the model IDs, but account-specific availability and free-plan eligibility are unverified. Do not enable billing.

## Architecture and models

PDF/TXT/Markdown → extraction → page-aware overlapping chunks → local atomic JSON corpus snapshot → BM25 and optional CPU FastEmbed exact cosine retrieval → reciprocal rank fusion → evidence selection → evidence-only or optional Groq generation with citation-ID validation. An explicit Groq transcription action feeds editable text into the same query path; browser speech synthesis offers play/stop if supported. The app uses a single Streamlit process. Category and document scopes filter rankings before top K; BM25 IDF is calculated across the entire corpus.

Configured embedding model: `BAAI/bge-small-en-v1.5`, 384 dimensions, batch size 8. Configured generator: `openai/gpt-oss-20b` on Groq (live call not tested). Configured speech-to-text: Groq `whisper-large-v3-turbo` (not live tested). Text-to-speech: browser `speechSynthesis` API (browser execution not tested). The generator is not trained by this project. Citation-ID checking does not establish factual support.

## Verified behavior

- Previous local build: 3 documents, 308 pages with extracted text, 921 chunks and 921 × 384 vectors. The prior embedding build took 104.2 s and peaked at 406.1 MiB process RSS, including model initialization/download. This is not total system memory.
- Current run: 25 unit tests passed, including simulated interrupted snapshot replacement, duplicate detection, document scope, vector invalidation, mocked HTTP failure and speech-control escaping. Mocked tests do not verify external services.
- All eleven Streamlit sections loaded with no AppTest exceptions; one NASA-scoped evidence-only query returned five evidence expanders. AppTest process peak RSS was 168.1 MiB for that test run; it did not load a dense model.
- `ingest`, `query`, `voice` and `all` each started one local server and returned HTTP 200 from its health endpoint. Servers were stopped. The `doctor`, `evaluate` and launcher-menu diagnostics paths ran. Browser screenshots and actual playback were unavailable.
- Existing baseline remains in `eval/session_results.json`. The separate current reference set has 20 answerable NASA questions and two refusal prompts. Short supporting excerpts were checked against extracted physical-page text, not visually reviewed or independently adjudicated. Refusal prompts were not evaluated.

## Exploratory retrieval results

For 20 answerable cases, each has one annotated relevant physical page. Page hit@K records whether that page appears in the first K results; other relevant pages may be missed by these incomplete labels. MRR is truncated at 5. Latencies exclude model initialization. Held-out data were authored in the same exercise and are not an independent benchmark.

| Mode | Page hit@1 | hit@3 | hit@5 | MRR@5 | Median retrieval |
|---|---:|---:|---:|---:|---:|
| BM25 | 0.400 | 0.750 | 0.750 | 0.567 | 6.30 ms |
| Dense | 0.400 | 0.450 | 0.550 | 0.439 | 12.29 ms |
| Hybrid | 0.500 | 0.700 | 0.800 | 0.595 | 12.77 ms |

`eval/latest_results.json` contains per-question ranks and timings; `eval/held_out_results.json` records the four answerable held-out cases. These results do not measure correctness, faithfulness, citation support or refusal. They are not directly comparable with the old four-question baseline as the question set differs. Hybrid ranking depends on candidate lists and is not guaranteed to outperform a component on another dataset.

## Remaining limitations

- No live provider tests or generation/voice latency measurements; browser playback and visual UI review are pending.
- The 22-case set lacks independent review, multi-passage ground truth, broad domains and a representative sample. Held-out sample size is four answerable cases; no p95 is claimed.
- The pipeline monitor shows session state, not complete live stage events. Detailed per-page and per-embedding progress, complete ranking traces, and the requested industrial visual polish remain incomplete.
- Snapshot replacement is tested for simulated interruption, not power failure or heavy concurrency; vector/model identity metadata and full concurrent reader coordination remain incomplete. A legacy corpus remains in its original files until the first managed update.
- No multi-user authentication, authorization, tenant isolation, enterprise audit logging, OCR, table interpretation, FastAPI, TTS streaming or commercial deployment verification. Browser voices may be local or remote depending on browser settings.

## Run and demonstrate

```sh
.venv/bin/python run.py all       # http://127.0.0.1:8501
.venv/bin/python run.py ingest
.venv/bin/python run.py query
.venv/bin/python run.py voice
.venv/bin/python run.py doctor
.venv/bin/python run.py evaluate
.venv/bin/python -m unittest discover -s tests -v
./start.sh
```

See `docs/PROJECT_DEMO_SCRIPT.md` for the two-minute explanation and three-minute demonstration, and `docs/INTERVIEW_GUIDE.md` for 100 project-specific questions and a 25-question priority set. Configure `GROQ_API_KEY` through the shell or Streamlit secrets as documented in README only after confirming your account plan; never commit it. Hosted calls transmit selected evidence or explicitly submitted audio. Do not publish private documents or a private index.

## Voice Assistant interface update

The new primary interface has Knowledge Studio, AI Assistant and Voice Intelligence; the former interface is retained as `legacy_app.py`. Added processing profiles, actual extraction/embedding callbacks, opt-in Groq/OpenRouter routing, local `.env` configuration, a recorded-audio workflow, and source cards. Browser play/stop code exists but has not been executed in a real browser. Live interim transcription, a real audio-reactive orb, streaming, complete agentic retrieval and provider integration remain unverified or unimplemented. UI styling and accessibility have not undergone visual review.

The isolated NASA ingestion and new exploratory retrieval measurements are recorded in HANDOFF.md and `eval/session_voice_ui_results.json`. No screenshots or recording were captured because no browser automation or browser executable was available. See `docs/API_SETUP.md` and `docs/HOW_RAG_BRIDGE_WORKS.md` for current configuration and code behavior. The `run.py test-providers` command uses synthetic evidence only after explicit authorization.

## Reading Studio verification update

The current corpus contains one NASA document, 734 chunks and a rebuilt 734 × 384 vector matrix. This rebuild took 99.3 seconds and peaked at 478.4 MiB process RSS; it is not a total-system memory measurement. The new exploratory 20-question evaluation is in `eval/session_current_nasa.json`. Thirty-eight unit tests passed; all workspace health endpoints returned HTTP 200. Reader navigation and an evidence-only query were checked through Streamlit AppTest.

The requested Lakeview resort source, restricted answer sheet and JSONL test set were not present; no resort or planted-instruction evaluation was performed. Real browser microphone, live provider generation, supported-answer quality and refusal remain unverified. Browser screenshots already present in the workspace predate this session and were not produced or verified by this work. Calibrated match scores, contradiction handling, live audio waveform and interim voice recognition remain missing.

### Feature status for the current session

| Feature | Status | Evidence or limitation |
|---|---|---|
| Local PDF/TXT/Markdown ingestion and page/chunk progress | Implemented | Unit tests and prior isolated NASA run; current 734-chunk corpus retained |
| Semantic and hybrid retrieval | Implemented | Rebuilt 734 × 384 vectors and ran exploratory retrieval evaluation |
| Reader and chunk inspector | Implemented | Allowlist, link checks, Streamlit AppTest and exact-boundary unit tests |
| Retrieval-mode comparison and source export | Implemented | UI code; AppTest verified the export control exists, not a browser download |
| Hosted generation and fallback | Partial | Mocked fallback passed; no configured credentials, no live request |
| Recorded voice and browser playback | Unverified | UI and adapters exist; no real microphone, transcription or playback test |
| Evidence sufficiency and contradiction handling | Missing | Raw rankings and citations cannot establish factual support; conflicting passages can both be retrieved |
| Calibrated match percentage, reranker and embedding map | Missing | No calibrated labels or evidence to justify thresholds or improvements |
| Live interim transcription, reactive waveform, voice interruption | Missing | No verified implementation |
| Lakeview 38-question and planted-instruction evaluation | Missing | Required files were absent; no resort tests were performed |
| Enterprise authentication and tenant isolation | Missing | Not implemented |

The current session's tests pass: 38 unit tests, four launcher HTTP health checks, allowlisted Reader links and AppTest navigation. Real browser/microphone and generation tests remain outstanding.

## Resumed implementation and browser verification

The earlier status tables above describe their respective checkpoints. The current [Reader status](../reader/14_CURRENT_STATUS_AND_LIMITATIONS.md), [retrieval failure analysis](../reader/11_AI_EVALUATION_AND_TESTING.md) and [resume ledger](../PROGRESS.md) record the latest work. All three workspaces ran in Chromium. Local evidence-only and hosted answers, numeric source disagreements, downloads and Reader navigation were exercised. Local file-backed microphone streaming reached an edited transcript and cited answer. Device-level microphone and audible playback remain unverified. The current NASA results measure page retrieval only.
