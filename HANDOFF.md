# RAG Bridge handoff

This is a partial implementation, not the complete acceptance target. See docs/REQUIREMENTS.md for traceability. Pending: transactional index state; reliable progress callbacks; document/category filters; full retrieval trace; answer evaluation and validated 20+ question set; TTS; real voice and generation tests; proper browser inspection; 100-question interview bank; production security; memory guard; complete UI metrics and monitoring; accessibility; deployment verification. Advanced multi-tenant features and FastAPI remain deferred.

Local source PDFs and generated knowledge are intentionally ignored by Git. Existing NASA and blueprint PDFs were ingested locally. Do not upload them or private data to a public service without checking rights and authorization.

## Verified in this session

- Python 3.14.10; 15 unit tests passed. Provider tests were mocked.
- Ingested NASA: 297 pages with extracted text, 897 chunks; blueprint: 10 pages, 23 chunks; IT policy: 1 page, 1 chunk. Total 3 documents, 308 pages with text, 921 chunks.
- CPU FastEmbed BAAI/bge-small-en-v1.5 built 921 × 384 vectors in 104.2 seconds, peak process RSS 406.1 MiB (includes model download/initialization; Linux `getrusage` maximum RSS). No application-wide peak measured.
- On the four-question existing NASA seed and three-document index: BM25 mean page recall@5 0.750, median 7.36 ms; dense 0.750, 13.11 ms; hybrid 0.750, 13.29 ms. Timing excludes model/index initialization. These labels were not independently verified in this session; sample is too small for meaningful comparison.
- Streamlit health endpoint returned HTTP 200; each of eight available pages loaded without an AppTest exception; an evidence-only query displayed five sources. Visual browser inspection was not performed.
- Groq generation and transcription have not been exercised with real credentials; speech synthesis is not implemented.

## Next steps

1. Replace two-file manifest/chunk updates with transactional storage; add crash recovery and concurrent reader tests. Track embedding model/version and fingerprint in vector metadata.
2. Add document filtering, reproducible metric output and manually verified held-out source labels; measure P95 only with adequate sample sizes.
3. Split UI/query/voice orchestration into testable shared services; implement bounded context, richer traces and speech playback.
4. Verify external calls with a user-configured free account, and run a real browser accessibility and usability review. Never transmit private documents without authorization.
5. Complete the interview bank and documentation; provide read-only deployment using explicitly distributable material only.
