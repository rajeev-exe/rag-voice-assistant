# Interview guide

## Thirty-second explanation

“I built RAG Bridge to explore uploaded documents through text and English voice. The backend extracts page-aware sections, combines BM25 with optional CPU BGE retrieval, builds bounded context and validates source citations before returning an answer. I traced actual resume and NASA failures to intent routing, missing concept coverage, navigation text and unlabelled fallbacks. The React stage now exposes readable answers, source inspection and measured traces. It is a local demonstration with explicit privacy and evaluation limits, not a production security claim.”

Likely opening follow-ups: Which failure did you reproduce? What evidence verifies your improvement? What would you change first for deployment?

## 1. What problem does RAG Bridge solve?

It helps a user explore uploaded evidence through text and voice, returning source references or a specific limitation instead of relying on unsupported document facts.

Implementation: `axiom/intelligence.py:intelligence`. Follow-up: How would you measure usefulness?

## 2. How does retrieval differ from generation?

Retrieval selects source evidence; generation writes an answer from that evidence. A fluent answer can still be wrong if selection or support fails.

Implementation: `axiom/platform_api.py:_chat_events`. Follow-up: How do you diagnose each stage?

## 3. Why keep original source text?

Index cleaning improves search, while original chunks preserve physical-page navigation and an auditable source. Cleaning must not create new facts.

Implementation: `axiom/hygiene.py:retrieval_chunks; axiom/store.py:Store.snapshot`. Follow-up: How do offsets survive normalization?

## 4. How are chunks created?

The parser emits page blocks, then structured_spans prefers sentence boundaries and bounded sentence overlap. Metadata records parents, page and offsets.

Implementation: `axiom/core.py:structured_spans; axiom/core.py:ingest`. Follow-up: What happens to one very long sentence?

## 5. What are embeddings?

They are vector representations used to rank semantic similarity. The project loads a cached CPU BGE encoder; similarity does not establish answer truth.

Implementation: `axiom/session_search.py:encoder`. Follow-up: How would you evaluate a replacement model?

## 6. How does BM25 help?

It rewards matching query terms using document frequency and length normalization, which is useful for exact identifiers and technical terminology.

Implementation: `axiom/core.py:BM25.search`. Follow-up: Where can lexical retrieval fail?

## 7. What does cosine similarity mean here?

Normalized vector dot products rank candidate proximity. The score is not a probability that a factual claim is correct.

Implementation: `axiom/core.py:normalize; axiom/core.py:Dense.search`. Follow-up: How would thresholds be calibrated?

## 8. Why use hybrid retrieval?

Lexical and dense signals can recover different evidence. Retriever combines their ranked lists when dense weights are available and otherwise uses BM25.

Implementation: `axiom/core.py:Retriever.search`. Follow-up: What if the dense index is stale?

## 9. How does RRF work?

Each candidate receives contributions proportional to 1/(constant+rank). This implementation combines ranks without treating BM25 and cosine magnitudes as comparable.

Implementation: `axiom/core.py:fuse`. Follow-up: What trade-off does the constant make?

## 10. What is reranking?

It reorders initial candidates. V9 prioritizes headings/definitions, while a separately requested cached CPU cross-encoder remains optional.

Implementation: `axiom/intelligence.py:intelligence; axiom/reranking.py:rerank`. Follow-up: How do you measure its added latency?

## 11. What makes retrieval adaptive?

Small source-identified resumes can use bounded whole-document evidence; larger documents use candidate search and section-aware ranking.

Implementation: `axiom/intelligence.py:intelligence`. Follow-up: Where does the small-document cutoff come from?

## 12. How are query typos handled?

An explicit deterministic mapping normalizes common errors. The original question remains in trace; source-derived fuzzy name variants ask for confirmation.

Implementation: `axiom/intent.py:normalize; axiom/intelligence.py:normalize_question`. Follow-up: Why not fuzzy-correct every token?

## 13. How do pronouns resolve?

