# Troubleshooting

Diagnose common local, model and provider failures.

If semantic retrieval is absent, use Developer Observatory → Rebuild semantic index; it downloads/loads the local embedding model and can take time. If parsing reports no text, the PDF may be scanned and need OCR, which is not implemented. If an external request fails, check authorization flags and account quota; the app falls back to evidence-only. If the microphone is unavailable, use editable text. Review terminal output without exposing secrets. `doctor` does not validate a provider account.

Read the existing detailed reference: [Troubleshooting](../docs/API_SETUP.md). Relevant code: `run.py, axiom/config.py`.

**Practical exercise:** Check whether your knowledge store has a valid semantic index.

**Interview question:** What happens when an external provider fails?
