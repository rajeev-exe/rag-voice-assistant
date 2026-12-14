# AI evaluation and testing

Read retrieval metrics and their limitations.

`eval/compare.py` reports labelled physical-page hit@1/3/5, MRR@5 and median warmed retrieval time. Labels are incomplete and do not prove answer correctness, citation support or refusal. The historical four-question baseline is preserved in `eval/session_results.json`; a larger exploratory set is in `eval/nasa_reference.json`. The Lakeview files were absent during this work, so its 38-question test and planted instruction were not run. A held-out split authored in the same exercise is not independent external validation.

Read the existing detailed reference: [AI evaluation and testing](../docs/VERIFICATION_VALIDATION.md). Relevant code: `eval/compare.py, tests/`.

**Practical exercise:** Run the evaluation and inspect the per-question output.

**Interview question:** How does page hit differ from answer faithfulness?
