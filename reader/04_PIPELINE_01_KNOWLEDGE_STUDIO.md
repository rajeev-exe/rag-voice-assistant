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
