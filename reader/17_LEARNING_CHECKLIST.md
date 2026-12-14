# Learning checklist

Practice each pipeline and identify topics that need more work.

- [ ] Upload NASA or a small authorized document, observe extraction and chunk counts, and verify a physical page.
- [ ] Build embeddings, restart and confirm the index persists.
- [ ] Ask a NASA question, inspect citations, then try a follow-up and an unsupported question.
- [ ] Record an authorized phrase, transcribe, correct it, submit, and test play/stop in a supported browser.
- [ ] Manually test background noise, interruption, long pause, out-of-scope and ambiguous questions, spoken ticket IDs, fast speech, long answers, spoken injection, provider failure, and two rapid questions.
- [ ] Explain what remains unverified and why citation-ID validation is not entailment.

Live transcription and waveform rendering were verified with file-backed audio. Physical microphone quality and audible playback remain unverified. Automatic playback and continuous conversation are unavailable.

Read the existing detailed reference: [Learning checklist](../docs/LEARNING_VALIDATION.md). Relevant code: `tests/, docs/INTERVIEW_GUIDE.md`.

**Practical exercise:** Explain each function to an interviewer using one actual example.

**Interview question:** How do verification and validation differ?
