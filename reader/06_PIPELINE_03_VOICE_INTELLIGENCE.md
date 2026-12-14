# Pipeline 03: Voice Intelligence

Understand the recorded-audio path and its current limitations.

```mermaid
flowchart LR
 A[Explicit audio recording] --> B[Groq transcription] --> C[Editable transcript] --> D[Existing retrieval and answer] --> E[Browser speech controls]
```

Purpose: accept a spoken question and provide an accessible answer. Input: user-provided audio; output: editable transcript, evidence and optional browser speech. `transcribe_audio` sends the selected recording to Groq only after explicit action and `ALLOW_GROQ_AUDIO=true`. Browser `speech_controls` supplies play and stop. Microphone permissions, external service availability and browser voice support can fail. Verify by recording a public test phrase, comparing the transcript, submitting it, checking evidence and testing play/stop. Live interim transcription, reactive visualization, automatic playback and continuous conversation are unavailable or unverified. Question: what does a mocked transcription test not establish?

Read the existing detailed reference: [Pipeline 03: Voice Intelligence](../docs/HOW_RAG_BRIDGE_WORKS.md). Relevant code: `axiom/voice.py, app.py`.

**Practical exercise:** Review the transcript and playback checklist; use only authorized audio.

**Interview question:** Why is batch transcription not live streaming?
