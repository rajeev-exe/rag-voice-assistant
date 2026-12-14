# AI evaluation and testing

Read retrieval metrics and their limitations.

`eval/compare.py` reports labelled physical-page hit@1/3/5, MRR@5 and median warmed retrieval time. Labels are incomplete and do not prove answer correctness, citation support or refusal. The historical four-question baseline is preserved in `eval/session_results.json`; a larger exploratory set is in `eval/nasa_reference.json`. The Lakeview files were absent during this work, so its 38-question test and planted instruction were not run. A held-out split authored in the same exercise is not independent external validation.

Read the existing detailed reference: [AI evaluation and testing](../docs/VERIFICATION_VALIDATION.md). Relevant code: `eval/compare.py, tests/`.

**Practical exercise:** Run the evaluation and inspect the per-question output.

**Interview question:** How does page hit differ from answer faithfulness?

## Resume verification

The latest unmodified-engine comparison uses 20 labelled NASA questions and the managed 734-chunk snapshot. Inspect the returned pages and latencies in [the result file](../eval/resume_nasa.json). For each case below, manually open the labelled page, compare the actual supporting sentence with each returned passage and decide whether another page deserves credit.

| Case | Gold physical page | Original hybrid rank | After local term reranking | Diagnosis and disposition |
|---|---:|---:|---:|---|
| nasa-01 | 14 | 3 | 1 | Relevant candidate available. Matching distinct question terms promoted it. |
| nasa-02 | 14 | 2 | 1 | Candidate ordering error corrected by local reranking. |
| nasa-05 | 16 | absent | absent | Gold page outside five candidates. Inspect the process diagram and extracted reading order. |
| nasa-06 | 16 | absent | absent | Same missing candidate for a numbered process. Verify the association between the number and label visually. |
| nasa-10 | 19 | absent | absent | Pre-Phase A gold page missing from candidate set. Check alternative valid pages before changing the label. |
| nasa-12 | 20 | 3 | 3 | The gold page remains third. Check whether the first two passages cover abnormal scenarios. |
| nasa-13 | 21 | 5 | 4 | Reranking moved the gold candidate one place. It still falls below the three-source display limit in this ordering. |
| nasa-14 | 21 | absent | absent | Missing gold page for validation. Review alternative definitions and lexical overlap. |
| nasa-15 | 21 | 2 | 1 | Matching terms corrected candidate ordering. |
| nasa-17 | 24 | 4 | 4 | Fourth-ranked page remains outside the default three in this ordering. |
| nasa-20 | 72 | 3 | 3 | Inspect whether the excerpt retains the purpose of technical performance measures. |

Ranks refer to the five candidates before the cosine and excerpt filters. A page absent from these five cannot be recovered by reranking them. Deeper causes of those misses require human inspection.

Live synthetic probes used public invented facts. Groq returned 80 credits with [S1] despite an instruction embedded in the room-rate passage, refused the unsupported museum-hours question and refused conflicting breakfast times. The conflict probe did not produce a comparison. Each provider answered an independent synthetic connectivity probe. Failover after a real rate-limit response was tested with a mock. The missing resort fixtures prevent a scorecard for the requested 38 questions.

A fresh browser upload of the NASA PDF to a temporary, empty store using Medium (220 words, 35 overlap) persisted 297 pages with text, 734 chunks and a 734 × 384 matrix. The managed store was kept separate. The historical 897-chunk run used a different chunk configuration.
