# AI models and algorithms

Understand the purpose of BM25, embeddings, cosine and fusion.



Read the existing detailed reference: [AI models and algorithms](../docs/AI_CONCEPTS.md). Relevant code: `axiom/core.py`.

**Practical exercise:** Compute a two-item reciprocal-rank fusion example by hand.

**Interview question:** Why do we not add raw BM25 and cosine scores?

| Component | Role in this implementation | What to inspect |
|---|---|---|
| BM25 | Score tokens using their corpus rarity, frequency and passage length. | Compare acronym and natural-language queries. |
| BGE small English | Encode questions and passages on CPU into 384-dimensional vectors. | Compare cosine rankings with BM25. |
| Reciprocal rank fusion | Add 1/(60 + rank) for each list containing a chunk. | A chunk ranked first twice receives 2/61 before reranking. |
| Local term reranker | Reorder up to five fused candidates by distinct matching query terms. | Compare the development and held-out MRR in the resume ledger. |
| GPT-OSS through Groq or a free OpenRouter route | Generate text using selected passages when authorized. | Inspect actual provider, citation IDs and original source wording. |
| Whisper tiny.en | Decode short local microphone windows on CPU. | Check partial words, silence boundaries and errors in identifiers. |

A PCA map projects centered vectors onto two directions of highest variance. A high-dimensional neighbor relationship can disappear in that projection. Use the map to inspect the corpus and the highlighted answer chunks, then verify the actual passages.

RAG supplies external evidence at answer time. Fine-tuning changes learned parameters and can change behaviour. A small authorized corpus can fit directly into a long-context prompt. Retrieval can reduce transmitted context, and prompt caching depends on provider support. RAG can still produce unsupported answers. Comparison Lab uses a fixed synthetic question for the plain, full-context and retrieved-context comparison.
