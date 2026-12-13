# Decisions

- Preserve the existing `axiom` package and 180/35 word window baseline to avoid needless migration and allow comparison.
- Use JSON and NumPy as a small local baseline, not as a production multi-user database.
- Keep generation optional, default to evidence-only and never silently switch to another provider.
- Use single-process Streamlit modes instead of several servers or a heavyweight frontend.
- Defer FastAPI, auth, tenants, vector databases and agent orchestration until the baseline is evaluated.
- Model names are configuration or planned defaults, not proof of service availability.
