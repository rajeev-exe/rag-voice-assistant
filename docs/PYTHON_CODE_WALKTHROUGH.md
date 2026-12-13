# Code walkthrough

`Chunk` is an immutable dataclass with an ID, source, physical page and text. `ingest` hashes file bytes with SHA-256, extracts each PDF page or reads UTF-8 text, and yields overlapping chunks as a list. Work and memory grow with input size. `chunk_text` validates overlap then advances by size minus overlap.

`BM25` stores token frequency Counters and document frequencies; its search scans the corpus and ranks matching chunks. `Dense` loads a FastEmbed ONNX model lazily, normalizes float32 vectors and ranks using NumPy matrix multiplication. `fuse` combines ranks, not raw scores, by summing 1/(60+rank). `Retriever` exposes three modes.

`Store` validates extensions and size, hashes content for duplicate detection, uses a Linux file lock for writers and writes JSON with atomic file replacements. It invalidates vectors on changes. Two replacement files are not a single transaction. `generate` sends a bounded number of selected chunks to a configured provider and checks whether citation IDs exist; this is not an entailment check. `app.py` handles interface input and calls these services. `run.py` starts one Streamlit process or diagnostics/evaluation. Avoid using this code for confidential multi-user deployment without access controls.
