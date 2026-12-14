# RAG Bridge interview guide

These answers describe the current prototype. Replace any example with your own verified observations. The first 25 questions below are a priority revision set.

## Twenty-five priority questions

1. **What is a dataclass?** A concise way to define data containers; Chunk holds an ID, source, page and text. *(Python)*
2. **Why is Chunk frozen?** It discourages accidental modification after ingestion and makes the metadata easier to reason about. *(Python)*
3. **What does BM25 do?** It ranks chunks using query terms, term frequency, rarity and document length. *(Algorithms)*
4. **Why combine ranks instead of scores?** BM25 and cosine scores use different scales; rank fusion avoids directly treating them as comparable. *(Algorithms)*
5. **What is approximate nearest neighbor search?** An index sacrifices some exactness to speed large-scale similarity search; it is not implemented here. *(Algorithms)*
6. **What is RAG?** Retrieval-augmented generation retrieves passages, then supplies selected evidence to a language model. *(RAG)*
7. **How is RAG different from fine-tuning?** RAG supplies external context at inference; fine-tuning changes model parameters during training. *(RAG)*
8. **What is evidence-only mode?** It displays retrieved passages without claiming that a model synthesized an answer. *(RAG)*
9. **What is the limitation of page-level gold labels?** Another page might contain equally valid evidence but be counted as a miss. *(RAG)*
10. **Did you train GPT-OSS?** No. The project integrates a pretrained model; we built the retrieval and orchestration application. *(LLMs and embeddings)*
11. **Why use GPT-OSS 20B?** It is a configurable hosted default available through Groq, avoiding a large local LLM; live access remains unverified. *(LLMs and embeddings)*
12. **Why is inference remote?** A hosted provider runs the large generator so the laptop does not need to hold it in memory. *(LLMs and embeddings)*
13. **Why use a separate embedding model?** BGE converts text to vectors for retrieval; the generator produces language from the selected context. *(LLMs and embeddings)*
14. **What is an API?** A defined interface for software to request a service and receive a response. *(APIs and orchestration)*
15. **Where is the API key stored?** The current configuration loader reads an environment variable or the local .env file; it should never be placed in source control. *(APIs and orchestration)*
16. **What is orchestration here?** The app coordinates retrieval, prompt construction, provider call, validation and display. *(APIs and orchestration)*
17. **What is page hit@5?** It measures whether at least one annotated source page appears among the first five results. *(Evaluation)*
18. **What is MRR?** Mean reciprocal rank averages the reciprocal rank of the first labelled relevant result. *(Evaluation)*
19. **Why distinguish page hit from general accuracy?** A retrieval hit says nothing by itself about whether a generated answer is correct or supported. *(Evaluation)*
20. **What is a gold label?** A human-defined expected answer or relevant evidence reference used as a comparison target. *(Evaluation)*
21. **What is prompt injection?** Untrusted evidence tries to influence instructions or cause disclosure rather than serve as data. *(Security and reliability)*
22. **What does citation validation prove?** It checks that cited IDs were supplied; it does not prove that a claim follows from evidence. *(Security and reliability)*
23. **How is a partial update prevented?** Document metadata and chunks are written to one temporary snapshot then atomically replaced. *(Security and reliability)*
24. **How did NASA guidance influence development?** We use requirements, traceability, verification, validation, risk records and explicit design decisions. *(Systems engineering)*
25. **What is verification?** Checking whether a component meets its specified requirement, such as a test confirming duplicate rejection. *(Systems engineering)*

## Full question bank

### Python

1. **What is a dataclass?** A concise way to define data containers; Chunk holds an ID, source, page and text.
2. **Why is Chunk frozen?** It discourages accidental modification after ingestion and makes the metadata easier to reason about.
3. **What does a list comprehension do?** It builds a list from an iterable, often filtering or transforming items; the store uses it for chunks.
4. **What is a dictionary used for here?** It maps names to values, such as document metadata and evaluation results.
5. **What does a context manager do?** It performs setup and cleanup; file and lock handles are closed even if an exception occurs.
6. **Why catch exceptions around hosted calls?** Network, authentication or quota errors should lead to a visible evidence-only fallback.
7. **What is a generator?** An iterable that produces values on demand; chunk_text yields each word window.
8. **Why use pathlib?** Path provides portable file path operations, though file locking in this project is Linux-specific.
9. **What is a unit test?** A focused automated check of behavior; our tests use temporary directories and mocked HTTP.
10. **Why use JSON?** It is readable and easy to inspect, but a large corpus eventually needs a more scalable store.

### Algorithms

