# Traceability

| Need | Requirement | Implementation | Evidence |
|---|---|---|---|
| Search documents locally | R1–R3 | core.py, store.py | test_core.py, test_store.py, seed evaluation |
| Search by meaning | R4 | Dense, Retriever | See HANDOFF.md |
| Grounded answers | R5 | generate.py | Mocked citation tests; entailment unmeasured |
| Voice access | R6 | app.py | External integration unverified |
| Safe product | R9 | Future work | No authorization or tenant tests exist |
