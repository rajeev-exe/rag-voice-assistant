# V9 diagnosis — before application changes

Controlled local API replay: actual NASA PDF and Resume_FEB.pdf, High profile; consecutive resume requests share a real API conversation. Hosted inference disabled explicitly for privacy and reproducibility. CPU lexical baseline uses the real index with encoder disabled; dense/fusion are NOT MEASURED in this run. Reranking is off by the existing API default. FastAPI StaticFiles was pointed at a temporary empty directory for import only because frontend/ is absent. No application code changed for this diagnosis. Private resume passages and answers are excluded from this report.

Root causes:
- Identity and jokes reach evidence sufficiency, not a persona route. The frontend also blocks every question until upload.
- Generation is gated by GENERATION_FREE_VERIFIED and provider_ready; local replay uses an unlabelled extractive fallback. Identity queries explicitly bypass hosted generation even when authorized.
- No index hygiene removes navigation text; NASA physical page 7 (TOC) reaches final context. Comparison is a single bag-of-words search, so it retrieves shared mentions and an appendix before phase-specific sections. The fallback includes an isolated E and dot-leader fragments.
- Generic fuzzy normalization changes valid project to projects. Standalone general questions become person questions (Bitcoin Price Today).
- Profession is absent from concept mappings. The exact two-turn requested resume example returns answered, so a false refusal is NOT reproduced for that exact input here; it only extracts project/name evidence, without verified profession coverage. One last rewritten query is the only conversation memory.
- frontend/ is entirely missing in the supplied working tree; this prevents a fresh backend startup and browser text-upload reproduction. TXT/MD UTF-8 parsers exist; browser and encoding behavior require targeted reproduction.
- An old Ollama adapter exists only in generate.py, with a hard-coded model and no OLLAMA_ENABLED gate. It is not wired into the active routing chain.

## Stage traces

Dense candidates: unavailable in controlled lexical replay. Fused candidates: not executed. Reranked candidates: not executed. `ranked` below is the actual lexical ranking, not fused results. All key answers used provider local / model Local evidence (extractive fallback, no LLM).

### Compare Phase C and Phase D of NASA's project life cycle.

```json
{
  "normalized": "Compare Phase C and Phase D of NASA's projects life cycle.",
  "rewritten": "Compare Phase C and Phase D of NASA's projects life cycle.",
  "route": "hybrid retrieval",
  "mode": "bm25",
  "attempts": [
    {
      "query": "Compare Phase C and Phase D of NASA's projects life cycle.",
      "bm25": [
        "8eeb4887a4dc57a2:19:1",
        "8eeb4887a4dc57a2:245:3",
        "8eeb4887a4dc57a2:28:3",
        "8eeb4887a4dc57a2:28:1",
        "8eeb4887a4dc57a2:7:1",
        "8eeb4887a4dc57a2:28:4",
        "8eeb4887a4dc57a2:31:3",
        "8eeb4887a4dc57a2:57:1",
        "8eeb4887a4dc57a2:27:2",
        "8eeb4887a4dc57a2:57:3",
        "8eeb4887a4dc57a2:172:7",
        "8eeb4887a4dc57a2:285:1",
        "8eeb4887a4dc57a2:35:1",
        "8eeb4887a4dc57a2:35:2",
        "8eeb4887a4dc57a2:281:4"
      ],
      "BM25 ms": 15.64,
      "ranked": [
        "8eeb4887a4dc57a2:19:1",
        "8eeb4887a4dc57a2:245:3",
        "8eeb4887a4dc57a2:28:3",
        "8eeb4887a4dc57a2:28:1",
        "8eeb4887a4dc57a2:7:1",
        "8eeb4887a4dc57a2:28:4",
        "8eeb4887a4dc57a2:31:3",
        "8eeb4887a4dc57a2:57:1",
        "8eeb4887a4dc57a2:27:2",
        "8eeb4887a4dc57a2:57:3",
        "8eeb4887a4dc57a2:172:7",
        "8eeb4887a4dc57a2:285:1",
        "8eeb4887a4dc57a2:35:1",
        "8eeb4887a4dc57a2:35:2",
        "8eeb4887a4dc57a2:281:4"
      ]
    }
  ],
  "retrieved": [
    "8eeb4887a4dc57a2:19:1",
    "8eeb4887a4dc57a2:245:3",
    "8eeb4887a4dc57a2:28:3",
    "8eeb4887a4dc57a2:28:1",
    "8eeb4887a4dc57a2:7:1"
  ],
  "reranked": null,
  "context": [
    "8eeb4887a4dc57a2:19:1",
    "8eeb4887a4dc57a2:245:3",
    "8eeb4887a4dc57a2:28:3",
    "8eeb4887a4dc57a2:28:1",
    "8eeb4887a4dc57a2:7:1"
  ],
  "provider": "local",
  "model": "Local evidence",
  "status": "answered",
  "support_validation": "passed"
}
```

API latency: 89.21 ms. Source physical pages: [19, 245, 28, 28, 7].

### Who is Rajeev Gandhi?

```json
{
  "normalized": "Who is Rajeev Gandhi?",
  "rewritten": "Who is Rajeev Gandhi?",
  "route": "hybrid retrieval",
  "mode": "bm25",
  "attempts": [
    {
      "query": "Who is Rajeev Gandhi?",
      "bm25": [
        "e1ff598fea783734:1:0"
      ],
      "BM25 ms": 0.04,
      "ranked": [
        "e1ff598fea783734:1:0"
      ]
    }
  ],
  "retrieved": [
    "e1ff598fea783734:1:0"
  ],
  "reranked": null,
  "context": [
    "e1ff598fea783734:1:0"
  ],
  "provider": "local",
  "model": "Local evidence",
  "status": "answered",
  "support_validation": "passed"
}
```