11. **What does BM25 do?** It ranks chunks using query terms, term frequency, rarity and document length.
12. **Why use inverse document frequency?** A term occurring in fewer chunks is often more discriminative than one appearing everywhere.
13. **What is term frequency?** The number of occurrences of a token in a chunk; BM25 applies diminishing returns.
14. **What is reciprocal rank fusion?** RRF sums 1 divided by a constant plus rank from each result list.
15. **Why combine ranks instead of scores?** BM25 and cosine scores use different scales; rank fusion avoids directly treating them as comparable.
16. **What does cosine similarity compare?** The angle between vectors; for normalized vectors it equals their dot product.
17. **What is exact vector search?** The query is compared with all vectors; it is simple but cost grows with corpus size.
18. **What is approximate nearest neighbor search?** An index sacrifices some exactness to speed large-scale similarity search; it is not implemented here.
19. **What is tokenization here?** A regular expression lowercases text and extracts word-like terms for BM25.
20. **Why use overlapping chunks?** Overlap helps preserve context at boundaries, at the cost of more repeated text and vectors.

### RAG

21. **What is RAG?** Retrieval-augmented generation retrieves passages, then supplies selected evidence to a language model.
22. **How is RAG different from fine-tuning?** RAG supplies external context at inference; fine-tuning changes model parameters during training.
23. **What is evidence-only mode?** It displays retrieved passages without claiming that a model synthesized an answer.
24. **What metadata accompanies a chunk?** The chunk has a stable ID, source filename, physical page and text.
25. **Why keep physical page numbers?** They let a user locate the evidence in the PDF; printed labels may differ.
26. **What is the default chunk configuration?** The Knowledge Studio default is Medium: 220 words with 35 words overlap; the High profile uses 180 and 35.
27. **Can a relevant answer cross chunk boundaries?** Yes. Overlap helps but does not guarantee that a complete answer is contained in one chunk.
28. **How is document scope applied?** Results are filtered by document identifier before the final candidate selection.
29. **What is the limitation of page-level gold labels?** Another page might contain equally valid evidence but be counted as a miss.
30. **Does retrieval prove an answer is correct?** No. Relevant retrieval and faithful answer generation are separate things to assess.

### LLMs and embeddings

31. **Did you train GPT-OSS?** No. The project integrates a pretrained model; we built the retrieval and orchestration application.
32. **Why use GPT-OSS 20B?** It is a configurable hosted default available through Groq, avoiding a large local LLM; live access remains unverified.
33. **What does open-weight mean?** The model weights are made available under terms; it does not imply every training component or dataset is open.
34. **Why is inference remote?** A hosted provider runs the large generator so the laptop does not need to hold it in memory.
35. **What does Groq provide?** Groq provides hosted inference APIs; actual limits and eligibility depend on the account and plan.
36. **Why use a separate embedding model?** BGE converts text to vectors for retrieval; the generator produces language from the selected context.
37. **Which embedding model is configured?** BAAI/bge-small-en-v1.5, with 384-dimensional vectors in the current code.
38. **Why normalize vectors?** Normalized dot products give cosine similarity, simplifying exact vector search.
39. **What is an embedding batch?** A group of texts processed together; the current initial batch size is eight.
40. **What does attention do?** Transformer attention combines information across tokens using learned query, key and value representations.

### APIs and orchestration

41. **What is an API?** A defined interface for software to request a service and receive a response.
42. **What HTTP method is used for generation?** The application sends a POST request with JSON to the configured provider endpoint.
43. **What happens on HTTP 429?** The generation adapter reports a quota error; the interface can show evidence-only mode.
44. **Why set timeouts?** A timeout prevents a stalled external request from blocking indefinitely.
45. **Where is the API key stored?** The current configuration loader reads an environment variable or the local .env file; it should never be placed in source control.
46. **What is orchestration here?** The app coordinates retrieval, prompt construction, provider call, validation and display.
47. **What makes a provider interchangeable?** A stable application-facing interface separates calling code from provider-specific transport; the current adapter is basic.
48. **Is this an autonomous agent?** No. It is a fixed retrieval and generation workflow without autonomous tool planning.
49. **What does the evidence prompt contain?** The question and selected passages, labeled with IDs, source filenames and physical pages.
50. **Why default to evidence-only?** It makes local retrieval available without credentials or external data transfer.

### Evaluation

51. **What is page hit@5?** It measures whether at least one annotated source page appears among the first five results.
52. **What is MRR?** Mean reciprocal rank averages the reciprocal rank of the first labelled relevant result.
53. **Why distinguish page hit from general accuracy?** A retrieval hit says nothing by itself about whether a generated answer is correct or supported.
54. **Why keep a held-out set?** It offers a separate check after development decisions; its labels and independence still need review.
55. **What is a gold label?** A human-defined expected answer or relevant evidence reference used as a comparison target.
56. **What is the current evaluation limitation?** The dataset is small, NASA-focused and based on incomplete page labels; it is not an unbiased benchmark.
57. **Can you compare latency without initialization?** Yes, if reported clearly; it measures warmed retrieval, not model loading or end-to-end latency.
58. **How do you evaluate refusal?** Use labelled unanswerable questions and record whether the system refuses appropriately; live results are not yet measured.
59. **Why inspect failures?** A miss can arise from extraction, incomplete labels, vocabulary mismatch, chunking or ranking.
60. **Why did hybrid not always beat BM25?** The modes rank differently and a small set can favor either; do not assume fusion always improves quality.

