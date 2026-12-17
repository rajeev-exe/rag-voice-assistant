# V3 delivery

The active React/FastAPI workspace now runs three shared pipelines and exposes their observations. See [the interview map](interview-map.md) for engineering explanations and tests for all ten topics.

| Verification | Result |
|---|---|
| Full Python suite | 78 passed |
| Frontend | TypeScript check and Vite production build passed |
| Chrome | File-backed speech through real local Whisper, typed and spoken chat, screenshots, reload, restart cleanup and duplicate-launch checks passed |
| Voice events | All twelve mocked event-contract checks passed. A synthetic playback sink received the answer and cancellation. Physical playback, acoustic barge-in, accents and device noise remain unverified. |
| Offline benchmark | 32 cases, 26 with positive retrieval labels. Hybrid recall@5 1.000, precision@5 0.246, MRR 0.981, nDCG@5 0.988, hit rate@5 1.000. |
| Answer construction | Hybrid matched 31/32 reference-phrase/status checks. It retrieved both depot counts and omitted the requested sum from prose. Threshold at 100% correctness returned exit code 1. |
| Latency | Hybrid median 5.10 ms, P95 5.69 ms including local extractive answer construction. Reranking median 12.95 ms, P95 37.58 ms. These tiny synthetic workloads exclude hosted generation and index build time. |
| Audio benchmark | Thirty warm CPU transcriptions of one synthetic recording measured median 324.5 ms, P95 378.1 ms. Final local voice browser run observed 495.6 MiB peak backend RSS. |
| Hosted comparison | Groq answered the same synthetic question using all documents and BM25 passages at three placements. Both grounded modes matched at each placement. Plain answers missed all three, including two empty outputs. Usage and actual model are in eval/synthetic/placement.json. |

## Changed files

- Backend changes under `axiom/` include `core.py`, `store.py`, `session_search.py`, `session_history.py`, `platform_api.py`, `routing.py` and `reader.py`. New modules are `intelligence.py`, `failures.py`, `workspaces.py`, `local_speech.py`, `parsing.py`, `reranking.py`, `structured.py` and `vector_store.py`.
- Frontend changes include `frontend/index.html` and `frontend/src/{main.tsx,Answer.tsx,Sidebar.tsx,Labs.tsx,speech.ts,style.css}`.
- Evaluation changes include `run.py`, `eval/{lab.py,comparison.py,voice_files.py,ragas_adapter.py}` and the synthetic corpus, gold cases, experiment and placement results in `eval/synthetic/`.
- Verification changes include `tests/{test_v3.py,v3_browser.py,voice_matrix.py,react_browser.py,react_voice_fixture.py}`, the generated calibration WAV with provenance, its .gitignore exception, and five screenshots in `screenshots/v3/`.
- Documentation changes include README, HANDOFF, PROGRESS, DECISIONS, Reader chapters 08 and 13, and the architecture, interview, failures, scaling, latency, voice-tests and delivery documents in docs.
- Removed files: none.

## Reproduce

```sh
.venv/bin/python run.py all --port 8501
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m eval.lab --min-recall 0.9 --min-correctness 0.85
.venv/bin/python tests/voice_matrix.py
.venv/bin/python tests/v3_browser.py
```

The launcher reuses a healthy instance. Rebuild frontend source changes with `(cd frontend && npm run build)`. Real local voice verification uses cached tiny.en and file-backed Chrome audio. The test never uploads private workspace documents. The gated hosted comparison uses only the checked-in synthetic corpus.

## Remaining acceptance

See [the device matrix](voice-tests.md) and [handoff](../HANDOFF.md). Claim support and reference-phrase grading are heuristics. Corpus-level positional placement and short test documents do not establish long-context performance at scale. SQL and relationship traversal accept restricted question forms. Optional OCR and the RAGAS dataset adapter need dependency-enabled acceptance tests. Semantic answer caching and enterprise authentication remain deferred. The local speech process emitted a semaphore cleanup warning on exit.
