# Verification and validation

Verification asks whether each implementation meets a specified requirement: run `.venv/bin/python -m unittest discover -s tests -v` and inspect HANDOFF.md for measured runs. Mocked provider tests do not verify a live provider.

Validation asks whether a real user can answer representative knowledge questions accurately and safely. This has not been completed. The four-question seed is too small, contains historical labels requiring review and must not be presented as an unbiased or production benchmark. Inspect passages and page labels, add unanswerable and held-out cases, then record retrieval and answer metrics separately.
