# RAG Bridge — Enterprise Knowledge Intelligence Platform

Your Knowledge. Connected. Conversational. Developed with Rajeev Gandhi as a CPU-first, local single-user prototype. NASA is a demonstration corpus; the same ingestion code accepts other PDF, TXT and Markdown documents. This is not a production SaaS system.

## React conversation workspace

Build once with Node 22.12+ and start FastAPI from the repository root.

```sh
.venv/bin/python -m pip install -r requirements.txt
(cd frontend && npm ci && npm run build)
.venv/bin/python run.py all --port 8501
```

Open http://127.0.0.1:8501. Documents and conversations live in a private temporary backend runtime. Refresh preserves them. A backend restart opens an empty workspace. Local cleanup does not change external provider retention.

## Getting started and learning

Start with [the guided Reading Studio](reader/00_START_HERE.md). The Developer Observatory also provides an allowlisted in-app Reader; the files are documentation and are never automatically ingested into the knowledge base.

## Legacy development interface

For the earlier persistent Streamlit workflow, run `.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503`. The sections below describe the legacy workflow.

Knowledge Studio accepts multiple PDF/TXT/Markdown files, creates a local `data/knowledge` index and provides a chunk explorer. Document removal changes the searchable index; it does not delete the original file. Files are held in memory during ingestion. Use the document selector to restrict search. BM25 document statistics are still computed across the full corpus. Extraction can omit or scramble tables, diagrams and scanned text. Page numbers refer to physical PDF pages. Editing the corpus invalidates vectors.

BM25 and evidence-only mode require no model or key. For semantic/hybrid retrieval, install `python -m pip install -r requirements-dense.txt`. New ingestion builds semantic vectors; an existing index can be rebuilt from Developer Observatory. This downloads BAAI/bge-small-en-v1.5 and may take time and memory. Do not run parallel embedding jobs on limited RAM.

## Hosted generation and voice

The optional local `.env` template defaults to evidence-only. See [API setup](docs/API_SETUP.md) for provider-specific authorization, privacy and free-plan checks. A provider key alone does not authorize transmission. Run `python run.py test-providers` to test an explicitly authorized route with a small synthetic passage. Both authorized routes completed synthetic generation probes. Current results are in [the resume ledger](PROGRESS.md).

Voice Intelligence supports a local streaming microphone with faster-whisper and an editable transcript. Chromium verified speech, waveform, edit and submission using a file-backed microphone. Physical microphone and audible playback still need device verification. A separate authorized option transcribes a finished recording through Groq. See the [voice walkthrough and device checklist](reader/06_PIPELINE_03_VOICE_INTELLIGENCE.md).

## Verify

```sh
python -m unittest discover -s tests -v
python run.py evaluate
```

See [requirements](docs/REQUIREMENTS.md), [architecture](docs/ARCHITECTURE.md), [risk register](docs/RISK_REGISTER.md), [verification](docs/VERIFICATION_VALIDATION.md), [interview guide](docs/INTERVIEW_GUIDE.md), and [handoff](HANDOFF.md). Both the four-question baseline and current retrieval measurements are exploratory, not proof of answer quality or generalization.

## Deployment and security

For an authorized public demonstration set `RAG_BRIDGE_READ_ONLY=1`, deploy only a synthetic or explicitly authorized index, and keep API keys in server-side Streamlit secrets. The demo has no authentication or tenant isolation; read-only mode does not make data private. Never publish confidential documents, private indexes or unrestricted credentials. The local PDFs, generated indexes, recordings, `.env` and virtual environment are ignored by Git. Check source and model licenses before redistribution or commercial reuse. Free hosting availability, limits, and deployment have not been verified.

The local store uses a single-writer lock and a single atomically replaced corpus snapshot. Legacy files are read until the first update; vector data is invalidated before changes. Power-loss durability, vector model metadata and multi-user behavior need further work. Back up important data; this is not an audit-grade store.

## V3 voice workspace and engineering labs

Use the React startup command above. For verified offline rolling transcription, launch a fresh runtime with `RAG_LOCAL_SPEECH=true .venv/bin/python run.py all --port 8501` with cached faster-whisper tiny.en weights. Hosted audio and generation use their existing authorization flags. The local recognizer is opt-in. The read-only React demo seeds one synthetic maintenance document per browser workspace.

Open **Evaluation Lab** for the offline benchmark, **Comparison Lab** for an explicitly started synthetic hosted experiment, or **Diagnose** underneath an answer. Advanced retrieval, parent context and experimental SQL/graph routes are available in Settings. Try “sum crates by depot” on a CSV with numeric `crates` and `depot` columns. A relationship example is “Who owns the company that supplies probes?” with separate source statements “Mira owns Atlas.” and “Atlas supplies probes.”

```sh
.venv/bin/python -m eval.lab --min-recall 0.9 --min-correctness 0.85
.venv/bin/python -m unittest discover -s tests
.venv/bin/python tests/v3_browser.py
```

See the [active architecture](docs/architecture.md), [ten-question interview map](docs/interview-map.md), [measured synthetic results](eval/synthetic/results.json) and [voice verification matrix](docs/voice-tests.md). Historical Streamlit reports describe separate entry points.