### Security and reliability

61. **What is prompt injection?** Untrusted evidence tries to influence instructions or cause disclosure rather than serve as data.
62. **Do prompt instructions eliminate prompt injection?** No. They are one mitigation and must be complemented by system boundaries and testing.
63. **What does citation validation prove?** It checks that cited IDs were supplied; it does not prove that a claim follows from evidence.
64. **How are duplicates detected?** A SHA-256 hash of full document bytes identifies exact duplicates.
65. **Why sanitize file names?** Reducing input to a base name helps prevent uploaded names from traversing directories.
66. **What is the upload limit?** The store currently rejects files larger than 25 MiB or empty files.
67. **How are writes coordinated?** Linux file locks restrict corpus updates to a single writer.
68. **How is a partial update prevented?** Document metadata and chunks are written to one temporary snapshot then atomically replaced.
69. **What happens to vectors when the corpus changes?** They are invalidated before the new snapshot is committed, preventing stale vectors from being used.
70. **Is the app multi-tenant?** No. It has no tenant isolation, authentication or document-level authorization.

### Voice

71. **What is the voice pipeline?** A user records or uploads audio, obtains a transcript, edits it, submits it to RAG, then can play the answer.
72. **When does audio leave the machine?** Only after the user explicitly clicks Transcribe with Groq in the voice workspace.
73. **Which speech model is configured?** whisper-large-v3-turbo is the configured Groq transcription model; live access remains unverified.
74. **What is speech-to-text?** It converts a recorded audio signal into a text transcript.
75. **What is text-to-speech?** It generates spoken audio from text; this interface uses browser speech synthesis where available.
76. **Is voice continuous streaming?** No. It is push-to-talk with a separate transcription step.
77. **Why allow transcript editing?** Speech recognition can mishear names and technical terms; the user can correct them before retrieval.
78. **What if speech synthesis is unavailable?** The answer remains visible as text; browser playback must be verified on the user’s device.
79. **Why separate transcription and retrieval timings?** They have different failure modes and costs, so separate measurements reveal the bottleneck.
80. **Do mocked transcription tests prove live recognition?** No. A real authenticated call and actual recorded audio are needed.

### Systems engineering

81. **How did NASA guidance influence development?** We use requirements, traceability, verification, validation, risk records and explicit design decisions.
82. **What is verification?** Checking whether a component meets its specified requirement, such as a test confirming duplicate rejection.
83. **What is validation?** Checking whether the complete system meets real user needs in realistic use.
84. **Why record requirements?** They make intended behavior and acceptance criteria explicit before making performance claims.
85. **What is traceability?** Connecting a stakeholder need to a requirement, implementation and verification evidence.
86. **What is a design trade-off?** A decision that balances competing objectives, such as memory, speed and retrieval quality.
87. **Why keep a risk register?** It records uncertain failure modes, impact and mitigation so they are not mistaken for solved problems.
88. **What is configuration management?** Tracking versions of code, data and configuration so results can be reproduced.
89. **Is this NASA-certified?** No. NASA material is a public demonstration corpus and a source of engineering guidance.
90. **Why preserve baseline measurements?** They provide context for comparison, provided dataset, hardware and methodology differences are disclosed.

### Scalability and product

91. **Why use one local process?** It reduces operational overhead and avoids loading multiple embedding models on an 8 GB laptop.
92. **What measured memory can you cite?** The earlier embedding build peaked at 406.1 MiB process RSS; it is not total system memory.
93. **How many vectors were built?** The previous verified build produced 921 vectors with 384 dimensions.
94. **What limits JSON storage?** Reading and rewriting a full snapshot grows with corpus size and is unsuitable for high concurrent write rates.
95. **How would you scale vector search?** Benchmark first, then consider an ANN index or vector database with versioned embeddings and access controls.
96. **How would you isolate tenants?** Authenticate requests and enforce tenant and document permissions at ingestion and retrieval, including caches.
97. **What does read-only mode guarantee?** It disables UI ingestion and deletion; it is not authentication and does not make exposed data private.
98. **How would you reduce model memory?** Keep batch size small, lazy-load the model, share one instance and measure peak RSS before further changes.
99. **Why track model versions?** An index built by a different embedding model may have incompatible vector semantics even when dimensions match.
100. **What is still missing for production?** Authentication, isolation, robust transactional storage, monitoring, independently validated evaluation and security review.

## Difficult follow-ups

- How would incomplete page labels change reported recall?
- How would you prove a model answer is supported by its citation?
- How would you avoid stale vectors after an interrupted update or model change?
- What evidence would justify replacing exact search with ANN?
- How would you prevent prompt injection from becoming a cross-tenant data leak?
- What would you measure before claiming that hybrid search improved results?


Original reference: [Interview guide](../docs/INTERVIEW_GUIDE.md).
