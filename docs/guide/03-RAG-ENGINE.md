# RAG engine

`parsing.pages` reads PDF, text, Markdown and supported Office formats. Text decoding accepts UTF-8 and BOM-marked UTF-16. `core.ingest` preserves physical pages, exact source spans, sections and parent IDs. `store.Store.add` adds source-derived document metadata and atomically publishes a snapshot. Original source text remains in the store; `hygiene.retrieval_chunks` excludes navigation evidence and repeated headers from the search representation.

`core.BM25.search` supplies lexical candidates. `Dense.search` uses normalized CPU BGE vectors when the already cached encoder is available. `fuse` performs unweighted reciprocal-rank fusion. Missing model weights produce lexical mode, not invented vectors. Initial embedding batches stay at 8 and one singleton encoder is protected by MODEL_LOCK.

`intelligence.enough` checks requested concepts and entity evidence; it is not semantic entailment. `support` checks citation IDs, numbers, negation and a lexical/morphological support proxy. A passing proxy does not independently establish correctness. Failed synthesis uses labelled, source-derived complete excerpts. Provisional model tokens are not displayed as accepted answers.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