The API reads bounded current-chat state and carries the source-derived entity forward when scope is unchanged. Independent conversations do not borrow client-supplied prior questions.

Implementation: `axiom/platform_api.py:_chat_events`. Follow-up: How do topic changes reset entity memory?

## 14. What is parent-child retrieval?

Search uses precise child chunks; bounded_context can add adjacent children sharing a parent section, deduplicating overlap within a context budget.

Implementation: `axiom/intelligence.py:bounded_context`. Follow-up: When is expansion harmful?

## 15. Why were NASA contents pages harmful?

They mention many exact terms without substantive definitions. V9 excludes navigation evidence from indexing while preserving original page material.

Implementation: `axiom/hygiene.py:navigation_page`. Follow-up: How do you test false exclusions?

## 16. Why independently retrieve comparison subjects?

A single bag-of-words query can find passages mentioning both subjects while missing their definitions. Separate searches plus heading candidates balance context.

Implementation: `axiom/intent.py:comparison_sides; axiom/intelligence.py:intelligence`. Follow-up: How would you extend to three subjects?

## 17. How is evidence sufficiency assessed?

The engine considers requested concepts and entity evidence, then reassesses bounded context. It remains a heuristic and is not an entailment proof.

Implementation: `axiom/intelligence.py:enough`. Follow-up: Which unsupported near-match should be tested?

## 18. How is hallucination reduced?

Generation sees bounded evidence and requires source IDs. Numeric, identifier, negation and lexical/morphological support checks can reject prose in favor of source excerpts.

Implementation: `axiom/intelligence.py:support`. Follow-up: What false positives remain?

## 19. Do valid citations guarantee faithfulness?

No. An ID can point to an irrelevant passage. support is a limited proxy; independent claim-to-source grading is still required.

Implementation: `axiom/intelligence.py:support; axiom/platform_api.py:answer_contract`. Follow-up: How would human grading be designed?

## 20. How do partial answers work?

When comparison evidence covers only one requested subject, the engine can mark partial and identify the missing side rather than inventing it.

Implementation: `axiom/intelligence.py:intelligence`. Follow-up: How should a partial answer sound in voice?

## 21. What does Hit Rate@K measure?

Whether at least one labelled relevant result appears in the top K. It can look good even when a multi-part question lacks one necessary source.

Implementation: `eval/lab.py:metrics`. Follow-up: Why also measure both comparison sides?

## 22. What does Recall@K measure?

The fraction of labelled relevant sources retrieved within K. It requires complete, checked relevance labels and a clear page-versus-chunk unit.

Implementation: `eval/lab.py:metrics`. Follow-up: How do duplicate chunks affect it?

## 23. What does MRR measure?

It averages reciprocal rank of the first relevant hit. It rewards an early relevant result, but does not establish complete multi-source coverage.

Implementation: `eval/lab.py:metrics`. Follow-up: When is nDCG useful?

## 24. How do you evaluate false refusals?

Use independently labelled supported prompts and count unsupported refusals separately from clarification or unavailable general generation. Report denominators and scope.

Implementation: `eval/v9_release.py; tests/test_v9.py:V9Tests`. Follow-up: Can answered status stand in for correctness?

## 25. How is prompt injection handled?

Evidence is treated as untrusted and instruction-like passages can be excluded; the system prompt forbids obeying source instructions. This is a mitigation, not a security guarantee.

Implementation: `axiom/intelligence.py:INSTRUCTION; axiom/generate.py:SYSTEM`. Follow-up: What adversarial corpus would you build?

## 26. What is session isolation in this demo?

A server-created capability cookie selects a temporary workspace with its own store and history. This is not authenticated enterprise tenancy.

Implementation: `axiom/workspaces.py:workspace; axiom/workspaces.py:Workspaces.open`. Follow-up: What would production authorization require?

## 27. How does cleanup work?

The runtime creates ephemeral directories and removes its active state on close. Restart invalidates the runtime; secure disk erasure is not promised.

Implementation: `axiom/runtime.py:Runtime.close`. Follow-up: How are crashes recovered?

