# Pipeline 01: Knowledge Studio

Follow file validation, extraction, chunks and index persistence.

```mermaid
flowchart LR
 A[Document] --> B[Extract pages] --> C[Chunk words] --> D[Persist snapshot] --> E[Embed locally] --> F[Search index]
```

Purpose: convert files into evidence. Input: PDF/TXT/MD bytes and profile. Output: chunks with document ID, filename and physical page, plus optional vectors. `Store.add` validates and hashes bytes, then `ingest` extracts pages and `chunk_text` creates overlapping word windows. `Store.build_vectors` runs BGE through FastEmbed. Scanned pages may contain no text; tables may extract poorly. Verify a page and chunk against the PDF, rebuild vectors if needed, and reopen the application. Question: why can extraction succeed while the text is wrong?

Read the existing detailed reference: [Pipeline 01: Knowledge Studio](../docs/HOW_RAG_BRIDGE_WORKS.md). Relevant code: `axiom/core.py, axiom/store.py`.

**Practical exercise:** Upload a non-confidential small text file and inspect its chunks.

**Interview question:** Why overlap windows and store physical page numbers?

| Stage and code | Input → output and example | Failure and verification | Interview prompt |
|---|---|---|---|
| Check identity, axiom/store.py Store.add | Bytes → SHA-256 ID. The same NASA file retains its ID after renaming. | Re-submit the exact file and inspect duplicate rejection. | Why hash bytes instead of the filename? |
| Extract, axiom/core.py ingest | PDF bytes → text per physical page using pypdf. | Compare a diagram or table with the PDF. A nonempty page can still read out of order. | What does page provenance preserve? |
| Split, axiom/core.py chunk_text | Page words → Medium windows of 220 with 35 shared words. | Inspect adjacent chunks on one page in Observatory. Boundaries may interrupt sentences. | What changes when overlap doubles? |
| Persist, axiom/store.py Store._commit | Document metadata and chunks → one replacement JSON snapshot. | Run the interrupted-write regression and reopen the store. | Why update the two collections together? |
| Embed, axiom/core.py Dense | Chunk text → normalized 384-dimensional vectors. | Confirm the real batch counts and index dimensions. A model download can fail while lexical search works. | Why invalidate old vectors? |
