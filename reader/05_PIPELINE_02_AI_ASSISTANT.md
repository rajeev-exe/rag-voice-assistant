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
