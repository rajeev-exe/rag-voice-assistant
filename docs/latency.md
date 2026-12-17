# Measuring a voice turn

The browser estimates speech end from the last active PCM frame or a browser recognition speech-end event. The silence timer can add 1.8 seconds before it requests finalization. The HUD measures estimated speech end to committed transcript and to SpeechSynthesis onstart where the browser emits it. Playback start is a proxy for audible output. The app does not measure sound pressure at a physical speaker.

Server durations use a monotonic clock. The trace records rewriting, retrieval, available BM25/vector/fusion timings, reranking, context selection, provider generation and support checks. Streaming providers expose first content and first sentence times when those events arrive. Non-streaming responses lack these boundaries. Client and server clocks are never subtracted from each other.

Run the optional local file benchmark with cached tiny.en weights.

```sh
.venv/bin/python -m eval.voice_files tests/fixtures/calibration.wav --repeat 30
```

One warm CPU run over 30 repetitions of that single synthetic file measured STT median 324.5 ms and P95 378.1 ms. That measurement excludes microphone capture, silence detection, retrieval and playback. A Chromium fixture run with the local speech model and dense retrieval observed backend peak RSS of 500 MiB. Memory is process peak RSS; no laptop-wide memory guarantee follows from it.
