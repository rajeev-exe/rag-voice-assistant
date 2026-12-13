# Decisions

- Preserve the existing `axiom` package and 180/35 word window baseline to avoid needless migration and allow comparison.
- Use JSON and NumPy as a small local baseline, not as a production multi-user database.
- Keep generation optional, default to evidence-only and never silently switch to another provider.
- Use single-process Streamlit modes instead of several servers or a heavyweight frontend.
- Defer FastAPI, auth, tenants, vector databases and agent orchestration until the baseline is evaluated.
- Model names are configuration or planned defaults, not proof of service availability.

- Replace the two-file mutable corpus with a single atomic JSON snapshot. Legacy files remain a read-only fallback for an existing corpus. Vectors are invalidated before corpus commits; durable model identity metadata remains outstanding.
- Restrict result rankings by selected document ID before taking top K. BM25 statistics remain corpus-wide, so scoped ranking is not equivalent to recomputing BM25 over only the chosen scope.
- Use optional browser speech synthesis to avoid local model installation. Browser execution remains unverified in the development environment.
