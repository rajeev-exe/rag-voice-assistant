# Project demonstration script

Tell a truthful two-minute story and run the three-minute demo.



Read the existing detailed reference: [Project demonstration script](../docs/PROJECT_DEMO_SCRIPT.md). Relevant code: `app.py`.

**Practical exercise:** Rehearse a demo without an external key.

**Interview question:** How do you prove the displayed citation is useful?

1. Open Knowledge Studio. Show the indexed NASA file. Explain how physical page IDs and overlapping word windows let a reviewer trace a passage.
2. Ask “What is logical decomposition?” in AI Assistant. Open the first full chunk and locate the cited sentence. Show the match score and explain how it differs from the fusion score.
3. Ask “What does the handbook say about my resort reservation?” Check whether the system refuses. If it returns weak evidence, show the failure and record the passage for review.
4. Open the retrieval journey and use its Observatory button. Compare lexical, dense and hybrid results for the first question. Project the current vectors and identify the selected chunks.
5. In Voice Intelligence, select the local microphone and record a public question. Show interim text before stopping. Correct the transcript and submit. Use the file-backed verification results if a physical device is unavailable during the interview.
6. Close with the 20-question retrieval measurement, the difference between the two NASA chunk counts and one concrete failure from the evaluation chapter.

## Two-minute V3 demonstration

1. In the React workspace upload a synthetic TXT containing “Calibration requires a quartz oscillator.” Expand document processing.
2. Open the circular voice control in the composer. Start the conversation and ask “What does calibration require?” Watch the transcript revise, then inspect the answer and citation. Use Interrupt to take another turn.
3. Open the citation to see the exact passage, version and retrieval origin. Under Diagnose compare the labelled chunk ID with the selected context. Leave the expected answer blank to see the unconfirmed diagnosis.
4. Open Evaluation Lab. Compare BM25, hybrid and reranking on the same 32 cases. Compare retrieval recall with answer failures. In Developer inspect an individual retrieval attempt.
