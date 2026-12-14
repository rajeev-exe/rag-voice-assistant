# Installation and execution

Start the app and reproduce diagnostics safely.

Run from the project directory using the existing environment:

```sh
.venv/bin/python run.py all
.venv/bin/python run.py ingest
.venv/bin/python run.py query
.venv/bin/python run.py voice
.venv/bin/python run.py doctor
.venv/bin/python run.py test-providers
.venv/bin/python run.py evaluate
.venv/bin/python -m unittest discover -s tests -v
./start.sh
```

The local address is http://127.0.0.1:8501. `test-providers` sends a synthetic prompt only if external inference and a provider are authorized. The app displays errors in the UI; stdout/stderr appear in the terminal. No persistent application logging service is configured.

Read the existing detailed reference: [Installation and execution](../README.md). Relevant code: `run.py, start.sh`.

**Practical exercise:** Run doctor and the test suite.

**Interview question:** What does an HTTP health check verify?

For a read-only local demo run `RAG_BRIDGE_READ_ONLY=1 .venv/bin/python run.py all`. To capture terminal diagnostics run `.venv/bin/python run.py all > /tmp/rag-bridge.log 2>&1` and read them in another terminal with `tail -f /tmp/rag-bridge.log`. Each launcher starts a complete Streamlit process with a different initial workspace. Stop the previous launcher before reusing port 8501. For another instance use `.venv/bin/python run.py voice --port 8502`.

The isolated browser regression uses its own temporary knowledge store and disables external inference and recorded-audio transmission. Install browser-test dependencies in the existing environment with `.venv/bin/python -m pip install -r requirements-browser-test.txt`, download the test browser with `.venv/bin/playwright install chromium` and run `.venv/bin/python tests/browser_smoke.py`. It exercises real upload, indexing, two conflicting sources, export, typed voice submission and Reader navigation. The first embedding run can download the local model. Run it separately from other indexing jobs.
