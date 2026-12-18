# Commercial roadmap and license review

Implemented: local ingestion/retrieval, source citations, configurable authorized providers, conversation operations and a read-only learning/evaluation surface. Experimental: heuristic coverage, optional cross-encoder, restricted table/graph grammars and local-generation adapter. Blocked/unverified: physical voice acceptance, independent answer grading and production security. Planned: authenticated roles, retention controls, durable jobs, deployment observability and reproducible dependency locking.

Primary sources checked during V9: [BGE-small model card](https://huggingface.co/BAAI/bge-small-en-v1.5) declares MIT; [FastEmbed license](https://github.com/qdrant/fastembed/blob/main/LICENSE) is Apache-2.0; [FastAPI license](https://github.com/fastapi/fastapi/blob/master/LICENSE) and [faster-whisper license](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE) are MIT. Preserve applicable notices and review the exact installed versions and transitive native libraries. The wrapper's license does not automatically cover every model, codec or redistributed binary. React/Vite/TypeScript and all Python dependencies still need a version-pinned distribution inventory. Uploaded PDFs and private resumes are not a distributable demo dataset.

No Ollama installation/model was found in this session; the existing optional adapter is gated and not downloaded or mandatory. Any future local model needs its own license and RAM validation. See ../OLLAMA.md. The project itself has no new commercial licensing grant from this work; establish ownership and a project license before distribution.

Free-tier hosted APIs are not guaranteed to provide unlimited free commercial operation. Validate provider terms, data handling, availability, quotas and pricing before offering a service. No billing was enabled. Do not market production readiness based on a passing local test suite.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
