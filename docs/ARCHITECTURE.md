# Architecture

## 1. End-to-end flow

```
Upload -> Parse -> Clean -> Sections -> Chunk -> Embed (batched) -> Index (BM25 + dense)
                                                                   |
Voice/Text question -> Normalize -> Route -> Rewrite -> Retrieve (BM25 + dense) -> RRF
   -> (Rerank) -> Evidence check -> Context assembly -> LLM -> Citation validation -> Text + Speech
```

## 2. Ingestion
| Stage | What happens | Why |
|---|---|---|
| Parse | Extract text with layout awareness; OCR only for pages without a text layer | Bad parsing caps every later stage |
| Clean | Remove repeated headers/footers, fix hyphenation | Noise hurts both BM25 and embeddings |
| Sections | Detect headings (numbering, case, font) | Keeps meaning inside a section |
| Chunk | Sections -> paragraphs -> sentences only if too long; 200–400 tokens, 10–15% overlap | Precision without losing context |
| Embed | Batches of 16–32 with BGE-small (384-d); cache by chunk hash | Fast, free, repeatable |
| Index | Incremental BM25 plus dense vectors | Two complementary signals |

Each chunk carries: document, page, section title, chunk index, parent section, character offsets.
Parent–child: search small child chunks, hand the parent section to the LLM.

## 3. Retrieval
- **BM25** finds exact words, names, codes. **Dense** finds meaning. Neither is enough alone.
- **RRF** merges two rank lists without comparing incompatible scores:
  `score(d) = sum over lists 1 / (k + rank(d))`, commonly k = 60.
- **Reranker (optional)** re-scores the top candidates with a cross-encoder; lazy loaded to protect RAM.
- **Router** picks a strategy: name/identifier, definition, summary, comparison, follow-up, ambiguous.
- **Corrective retrieval**: if evidence is weak, rewrite the query once and retry before refusing.

## 4. Evidence policy
Never use one similarity threshold as proof of absence (BM25, cosine and RRF are different scales).
Decision order: exact names/headings -> hybrid candidates -> coverage check -> bounded retry ->
grounded answer -> partial answer -> clarifying question -> refusal only if evidence stays missing.

## 5. Generation
The prompt gives the model only retrieved context inside delimiters, tells it the context is untrusted
reference text, and requires `[S#]` citations. Citation validation then checks that cited ids exist and
support the statement. Providers are swappable (Groq, Gemini, OpenRouter, optional Ollama).

## 6. Voice
Listen -> live interim transcript -> end-of-speech (or silence timer) -> RAG -> spoken answer ->
resume listening. English is the locked transcription language; turn ids discard stale events.

## 7. Frontend (single stage)
One page. A canvas particle orb (state + mic amplitude), a telemetry panel fed by real ingest events,
a floating text area, a chunk-star ring, an inspector card, and a scrollable answer area. All backend
access goes through one adapter (`frontend/src/api/live.ts`) using a small event contract
(`frontend/src/api/events.ts`).

## 8. Session privacy
Everything is stored in app-owned temp storage and cleared on backend restart. Credentials, code,
model weights and fixtures are preserved.

## 9. Design decisions worth explaining
1. Hybrid over dense-only: names, SKUs and error codes need lexical match.
2. RRF over score blending: rank-based, no tuning of incompatible scales.
3. Local embeddings: zero cost, private, works offline once cached.
4. Session-only storage: privacy by default.
5. Event-sourced UI: the animations show real pipeline events, never fake progress.
