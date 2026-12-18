# Evaluation

See [V9_RESULTS.md](../V9_RESULTS.md) and machine-readable eval/v9_release_api.json. Matched baseline/current measurements used actual NASA and resume PDFs through consecutive FastAPI requests, CPU lexical retrieval, isolated temporary workspaces and external inference disabled. This controls provider variation, but does not benchmark dense or hybrid quality.

For labelled evidence, Hit Rate@K asks whether any relevant source appears, Recall@K measures the fraction of relevant sources returned, and MRR uses the reciprocal rank of the first relevant result. The checked NASA phase-purpose sources are physical pages 38 and 40, printed 28 and 30. Do not reuse old physical/printed page labels without checking them.

False refusal rates require supported-question labels; correct refusal rates require unsupported labels. An answered status is not independently graded correctness. Citation-ID validity and the support proxy are not entailment or a faithfulness score. Report sample size, scope and single-run latency; do not invent percentiles.

Run `.venv/bin/python -m eval.v9_release` for local API replay. Run `.venv/bin/python -m unittest discover -s tests` and, from frontend, `npm run build`. Browser verification is separate from Python tests. No frontend unit-test framework was added. Physical microphone/speaker checks remain separate from mocked browser callbacks and file-backed audio tests.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?

Final recorded verification: 95 Python tests passed; TypeScript/Vite production build passed. Actual browser scripts are tests/v9_browser.py (real full PDFs), tests/v9_stage_browser.py (production UI plus mocked speech callbacks) and tests/v9_recorded_browser.py (explicitly mocked batch-STT response). Do not merge their evidence categories.
