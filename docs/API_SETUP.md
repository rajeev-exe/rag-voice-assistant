# External provider setup

RAG Bridge defaults to local evidence-only operation. External inference sends the question and selected passages to the chosen service. Never use confidential documents without appropriate authorization and review of each provider's data practices. A ChatGPT subscription is not a Groq or OpenRouter API key.

1. Register at [Groq](https://console.groq.com/keys) and/or [OpenRouter](https://openrouter.ai/keys). Confirm the actual account plan, limits and model costs before proceeding. Do not purchase credits or enable billing.
2. Open the local `.env` file. Add `GROQ_API_KEY` and/or `OPENROUTER_API_KEY` without sharing or committing their values. Environment variables override `.env` values.
3. To authorize document passages to be sent, set `ALLOW_EXTERNAL_INFERENCE=true` and independently set `ALLOW_GROQ=true` or `ALLOW_OPENROUTER=true`. Setting both authorizes fallback to both providers. Without these flags no generation request is sent.
4. Recorded voice requires the separate `ALLOW_GROQ_AUDIO=true` flag and an explicit Transcribe click. Audio is sent to Groq on that click. Do not enable it for sensitive recordings without approval.
5. Run `.venv/bin/python run.py doctor` for configuration status without revealing keys. Run `.venv/bin/python run.py test-providers` to exercise the configured route using a tiny public synthetic passage. It sends no request unless external inference and at least one provider are authorized. This tests the route until one provider succeeds, not each provider separately.
6. Groq uses `openai/gpt-oss-20b`; the application cannot guarantee your Groq account is free-tier. OpenRouter accepts only `openrouter/free` or model IDs ending in `:free` and requests a zero prompt/completion price ceiling. The dynamic `openrouter/free` route can return different models; the actual response model is displayed when provided. Pricing and availability may change: check [OpenRouter free models](https://openrouter.ai/collections/free-models/) and [Groq limits](https://console.groq.com/docs/rate-limits) before using them. Account-specific limits may differ.
7. Provider attempts are bounded to one request per authorized provider. Failure yields labelled evidence-only results. Authentication or quota failures are reported by category; secrets are not printed. Provider-model availability has not been live-tested here.
8. If a key is exposed, revoke it in the relevant provider console, create a replacement, update `.env`, and check Git history and logs. `.env` is ignored by Git, but that cannot remove a key already committed elsewhere.

Gemini is not integrated; its availability and terms must be reviewed before any implementation. Browser text-to-speech may use browser-supplied voices and its data handling depends on the browser and voice configuration.

Resume verification supersedes the historical readiness note above. Both authorized providers responded to synthetic generation probes. The current playback component restricts synthesis to a local English voice. The recorded Groq audio route has a separate authorization flag.

## React live transcription

Rotate previously shared credentials through the issuing provider. Keep replacements only in the server environment. The current loader uses the first definition of each key in the file and gives existing process variables precedence. Consolidate duplicate entries locally.

For Gemini, confirm the selected AI Studio project has billing disabled and access to the dedicated model. Then set ALLOW_EXTERNAL_INFERENCE, ALLOW_GEMINI, ALLOW_GEMINI_AUDIO and GEMINI_TRANSCRIBE_FREE_VERIFIED to true and configure GEMINI_API_KEY. Restart FastAPI. The relay requests gemini-transcribe-live-1 only. The free and paid tiers have different prices and data handling. Use nonconfidential speech on the free tier. [Model pricing](https://aistudio.google.com/docs/pricing#gemini-transcribe-live-1)

Without this configuration, React offers browser recognition when available and asks permission before starting it. Browser recognition may use the vendor's servers. [Browser speech recognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition)

GENERATION_FREE_VERIFIED enables the existing provider router for React. Set it only after checking zero-cost configuration, key rotation and authorization for every enabled generation provider and the documents transmitted. Otherwise React returns local evidence excerpts.
