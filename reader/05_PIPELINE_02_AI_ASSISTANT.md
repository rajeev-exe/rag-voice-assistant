# Pipeline 02: AI Assistant

Understand BM25, embeddings, rank fusion, grounding and citations.

```mermaid
flowchart LR
 Q[Question] --> B[BM25] --> F[Rank fusion]
 Q --> V[Cosine search] --> F --> E[Evidence] --> G[Optional provider] --> C[Citation check]
```

Purpose: find source passages and optionally synthesize an answer. Input: question and document scope. Output: passages and either evidence-only text or a hosted answer. `Retriever.search` computes lexical and optional dense rankings and `fuse` uses reciprocal ranks; `routing.answer` constructs bounded context and validates IDs. An existing ID does not prove support. Provider failure returns evidence-only mode. Verify using a question with a known page and inspect the passage; check an unrelated question manually because refusal has not been validated. Question: why might dense search find an irrelevant passage?

Read the existing detailed reference: [Pipeline 02: AI Assistant](../docs/HOW_RAG_BRIDGE_WORKS.md). Relevant code: `axiom/core.py, axiom/routing.py`.

**Practical exercise:** Ask a question in evidence-only mode and inspect the source passage.

**Interview question:** Why does a valid citation ID not prove a claim?

| Stage and code | Example input → output | Failure and verification | Interview prompt |
|---|---|---|---|
| Scope, app.py perform_query | “Explain that” → previous question plus follow-up. Selected document IDs constrain both rankings. | Compare scopes and inspect cited filenames. Topic changes can confuse the heuristic. | When should conversational context expire? |
| Lexical, axiom/core.py BM25.search | “logical decomposition” → ranked chunks using rare matching terms and length normalization. | Compare query wording in the Observatory. Synonyms may share no tokens. | Why can a rare term outweigh a common one? |
| Dense, axiom/core.py Dense.search | Query → normalized embedding → dot products against all indexed vectors. | Inspect top vector hits. Similar wording can still express a different fact. | Why normalize both operands? |
| Merge, axiom/core.py fuse | Two rankings → sum of reciprocal ranks using offset 60. | Compare hybrid against each individual ranking. A poor candidate set limits reranking. | Why does a fusion score lack a percentage interpretation? |
| Select, app.py perform_query | Five hybrid hits → term-overlap rerank and at most three matching passages. | Check the full chunk against the excerpt. Review the cutoff against your own corpus. | Why can an exact-word filter miss a synonym? |
| Answer, axiom/routing.py answer | Question and numbered passages → cited answer, refusal or fallback. | Ask for an absent fact and inspect every cited page. Valid IDs alone cannot establish support. | Which failure triggers local evidence display? |

The displayed match score is 100 times the query–passage cosine, rounded and clipped to 0–100. NASA development labels supplied the provisional Partial threshold .677 and Strong threshold .741. Below .677 the UI hides the weak dense hit. Lexical-only retrieval has no comparable percentage. Read [the evaluation notes](11_AI_EVALUATION_AND_TESTING.md) before interpreting a score.
