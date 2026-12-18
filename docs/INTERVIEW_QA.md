# Interview Q&A — RAG Bridge

Answer in your own words. Each answer is short on purpose. Only claim what you actually built and tested.

## A. Project basics
1. **What is RAG Bridge?** A voice-first assistant that answers questions from uploaded documents, with citations. Retrieval finds the right passages; the LLM writes the answer from them only.
2. **Why RAG and not fine-tuning?** RAG gives the model knowledge from documents that change; fine-tuning changes behaviour and style. RAG is cheaper to update and can cite sources.
3. **Why not just paste the whole document into the prompt?** Cost, latency and "lost in the middle". For a tiny document it is fine; for a 297-page handbook RAG sends only what matters.
4. **Tech stack?** FastAPI backend, React + Vite + TypeScript frontend, FastEmbed BGE-small (384-d) embeddings, BM25 + dense retrieval, Groq/Gemini/OpenRouter for generation, Whisper/browser speech for voice.
5. **What runs on your 8 GB laptop?** Local embeddings and retrieval, the UI, optional local speech. Generation uses free hosted APIs, so memory stays low.

## B. Retrieval
6. **Why hybrid search?** Dense understands meaning but misses exact terms (names, codes). BM25 nails exact words. Together they cover both.
7. **What is RRF and why use it?** Reciprocal Rank Fusion merges ranked lists using ranks, not raw scores, so BM25 and cosine scales don't need calibrating.
8. **What does a reranker add?** A cross-encoder re-scores the top candidates more accurately, at higher cost. Mine is optional and lazy loaded.
9. **How do you chunk?** By structure: headings, then paragraphs, then sentences if too long; 200–400 tokens with 10–15% overlap; never cut bullets or rows.
10. **What is parent–child retrieval?** Search small chunks for precision, then give the LLM the larger parent section for context.
11. **Chunk size trade-off?** Small is precise but loses context; large keeps context but adds noise.
12. **Why batch embeddings and cache by hash?** Batching is faster; caching makes re-uploads free.
13. **What does the router do?** Picks a strategy per question: exact name, definition, summary, comparison, follow-up or ambiguous.
14. **How do you handle follow-ups like "his projects"?** Conversational query rewriting with bounded history turns it into a standalone query.
15. **What is corrective retrieval?** If evidence is weak, rewrite the query once and retry before refusing.

## C. Answer quality and safety
16. **How do you reduce hallucination?** Answer only from retrieved context, require citations, validate them, and refuse or clarify when evidence is missing.
17. **Why not refuse below a similarity threshold?** BM25, cosine and RRF scores aren't comparable; a low score doesn't prove the answer is absent. I check coverage and retry instead.
18. **How do you stop prompt injection from documents?** Treat retrieved text as untrusted data inside delimiters, never as instructions, and validate outputs.
19. **How do you prevent one user seeing another's data?** Session isolation enforced at the retrieval layer, not by asking the LLM nicely.
20. **How do you measure quality?** A golden set with Recall@k, MRR, citation validity, false-refusal and correct-refusal rates; retrieval and generation scored separately.
21. **How do you debug a wrong answer?** Check whether the right chunk was retrieved. If not, it's retrieval (parsing, chunking, embeddings). If yes, it's generation (prompt, ordering, model).

## D. Lessons learned (your best stories)
22. **A limitation you found?** It worked well on a 297-page handbook but was weaker on short entity-focused documents like a resume. Related facts sit in different chunks and rigid sufficiency checks rejected valid context. That led me to adaptive retrieval and entity-aware handling.
23. **Another?** Raw chunk dumps made answers hard to read: table-of-contents lines polluted retrieval. Fix: filter front matter at chunk time and have the LLM synthesize.
24. **A performance finding?** Profiling showed model load and embedding dominated ingestion, not chunking. I cached the model and batched embeddings instead of guessing.

## E. Voice
25. **How does live transcription work?** Audio streams to a speech-to-text path that returns interim text, then a final transcript. Stale events are dropped using turn ids.
26. **English transcript came out in Hindi — why?** Automatic language detection. I lock the language to English and block non-English transcripts from reaching RAG.
27. **Silence auto-send?** When speech stops, a 5-second timer starts; any new speech resets it; at zero the question is sent.

## F. Frontend
28. **Why one page?** Keeps the experience continuous: voice, text transformation and answers in one stage.
29. **Are the animations real?** They are driven by real backend events (chunk created, embedding batch). The orb reacts to mic level. Anything decorative is marked as decorative.
30. **How is the UI decoupled from the backend?** A small event contract and one adapter file; a mock mode lets me develop without the server.

## G. Scale and design
31. **How would you scale to 100M documents?** ANN index (HNSW), quantization, shorter vectors, metadata pre-filtering and semantic caching.
32. **When is plain RAG not enough?** Aggregations (use SQL), relationship-heavy questions (GraphRAG), and multi-step tasks (agentic RAG).
33. **Is Ollama required?** No. RAG needs any LLM; hosted free APIs already work. Ollama is an optional local model for privacy, offline use and rate-limit relief.
34. **What would you improve next?** Weighted RRF, adaptive document-aware routing, uploaded-document comparison, semantic cache, and independent answer grading.

## H. Questions to ask them
- How do you evaluate RAG quality in production?
- How do you handle document updates and access control?

## One-minute pitch
"I built RAG Bridge, a voice-first document assistant. It parses and chunks documents by structure, embeds them locally, and retrieves with BM25 plus dense search fused by RRF. Answers are written by an LLM only from retrieved passages, with citations and an evidence policy that refuses or asks for clarification instead of guessing. I measured it on a 297-page NASA handbook and found it was weaker on short resumes, which taught me to make retrieval adaptive."
