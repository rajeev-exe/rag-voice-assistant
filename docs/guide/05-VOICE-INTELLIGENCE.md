# Voice intelligence

The primary mic control uses English browser SpeechRecognition, collecting interim and final results. The transcript remains visible and editable. The silence timer can submit a question through the same RagApi.ask path used by text. Browser recognition availability, privacy and network behavior depend on the browser's speech service.

The orb's microphone deformation is driven by measured RMS amplitude from an AudioContext analyser. Rotation is decorative. Speaking state is not represented as measured output amplitude. Reduced-motion mode suppresses decorative motion. Tracks and recognition are stopped before speech synthesis, reducing self-capture; real acoustic echo behavior remains unverified.

Read aloud, mute and Stop controls use browser speech synthesis. Stop invalidates old callbacks and aborts the client request; it cannot guarantee that an already dispatched provider request is cancelled. Starting a new mic turn interrupts playback. Context remains in the same server conversation.

When live recognition fails, the labelled Record audio fallback uses MediaRecorder and `/api/voice/recording`. This is batch transcription, with a review-before-send composer. The backend still requires recorded-audio authorization. Existing local Whisper and Gemini WebSocket routes remain available but are not the default new-stage transport.

Manual device acceptance: grant a physical microphone; speak two English questions with a pause; check interim/final transcript; verify one turn per utterance; listen to the spoken answer; interrupt it; confirm its speech is not re-submitted; deny permission and try recorded fallback; test noisy and quiet rooms. Automated callbacks and fake devices do not establish any of these acoustic results.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