API latency: 6.79 ms. Source physical pages: [1].

### What is his profession and what projects has he built?

```json
{
  "normalized": "What is his profession and what projects has he built?",
  "rewritten": "What is Rajeev Gandhi profession and what projects has he built?",
  "route": "hybrid retrieval",
  "mode": "bm25",
  "attempts": [
    {
      "query": "What is Rajeev Gandhi profession and what projects has he built?",
      "bm25": [
        "e1ff598fea783734:1:0",
        "e1ff598fea783734:1:6",
        "e1ff598fea783734:1:5",
        "e1ff598fea783734:1:1",
        "e1ff598fea783734:1:4",
        "e1ff598fea783734:1:2",
        "e1ff598fea783734:1:3",
        "e1ff598fea783734:2:3"
      ],
      "BM25 ms": 0.08,
      "ranked": [
        "e1ff598fea783734:1:0",
        "e1ff598fea783734:1:6",
        "e1ff598fea783734:1:5",
        "e1ff598fea783734:1:1",
        "e1ff598fea783734:1:4",
        "e1ff598fea783734:1:2",
        "e1ff598fea783734:1:3",
        "e1ff598fea783734:2:3"
      ]
    },
    {
      "query": "What is  profession and what projects has he built?",
      "bm25": [
        "e1ff598fea783734:1:6",
        "e1ff598fea783734:1:5",
        "e1ff598fea783734:1:1",
        "e1ff598fea783734:1:4",
        "e1ff598fea783734:1:2",
        "e1ff598fea783734:1:3",
        "e1ff598fea783734:2:3"
      ],
      "BM25 ms": 0.07,
      "ranked": [
        "e1ff598fea783734:1:6",
        "e1ff598fea783734:1:5",
        "e1ff598fea783734:1:1",
        "e1ff598fea783734:1:4",
        "e1ff598fea783734:1:2",
        "e1ff598fea783734:1:3",
        "e1ff598fea783734:2:3"
      ]
    }
  ],
  "retrieved": [
    "e1ff598fea783734:1:0",
    "e1ff598fea783734:1:6",
    "e1ff598fea783734:1:5",
    "e1ff598fea783734:1:1",
    "e1ff598fea783734:1:4"
  ],
  "reranked": null,
  "context": [
    "e1ff598fea783734:1:6",
    "e1ff598fea783734:1:5",
    "e1ff598fea783734:1:0"
  ],
  "provider": "local",
  "model": "Local evidence",
  "status": "answered",
  "support_validation": "passed"
}
```

API latency: 10.56 ms. Source physical pages: [1, 1, 1].

Learning questions: How do phase identifiers survive tokenization? What makes navigation text unsuitable as answer evidence? How should topic coverage be graded separately from an answered status?

## Final recovery findings

The raw NASA fragments originated in ranking and the local extractive answer path: navigation text entered context, common phase mentions outranked purpose sections, and arbitrary text slicing could truncate sentences. No dropped/duplicated SSE frame was established as the cause. The adapter now explicitly displays validated final answer events. Source cleaning, precise heading candidates, balanced comparison context and complete source-sentence selection address the backend defects. The final UI separately fixes left alignment, paragraph/code/table layout, vertical scrolling and composer/control overlap.

The actual twelve-turn resume replay additionally reproduced two false refusals during recovery: profile follow-ups were not expanded, and normalized spelling was lost when selecting fallback excerpts. Pronoun routing and normalized concept expansion corrected both. A live provider could also return a refusal or invalid-citation result despite sufficient evidence. That result now triggers a checked source fallback instead of a false document-evidence refusal; a dedicated regression covers it.

Conversation-summary, previous-answer simplification/expansion and citation intents read bounded server-owned chat history; they do not issue unrelated document searches. Citation IDs are rebased across turns and removed sources are marked unavailable. Conversation operations bypass the exact-answer cache so a new history summary cannot reuse stale history. General AI is explicitly opt-in, while identity and small talk stay local.

Fallback codes distinguish credentials missing/rejected, disabled inference/generation, rate limit, network failure, model unavailable, support rejection and insufficient evidence. Observatory receives the actual server trace and safe provider diagnostics.

Final verification: 95 Python tests passed; TypeScript/Vite production build passed. Actual consecutive local API and production-browser sequences are in eval/v9_release_api.json and eval/v9_browser_release.json. Full NASA browser ingestion: 297 pages, 2,179 extracted chunks, 1,800 real vectors, 208,914.8 ms in that run. Navigation-only chunks are intentionally not embedded. Current layout/callback and recorded-fallback UI tests are preserved in tests/v9_stage_browser.py and tests/v9_recorded_browser.py. Screenshots use public NASA phase excerpts; no private resume screenshot is published.

Private resume API regressions disabled external inference. The production-browser resume workflow used existing authorized provider settings; do not infer that a localhost application is offline. Physical audio, independent correctness/entailment grading, actual Senior Analyst document and live Ollama remain NOT VERIFIED. See V9_RESULTS.md and guide/05-VOICE-INTELLIGENCE.md for exact remaining device checks.
