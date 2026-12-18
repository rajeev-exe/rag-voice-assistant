# V9 measured results

The baseline preceded application changes; see DIAG_V9.md. These matched requests use actual PDFs and a real TestClient conversation, with CPU lexical retrieval and external inference disabled. Current general-knowledge smoke requests explicitly opt in to General AI. Dense/fused/reranker benchmark quality is NOT VERIFIED by this controlled replay. A production browser run separately uses the real cached BGE path.

| Question | Before status / ms | After status / ms |
|---|---|---|
| Who are you? | refused / 11.05 | answered / 15.36 |
| Tell me a joke | refused / 3.55 | answered / 8.07 |
| What is 2 + 2? | refused / 4.18 | answered / 10.7 |
| Bitcoin price today | refused / 4.78 | answered / 6.66 |
| Compare Phase C and Phase D of NASA's project life cycle. | answered / 89.21 | answered / 417.26 |
| Who is Rajeev Gandhi? | answered / 6.79 | answered / 26.93 |
| What is his profession and what projects has he built? | answered / 10.56 | answered / 20.91 |

These are single API request timings, excluding ingestion, and not a speedup claim. Independent answer correctness and claim-level citation entailment remain NOT VERIFIED.

| Check | Before | Current |
|---|---|---|
| Key document questions falsely refused (status only) | 0/3 | 0/3 |
| Identity/joke false document refusals | 2/2 | 0/2 |
| Phase-purpose source-page coverage in final context | 0/2 | 2/2 |
| NASA phase-purpose page Hit Rate@5 / Recall@5 / MRR@5, n=1 | 0 / 0 / 0 | 1 / 1 / 1 |
| Correct unsupported refusals, release API food + salary | Baseline not measured | 2/2 |
| Full resume supported-prompt refusal rate, release API | Baseline not measured | 0/11 |
| NASA/conversation supported-prompt refusal rate, release API | Baseline not measured | 0/6 |

The phase-purpose labels are physical pages 38/40, printed 28/30, checked directly against extraction. Metrics use final context order and page units; they are not a general NASA retrieval benchmark. The original key resume prompts already had answered statuses, but those statuses did not verify profession/project coverage. V9's independently labelled synthetic profile test asserts both facts, without production answer templates.

The release API sequence and machine-readable statuses are in eval/v9_release_api.json. It includes the full actual-resume sequence, consecutive follow-ups, current-conversation operations, NASA questions and an injection refusal. The real Senior Analyst upload was not found; verification on that actual document is blocked. No fictional result is substituted.

Fallback failures are classified separately: credentials missing/rejected, external inference disabled, generation disabled, rate limit, network failure, model unavailable, provider failure, rejected source support and insufficient evidence. The Observatory displays the safe code, stage, provider attempts and original/normalized/rewritten questions. Support checking remains heuristic and can reject valid paraphrases; source fallback is explicitly labelled.

## Authorized public-provider check

- Compare Phase C and Phase D of NASA's project life cycle.: answered, groq / openai/gpt-oss-20b, llm, 1522.25 ms; support proxy passed.
- What is 2 + 2?: answered, groq / openai/gpt-oss-20b, llm, 398.31 ms; support proxy not_evaluated.

Those requests used public NASA evidence under existing provider authorization. They establish a live request and support-proxy result, not independent factual grading. Physical microphone capture, audible output and combined BGE/Whisper/Ollama peak RAM remain NOT VERIFIED.

## Release verification

- Final Python regression suite: **95 passed**, 1.269 seconds in the recorded final run. Earlier 86/91/93-test checkpoints are historical, not the final count.
- Final frontend: TypeScript and Vite build passed; index asset `index-ODtnyKEB.js`. No frontend unit-test framework was introduced.
- Actual browser: real resume six-turn workflow, citation expansion and server history; isolated full NASA seven-turn workflow, with the salary question refused. See eval/v9_browser_release.json. Existing provider authorization allowed the browser resume requests; the local API benchmark remained external-inference-disabled.
- Full NASA ingestion: **297 pages, 2,179 extracted chunks, 1,800 actual searchable vectors, 208,914.8 ms**. This is an ingestion observation, not a retrieval accuracy measurement.
- Current build on desktop/mobile: composer click/focus, Shift+Enter, Enter/Send, citation dialog, actual Observatory, scrolling upward and document-width bounds passed. The checked desktop panel had 203 px client height and 311 px content in one fallback run. Screenshots use a public two-page NASA excerpt to avoid publishing resume data.
- Automated speech: mocked English recognition callback produced one actual backend turn; speech-output callback and Stop passed. A separate mocked batch-STT response verified failure → recording → transcript review, without automatic submission. These are not physical microphone/speaker or hosted STT tests.
- Full local actual-resume sequence: 11 supported prompts answered; favourite food refused. Separate six-turn resume and seven-turn NASA conversational API sequences also passed status checks. Actual citation text and source references are inspectable; independent factual grading remains NOT VERIFIED.
- Runtime-close regression verifies removal of temporary session history. Browser conversations used separate cookie contexts. This is not an enterprise security or secure-erasure claim.

Reproduce browser checks, after launching the backend, with `.venv/bin/python tests/v9_browser.py`, `tests/v9_stage_browser.py`, and `tests/v9_recorded_browser.py`. The full test needs the local actual PDFs; the latter recorded test explicitly mocks the STT response. Provider output can vary; invalid prose must be replaced by a labelled source fallback.
