# Code walkthrough

`Chunk` is an immutable dataclass with an ID, source, physical page and text. `ingest` hashes file bytes with SHA-256, extracts each PDF page or reads UTF-8 text, and yields overlapping chunks as a list. Work and memory grow with input size. `chunk_text` validates overlap then advances by size minus overlap.

`BM25` stores token frequency Counters and document frequencies; its search scans the corpus and ranks matching chunks. `Dense` loads a FastEmbed ONNX model lazily, normalizes float32 vectors and ranks using NumPy matrix multiplication. `fuse` combines ranks, not raw scores, by summing 1/(60+rank). `Retriever` exposes three modes.

`Store` validates extensions and size, hashes content for duplicate detection, uses a Linux file lock for writers and atomically replaces one JSON corpus snapshot. It invalidates vectors on changes. `generate` sends a bounded number of selected chunks to a configured provider and checks whether citation IDs exist; this is not an entailment check. `app.py` handles interface input and calls these services. `run.py` starts one Streamlit process or diagnostics/evaluation. Avoid using this code for confidential multi-user deployment without access controls.

## Current snapshot and scope changes

`Store.snapshot()` reads document metadata and chunks together. It imports the prior two JSON files when no snapshot exists. `_commit` writes and fsyncs a temporary JSON file, then replaces the snapshot in one filesystem operation. `add` and `remove` invalidate vectors under a single-writer file lock before changing the snapshot. Failure before replace leaves the prior snapshot readable, though vectors may need rebuilding. This is not a complete multi-user or power-loss durability guarantee.

`Retriever.search(..., document_ids=...)` restricts the candidate rankings to the selected document hash prefixes before taking the final top results; BM25 IDF remains computed over the entire corpus. `eval.compare.evaluate` finds the first result matching a labelled source and physical page, then reports page hit at K, truncated MRR and median retrieval time. `voice.transcribe_audio` submits only explicitly chosen audio to Groq; `speech_controls` escapes text for the embedded browser speech controls. Browser behavior has not been validated here.
