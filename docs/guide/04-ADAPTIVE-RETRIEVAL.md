# Adaptive retrieval

Small resumes with source-derived type metadata and text within RAG_CONTEXT_CHARS use bounded complete-document context for profile topics. The default is 12,000 characters, clamped between 2,000 and 16,000. Large documents use the active lexical or hybrid index and heading/definition priority. A cached CPU cross-encoder can be explicitly requested; it is optional.

`intent.expand` maps concepts such as profession, experience and education to related terms and document headings. Explicit typo corrections preserve the original transcript in the trace. `normalize_question` asks for confirmation for ambiguous fuzzy names. No person is inferred from unrelated document text.

Comparison subjects are searched independently. Source-heading matches recover precise children that common terms bury in BM25. Context is bounded and duplicate children are removed. `bounded_context` can expand neighbouring children sharing a parent. Corrective retrieval is bounded; it is not an open agent loop.

`structured.table` executes a restricted deterministic table grammar when structured cells are available. It is not arbitrary user SQL. General multi-document synthesis and complex comparison parsing remain heuristic.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
