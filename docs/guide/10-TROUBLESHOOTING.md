# Troubleshooting

Identity asks for upload: confirm the current production bundle; the old stage blocked all questions before upload. Text button does nothing: use Text mode, verify the composer receives focus, and check browser errors. A stale server may still be running older Python code; a deliberate backend restart clears session data.

Text extraction fails: use UTF-8 or UTF-16 with a byte-order mark. Binary/NUL text and unsupported legacy encodings are rejected. A scanned PDF needs the existing optional OCR tools; none are installed automatically.

Missing vectors: check Observatory and /api/diagnostics. Missing cached BGE weights produce lexical-only retrieval. Do not equate extracted chunks with embedded vectors. Missing synthesis: inspect fallback_code and failure_stage. Credentials missing, external inference disabled, generation disabled, rejected credentials, rate limit, network/model failures, support rejection and insufficient evidence are distinct.

Raw source fragments: inspect source page/section, navigation filtering, selected context and answer_kind. CSS is not a retrieval fix. A labelled fallback is expected when generation is disabled or rejected. Re-check the actual text when a support proxy rejects a paraphrase.

Mic failure: use text or the labelled recorded fallback. Recorded transcription can remain disabled even when browser recognition exists. Real English audio, echo and audible output require manual device testing.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