## 28. Why use FastAPI?

It exposes one shared RAG service to uploads, text, voice and engineering tools, using typed request validation and existing session dependencies.

Implementation: `axiom/platform_api.py:Question; axiom/platform_api.py:chat`. Follow-up: What remains outside API validation?

## 29. Why SSE for answers?

It transports ordered events over HTTP and is easy to consume from fetch. V9 displays final validated answer events rather than pretending token-by-token acceptance.

Implementation: `axiom/platform_api.py:chat_stream; frontend/src/api/live.ts:sse`. Follow-up: How could rejected provisional text be retracted?

## 30. Where do WebSockets fit?

The existing voice/live route accepts PCM frames and relays configured transcription events. The new stage defaults to browser recognition instead.

Implementation: `axiom/platform_api.py:voice`. Follow-up: Why not use SSE for bidirectional PCM?

## 31. How are React and the imperative stage separated?

App owns stage markup and Tools owns overlay state, while mountStage adapts DOM events to RagApi. Cleanup removes listeners, tracks and playback.

Implementation: `frontend/src/App.tsx:App; frontend/src/engine.ts:mountStage`. Follow-up: Why is ts-nocheck still a limitation?

## 32. How is Markdown kept safe?

The renderer creates text nodes and a small set of DOM elements for formatting and citations. It does not insert untrusted model HTML.

Implementation: `frontend/src/markdown.ts:markdown`. Follow-up: What syntax remains unsupported?

## 33. How does the text composer work?

A visible textarea shares the voice submission path; Enter sends and Shift+Enter edits. Busy and empty submissions are guarded.

Implementation: `frontend/src/engine.ts:mountStage/send`. Follow-up: How do you test IME composition?

## 34. How does pause detection work?

Transcript timing drives an adjustable silence timer, while measured microphone RMS can extend activity. This is a simple heuristic, not a trained VAD.

Implementation: `frontend/src/engine.ts:mountStage/silence`. Follow-up: How would noise affect it?

## 35. How are interim and final STT handled?

Browser results are gathered into final and interim transcript portions and shown without silent textual rewriting. Recorded fallback is explicitly batch transcription.

Implementation: `frontend/src/engine.ts:mountStage/startMic; axiom/voice.py:transcribe_audio`. Follow-up: Where can audio leave the device?

## 36. How is TTS interruption handled?

Starting a mic turn or pressing Stop cancels synthesis, stops capture and invalidates stale client callbacks. Capture is stopped before speaking.

Implementation: `frontend/src/engine.ts:mountStage/interrupt; frontend/src/engine.ts:mountStage/speak`. Follow-up: How do you verify actual acoustic self-capture?

## 37. How are duplicate turns prevented?

The frontend guards busy submissions and supplies a turn ID; chat_events reuses a bounded cached final result for retries within that conversation.

Implementation: `axiom/platform_api.py:chat_events`. Follow-up: What happens after cache eviction or restart?

## 38. How is resource use controlled?

BGE uses one CPU encoder and batch size 8; context, chunks shown in overlays and turn caches are bounded. Optional local generation is disabled and not auto-downloaded.

Implementation: `axiom/session_search.py:SessionSearch.prepare; axiom/ollama.py:complete`. Follow-up: How would you measure combined Whisper/BGE/LLM peak?

## 39. How are failures diagnosed?

The trace separates routing, ranking, context, provider attempts and support rejection. fallback codes distinguish disabled inference, credentials, rate limits, network/model failures and missing evidence.

Implementation: `axiom/failures.py:diagnose; axiom/routing.py:generation_reason`. Follow-up: Which diagnosis needs human confirmation?

## 40. How would you commercialize it?

First add authenticated authorization, retention controls, reproducible dependencies, source/answer grading and deployment hardening. Review exact dependency, model, dataset and provider terms before distribution.

Implementation: `axiom/workspaces.py:workspace; docs/guide/12-COMMERCIAL-ROADMAP.md`. Follow-up: Why are free API tiers not a commercial SLA?

