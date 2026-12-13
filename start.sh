#!/bin/sh
set -eu
cd "$(dirname "$0")"
PYTHON=.venv/bin/python
[ -x "$PYTHON" ] || PYTHON=python3
printf 'RAG Bridge\n1) Knowledge ingestion\n2) AI intelligence\n3) Voice intelligence\n4) Complete dashboard\n5) Evaluation\n6) Diagnostics\n7) Test authorized providers\n8) Exit\n'
printf 'Select: '
read -r choice
case "$choice" in
1) exec "$PYTHON" run.py ingest;; 2) exec "$PYTHON" run.py query;; 3) exec "$PYTHON" run.py voice;; 4) exec "$PYTHON" run.py all;; 5) exec "$PYTHON" run.py evaluate;; 6) exec "$PYTHON" run.py doctor;; 7) exec "$PYTHON" run.py test-providers;; 8) exit 0;; *) echo 'Invalid choice'; exit 1;;
esac
