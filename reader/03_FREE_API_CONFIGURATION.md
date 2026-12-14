# Free API configuration

Understand opt-in provider access, privacy and limits.

Create a Groq or OpenRouter account, confirm free-plan eligibility and create a key. Put it in the existing project-root `.env` without printing it. For hosted document answers, `ALLOW_EXTERNAL_INFERENCE=true` and either `ALLOW_GROQ=true` or `ALLOW_OPENROUTER=true` must be set. Groq audio additionally requires `ALLOW_GROQ_AUDIO=true` and an explicit Transcribe click. `doctor` reports configuration only, not account eligibility. OpenRouter's dynamic free router can return different models. Account limits and pricing change; verify the linked official docs before use and do not enable billing.

Read the existing detailed reference: [Free API configuration](../docs/API_SETUP.md). Relevant code: `axiom/config.py, axiom/routing.py`.

**Practical exercise:** Run test-providers with authorization disabled and verify no request is sent.

**Interview question:** Why does a key alone not authorize external data transfer?

1. Sign in and create a key in the intended account. Check its plan before using it. [Groq keys](https://console.groq.com/keys) and [OpenRouter keys](https://openrouter.ai/settings/keys).
2. Open the existing project-root `.env` in your editor. Set `GROQ_API_KEY` or `OPENROUTER_API_KEY` there. The allowed Groq generation model is `openai/gpt-oss-20b`. The default OpenRouter route is `openrouter/free`.
3. Set the authorization flags above only for the providers you want to receive questions and passages. Restart the launcher after editing the file. Run `.venv/bin/python run.py doctor` and then `.venv/bin/python run.py test-providers`. To exercise an already authorized OpenRouter without trying Groq first, run `ALLOW_GROQ=false .venv/bin/python run.py test-providers`.
4. Check request and token limits in your account. Groq applies organization-level limits and audio quotas. OpenRouter free routes can hit request caps even when the requested token price is zero. [Groq limits](https://console.groq.com/docs/rate-limits) and [OpenRouter limits](https://openrouter.ai/docs/api-reference/limits).

At verification, the published Groq table listed 30 requests/minute, 1,000 requests/day, 8,000 tokens/minute and 200,000 tokens/day for GPT-OSS 20B. Whisper large v3 turbo also had audio-duration quotas. Check the organization’s actual limits before a demo. [Groq model limits](https://console.groq.com/docs/rate-limits).
