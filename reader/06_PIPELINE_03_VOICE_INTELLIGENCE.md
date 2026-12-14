# Pipeline 03: Voice Intelligence

Understand the recorded-audio path and its current limitations.

```mermaid
flowchart LR
 A[Explicit audio recording] --> B[Groq transcription] --> C[Editable transcript] --> D[Existing retrieval and answer] --> E[Browser speech controls]
```

Purpose: accept a spoken question and provide an accessible answer. Input: user-provided audio; output: editable transcript, evidence and optional browser speech. `transcribe_audio` sends the selected recording to Groq only after explicit action and `ALLOW_GROQ_AUDIO=true`. Browser `speech_controls` supplies play and stop. Microphone permissions, external service availability and browser voice support can fail. Verify by recording a public test phrase, comparing the transcript, submitting it, checking evidence and testing play/stop. A file-backed browser microphone verified partial and final text, waveform, transcript editing and submission. Physical capture returned NotSupportedError in headless Chromium. Playback requires a user action and a local voice. Question: what does a mocked transcription test not establish?

Read the existing detailed reference: [Pipeline 03: Voice Intelligence](../docs/HOW_RAG_BRIDGE_WORKS.md). Relevant code: `axiom/voice.py, app.py`.

**Practical exercise:** Review the transcript and playback checklist; use only authorized audio.

**Interview question:** Why is batch transcription not live streaming?

## Local live microphone check

Launch the app, open Voice Intelligence and enable **Use live local microphone**. The first run downloads the English tiny.en model. Select your microphone, click Start and grant localhost permission. Say “What is logical decomposition?” slowly. Check the waveform and grey partial words before you finish. Pause for two seconds, check the white final text, then click Stop and **Edit finished transcript**. Correct the question and click **Ask your knowledge**. Check the answer against the cited page before playback.

Repeat with background noise, fast speech, a long pause and a spoken ticket ID. Record the actual transcription and corrections. Try an ambiguous question, an unsupported question and a spoken request to ignore the evidence. Try two questions in succession, a long answer, stopping playback midway and disabling provider authorization. Record which steps failed. Physical microphone capture, intelligibility, latency and playback require review on your device.

| Stage and code | Example input → output | Failure and verification | Interview prompt |
|---|---|---|---|
| Capture, axiom/live_voice.py live_microphone | Microphone frames → loopback WebRTC receiver → mono 16 kHz samples. | Select a device and watch the waveform while speaking and pausing. | Why avoid an external relay? |
| Decode, axiom/live_voice.py speech_model and preview | Bounded audio window → tiny.en CPU int8 interim words. VAD filters speech. Silence or a full window finalizes text. | Say a technical acronym and compare interim and final spelling. | Why can the partial transcript change? |
| Edit and submit, app.py | Finished transcript → edited query → perform_query. | Correct a ticket ID, submit and inspect the displayed user message. | Why keep confirmation separate from recording? |
| Speak, axiom/voice.py speech_controls | Answer → sentences → local English synthesis voice. | Test stop and replay at two speeds. A browser without a local voice reports that limitation. | Why restrict the synthesis voice? |

## Automated listening cases

Local tiny.en decoded the public JFK sample with VAD. At 1.35× speed and with two seconds of silence inserted mid-sentence, it retained “ask not what your country can do for you.” Adding seeded white noise with RMS 0.035 changed “Americans” to “American.” These are observations for one recording.

Local eSpeak NG supplied public synthetic phrases to the decoder. It recognized the museum-ticket question and the spoken instruction about free rooms. It rendered “ticket T X nine zero seven” as “Dick at DXi in 0 7,” “What about the other one?” as “What's up out today on there? One.” and “verification” as “manifestation.” It recognized the separate validation question. These errors make transcript review particularly important for acronyms and ambiguous follow-ups. The separate browser test verified editing and submitting a transcript. Playing long answers, stopping audible speech and two rapid physical-microphone turns still require a device check.

A browser control test supplied a simulated local voice and exercised sentence advance, stop, replay and 1.5× speed. Audible output still requires checking an installed voice on your machine.

## React live speech walkthrough

In frontend/src/speech.ts, capture opens the relay, waits for provider setup and requests the microphone. The browser mixes one channel into a 16 kHz AudioContext. frontend/public/pcm.js collects 1,600 samples per frame and transfers the buffer off the audio thread. FastAPI receives binary frames while a second task reads provider events. axiom/platform_api.py cancels both tasks when either finishes.

An interim event replaces the visible hypothesis. A final event appends a committed segment in VERBATIM mode. In Voice Live, a pause after detected audio activity or Finish utterance ends capture. The committed text goes to the same chat endpoint as a typed question. Browser synthesis starts after the reply returns. Interrupt releases capture and cancels playback.

Device check: use harmless test documents, allow microphone access, and say “Explain the difference between verification and validation.” Watch for text before finishing the sentence. Compare the final wording with what you said. Review the source, listen for the complete reply, interrupt playback and check that the next question starts cleanly. Repeat with denied permission and a disconnected microphone.

1. Why must a revision replace the current hypothesis?
2. Why does capture wait for the provider's setup acknowledgement?
3. How does releasing microphone tracks before playback reduce feedback?
