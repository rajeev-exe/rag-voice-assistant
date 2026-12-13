# Traceability

| Need | Requirement | Implementation | Evidence |
|---|---|---|---|
| Search documents locally | R1–R3 | core.py, store.py | test_core.py, test_store.py, seed evaluation |
| Search by meaning | R4 | Dense, Retriever | See HANDOFF.md |
| Grounded answers | R5 | generate.py | Mocked citation tests; entailment unmeasured |
| Voice access | R6 | app.py | External integration unverified |
| Safe product | R9 | Future work | No authorization or tenant tests exist |
| Document scope | R10 | Retriever.search, app.py | tests/test_regressions.py and Streamlit AppTest |
| Consistent corpus updates | R11 | Store._commit | simulated replacement-failure test |
| Voice playback | R12 | voice.speech_controls | escaping test only; browser playback unverified |
| Source-checked retrieval set | R13 | eval/nasa_reference.json, eval/compare.py | supporting quotes checked against extracted PDF text; no visual review |
| Three workspaces | R14 | app.py | Streamlit AppTest and HTTP health checks; browser visual review pending |
| Explicit provider authorization | R15 | routing.py, config.py | Mocked no-transmission and provider-routing tests |
| Observable indexing | R16 | core.ingest, Dense, Store | Isolated NASA run: page and embedding callbacks; no browser screenshots |
| Live voice and screenshots | R17–R18 | Not implemented / unavailable | No real browser or microphone testing |
