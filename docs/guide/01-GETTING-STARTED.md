# Getting started

RAG Bridge is a local document intelligence and voice demonstration, by Rajeev Gandhi. It is an interview project and a basis for further engineering, not a production enterprise deployment.

Use the existing Python virtual environment and Node toolchain. On a fresh developer machine, review requirements.txt and the frontend package manifest before creating an environment and installing them. No OS packages, services or new dependencies were installed during V9. This workspace reused local Node packages; reproducible dependency locking remains a release task.

```sh
.venv/bin/python run.py all --port 8501
```

Open http://localhost:8501. Upload a document, click Text mode, type a question, and press Enter or Send. Shift+Enter creates a line. The same API handles voice. Set frontend/.env to VITE_API_MODE=live before building. An explicit mock configuration displays a simulation badge; an absent mode defaults to live.

Optional fresh setup commands, for the developer to run after reviewing dependencies:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dense.txt
cd frontend
npm install
npm run build
```

No API key is required for source excerpts. Hosted synthesis requires the existing authorization flags, free-generation confirmation and a provider key. Never paste keys into screenshots, commits or browser code. See [provider setup](../OLLAMA.md) for the optional local path.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
