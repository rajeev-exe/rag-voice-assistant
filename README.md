# RAG Bridge

**Document intelligence through text and English voice — by Rajeev Gandhi.**

RAG Bridge is a local learning and interview project for exploring uploaded documents with traceable evidence. It extracts page-aware sections, searches lexical and optional semantic indexes, builds bounded context, and returns cited answers, explicit source excerpts, clarification or refusal. It is **not production-ready**.

![NASA answer in the production application](screenshots/v9/nasa-answer.png)
![Actual query trace in Developer Observatory](screenshots/v9/observatory.png)

These screenshots come from genuine production application runs using a public NASA phase excerpt. The full 297-page run is recorded separately in the evaluation results. Private resume screenshots are excluded.

```mermaid
flowchart LR
 UI[React stage / text / voice] --> API[FastAPI session workspace]
 API --> Router[Intent + conversation operations]
 Router --> Retrieval[BM25 + cached CPU BGE + RRF]
 Retrieval --> Context[Sections / balanced subjects / bounded parents]
 Context --> LLM[Authorized provider or source fallback]
 LLM --> Check[Citation + support checks]
 Check --> UI
```

## Implemented

- PDF, text, Markdown and supported Office extraction; UTF-8 and BOM-marked UTF-16 text.
- Sentence/section chunks with physical pages, parents, source-derived entity metadata and real ingestion events.
- BM25; cached CPU BGE semantic retrieval and RRF when available. Missing embeddings are reported, never invented.
- Small-profile context, concept expansion, conservative name confirmation, bounded correction and comparison searches for both subjects.
- Local persona responses, explicitly enabled General AI, server-history summaries, prior-answer simplification/expansion and actual-source follow-ups.
- Groq, Gemini and OpenRouter authorization settings; optional gated existing Ollama adapter. No model/service is downloaded or started automatically.
- Visible multiline text composer, scrollable left-aligned answer panel, safe Markdown subset and source citation expansion.
- Compact Observatory, source/chunk inspector, conversation history, Reader and stored Evaluation overlays.
- English browser recognition, measured microphone RMS orb response, pause submission, speech output and interruption; labelled recorded-audio fallback.
- Temporary cookie workspaces and conversation history. Backend restart clears runtime data.

The SSE adapter sends **validated final answer events**, not simulated typing or incremental accepted tokens. An extractive fallback explains whether generation is disabled, unavailable or rejected. Passing a support proxy is not proof of factual correctness.

## Run

Use the existing virtual environment and Node toolchain:

```sh
.venv/bin/python run.py all --port 8501
```

Open http://localhost:8501. The launcher preserves its duplicate-launch and occupied-port checks and serves frontend/dist. Build the production frontend with:

```sh
cd frontend
npm run build
```

Set `VITE_API_MODE=live` in frontend/.env before building. Missing mode defaults to live; mock mode requires an explicit value and displays a simulation badge. Fresh installation instructions are in [Getting started](docs/guide/01-GETTING-STARTED.md). V9 reused existing local Node packages; no dependency reinstallation was performed. Reproducible version locking remains a release limitation.

## Configuration

Keep real keys only in the ignored private .env. Examples below are placeholders, not credentials:

```dotenv
ALLOW_EXTERNAL_INFERENCE=false
GENERATION_FREE_VERIFIED=false
ALLOW_GROQ=false
GROQ_API_KEY=<your-key>
ALLOW_GEMINI=false
GEMINI_API_KEY=<your-key>
ALLOW_OPENROUTER=false
OPENROUTER_API_KEY=<your-key>
OPENROUTER_MODEL=openrouter/free
OLLAMA_ENABLED=false
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=<already-installed-model>
RAG_CONTEXT_CHARS=12000
```

Enable only explicitly authorized providers after reviewing account access and pricing. Browser speech recognition has its own vendor privacy behavior; backend inference flags do not make it offline. Recorded audio uses separate existing authorization flags. [Ollama setup and measured RAM limits](docs/OLLAMA.md) are documented; no Ollama installation/model was found or exercised.

## Use

Upload a document, click **Text mode**, and type. Enter sends; Shift+Enter inserts a line. Examples: “Compare Phase C and Phase D”, “Who is this document about?”, then “What is his profession?” for a person profile. “Where did you find that information?” returns actual prior sources; “Summarize everything we discussed” uses this conversation's history.

Click the mic for English recognition and pause to submit. Interim/final transcripts remain visible. Speech output stops capture first; Stop interrupts playback and the client request. Read aloud replays the last answer. If recognition fails, use text or the labelled recorded fallback, review its transcript, then Send. The same server conversation and RAG service handle both input modes.

Engineering tools opens the compact overlays. Enable General AI in Settings for outside-document questions. General answers have an explicit disclaimer and no document citations. Unsupported document questions retain grounding.

## Verification

The final recorded Python suite passed **95 tests**; the TypeScript/Vite production build and Chromium checks passed. Physical audio and independent answer grading remain unverified. See [V9 results](docs/V9_RESULTS.md), [diagnosis](docs/DIAG_V9.md) and [feature status](docs/FEATURES.md) for measured outcomes and limits. Run:

```sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m eval.v9_release
cd frontend
npm run build
```

Matched before/after retrieval measurements use isolated real-PDF API sessions and explicitly lexical retrieval. NASA phase-purpose labels were checked at physical pages 38/40 (printed 28/30); other printed labels need review before interpreting aggregate recall. Response status, citation-ID validity and the support proxy do not establish independently assessed answer correctness. Browser tests, mocked speech callbacks, file-backed audio and physical devices are reported separately.

## Limits and commercial development

Heuristic intent, comparison parsing, name recognition and support validation can fail. Valid generated prose may fall back to source excerpts. Markdown is a limited safe subset. The imperative stage retains an inherited ts-nocheck. General live data is unavailable. Physical microphone/speaker acceptance, acoustic echo handling and combined Whisper+BGE+LLM peak RAM remain unverified. There is no production authentication, deployment security certification or tenant-isolation claim.

Commercial potential includes source-grounded internal knowledge exploration and document review, after independent grading, authenticated authorization, retention controls, deployment hardening and license review. Free-tier hosted APIs do **not** guarantee unlimited free commercial operation. Review the exact dependency/model/data licenses and provider terms; uploaded private documents are not a redistributable dataset. See the [commercial roadmap and checked primary license sources](docs/guide/12-COMMERCIAL-ROADMAP.md).

The [12-part guide](docs/guide/01-GETTING-STARTED.md) includes architecture, RAG, voice, API, evaluation, security, troubleshooting and [40 project-specific interview questions](docs/guide/11-INTERVIEW-GUIDE.md). [HANDOFF.md](HANDOFF.md) records the current checkpoint and historical measurements.
