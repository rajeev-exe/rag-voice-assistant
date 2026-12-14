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
