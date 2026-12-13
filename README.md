# RAG Bridge — Enterprise Knowledge Intelligence Platform

Bridging Enterprise Knowledge and Artificial Intelligence. Developed with Rajeev Gandhi as a CPU-first, local single-user prototype. NASA is a demonstration corpus; the same ingestion code accepts other PDF, TXT and Markdown documents. This is not a production SaaS system.

## Start locally

```sh
cd ~/Documents/'Project current'/'RAG Model'
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python run.py doctor
python run.py all
```

Open http://127.0.0.1:8501. Use `python run.py ingest`, `python run.py query`, or `python run.py voice` to open a focused workspace. `./start.sh` provides a menu. `--port 8502` changes the port. Only one process is needed for the full dashboard. `python run.py evaluate` compares retrieval modes on the local managed index using the exploratory NASA reference set; it does not evaluate generated answers. The original four-question baseline remains in `eval/session_results.json`.

Knowledge Studio accepts multiple PDF/TXT/Markdown files or pasted text, creates a local `data/knowledge` index and provides a chunk explorer. Document removal changes the searchable index; it does not delete the original file. Files are held in memory during ingestion. Use category and document selectors to restrict search. BM25 document statistics are still computed across the full corpus. Extraction can omit or scramble tables, diagrams and scanned text. Page numbers refer to physical PDF pages. Editing the corpus invalidates vectors.

BM25 and evidence-only mode require no model or key. For semantic/hybrid retrieval, install `python -m pip install -r requirements-dense.txt`, then select **Build semantic vectors** in Knowledge Studio. This downloads BAAI/bge-small-en-v1.5 and may take time and memory. Do not run parallel embedding jobs on limited RAM.

## Hosted generation and voice

Configure a Groq API key in the environment without placing it in history:

```sh
read -rsp 'Groq key: ' GROQ_API_KEY; echo
export GROQ_API_KEY
export GROQ_MODEL=openai/gpt-oss-20b
python run.py all
```

The `read -s` example requires Bash. A ChatGPT subscription is not a Groq API key. Confirm your Groq account is on an appropriate free plan and that the model is available; do not enable billing. In the UI, choose Groq explicitly to send the question and selected passages to Groq. Without a key or after a request failure, use evidence-only mode. Citation-ID validation does not verify factual support.

The voice workspace offers recording or upload and an explicit **Transcribe with Groq** button. Audio is sent to Groq only when clicked; review the provider's data practices before using sensitive recordings. Transcription requires a key. Browser speech synthesis offers play/stop when supported, but browser playback has not been verified here; streaming and continuous conversation are not implemented. A text question can be entered directly.

## Verify

```sh
python -m unittest discover -s tests -v
python run.py evaluate
```

See [requirements](docs/REQUIREMENTS.md), [architecture](docs/ARCHITECTURE.md), [risk register](docs/RISK_REGISTER.md), [verification](docs/VERIFICATION_VALIDATION.md), [interview guide](docs/INTERVIEW_GUIDE.md), and [handoff](HANDOFF.md). Both the four-question baseline and current retrieval measurements are exploratory, not proof of answer quality or generalization.

## Deployment and security

For an authorized public demonstration set `RAG_BRIDGE_READ_ONLY=1`, deploy only a synthetic or explicitly authorized index, and keep API keys in server-side Streamlit secrets. The demo has no authentication or tenant isolation; read-only mode does not make data private. Never publish confidential documents, private indexes or unrestricted credentials. The local PDFs, generated indexes, recordings, `.env` and virtual environment are ignored by Git. Check source and model licenses before redistribution or commercial reuse. Free hosting availability, limits, and deployment have not been verified.

The local store uses a single-writer lock and a single atomically replaced corpus snapshot. Legacy files are read until the first update; vector data is invalidated before changes. Power-loss durability, vector model metadata and multi-user behavior need further work. Back up important data; this is not an audit-grade store.
