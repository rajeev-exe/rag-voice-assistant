# Scaling projections

Local verification covers exact cosine and BM25 on the supplied fixtures. The following capacities are design projections. At 384 float32 coordinates, raw vectors alone require 1,536 bytes per chunk, before index, metadata, replicas or allocator overhead.

| Scale | Raw vector bytes | Proposed change and verification |
|---|---:|---|
| 1 million | 1.536 GB | Partition by authorized workspace, move lexical search to an inverted index, measure exact recall and P95 as a baseline. Benchmark a persistent vector backend before migration. |
| 10 million | 15.36 GB | Evaluate HNSW approximate nearest-neighbor search. Compare graph construction cost, search breadth, memory and recall against exact results on a labelled sample. Scalar quantization reduces coordinate precision and memory. |
| 100 million | 153.6 GB | Shard by ownership and workload, replicate for availability, merge shard candidates and test updates under failure. Evaluate binary quantization with full-vector rescoring. |

Authorization filters must narrow the candidate population before scoring. A Qdrant adapter would implement the local vector-store protocol and enforce owner, workspace, corpus version and document filters on each operation. No Qdrant deployment has been tested. Matryoshka truncation requires a model trained for nested dimensions. The BGE-small implementation retains its full dimension.

Exact-answer reuse is limited to identical scoped requests. Semantic caching would need equivalence tests for negation, identifiers, numbers and conversational references. Replication and sharding increase operational costs and complicate deletion and invalidation.
