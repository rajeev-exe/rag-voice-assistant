# Free API configuration

Understand opt-in provider access, privacy and limits.

Create a Groq or OpenRouter account, confirm free-plan eligibility and create a key. Put it in the existing project-root `.env` without printing it. For hosted document answers, `ALLOW_EXTERNAL_INFERENCE=true` and either `ALLOW_GROQ=true` or `ALLOW_OPENROUTER=true` must be set. Groq audio additionally requires `ALLOW_GROQ_AUDIO=true` and an explicit Transcribe click. `doctor` reports configuration only, not account eligibility. OpenRouter's dynamic free router can return different models. Account limits and pricing change; verify the linked official docs before use and do not enable billing.

Read the existing detailed reference: [Free API configuration](../docs/API_SETUP.md). Relevant code: `axiom/config.py, axiom/routing.py`.

**Practical exercise:** Run test-providers with authorization disabled and verify no request is sent.

**Interview question:** Why does a key alone not authorize external data transfer?
