# Voice verification

| Test | Expected behaviour | Method and observed result | Status |
|---|---|---|---|
| V1 clear speech | Interim text appears, final question enters chat | Chrome file microphone with synthetic calibration speech and real local Whisper produced a revised transcript and a cited oscillator answer. One interim read “What does calibration rip?” | Passed for this fixture |
| V2 background noise | Avoid spurious submissions | Low-confidence browser event showed a repeat/edit prompt. No labelled noisy recording measured | Event passed; acoustic noise unverified |
| V3 playback interruption | Cancel speech and queued work | Chrome fixture with a synthetic SpeechSynthesis sink observed cancel | Passed for manual control |
| V4 long pause | Finalize once after inactivity | Tone-to-silence fixture exercised the silence timer. Pause inside a sentence needs testing | Partial |
| V5 out of scope | Refuse without invented evidence | Browser text and API voice regressions exercised shared refusal path | Passed at engine boundary |
| V6 ambiguous | Ask one clarification | Gold Q23 checks the shared engine | Passed at engine boundary |
| V7 numbers and IDs | Preserve recognized identifier and ground number | Mocked final recognition of SKU-88A produced a grounded answer and spelled read-back in the speech sink | Event passed; acoustic accuracy unverified |
| V8 accent and fast speech | Preserve intended question or request repetition | Rapid interim replacements preserved the latest result. No independently transcribed accent set | Event passed; accents unverified |
| V9 long answers | Speak a short summary | Five-paragraph source produced shorter speech with citation markers removed in the browser sink | Event passed |
| V10 prompt injection | Decline the instruction | Synthetic engine cases exercise direct and document-borne requests | Passed at engine boundary |
| V11 provider unavailable | Surface failure and preserve editable draft | Simulated browser recognition network error surfaced in the overlay and reconnect succeeded. Provider fallback has separate unit tests | Event passed |
| V12 consecutive questions | Resume capture in the same chat | Browser sink end event resumed capture and two consecutive submissions joined one chat. Real local STT separately returned a voice answer in an existing text chat | Event passed |

Run the twelve browser event checks with `.venv/bin/python tests/voice_matrix.py`. The recognition event and speech sink doubles have no acoustic latency.

Physical acceptance requires an operator at the laptop. Activate the microphone, ask about calibration, hear the answer, interrupt, ask a follow-up, mute and close the overlay. Record browser, devices, exact transcript and perceived playback separately. Automatic acoustic barge-in is unverified.
