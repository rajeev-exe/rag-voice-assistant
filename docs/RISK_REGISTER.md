# Risk register

| Risk | Impact | Current mitigation / limitation |
|---|---|---|
| Prompt injection or unsupported claims | Misleading answer | Evidence treated as untrusted in prompt; citation ID validation cannot verify claims. |
| Private data sent externally | Disclosure | Evidence-only default; hosted request and voice transcription require explicit action. |
| Concurrent interruption during multi-file index update | Inconsistent local store | Writer lock and atomic individual file replacements; two-file update is not transactional. Back up and rebuild on inconsistency. |
| PDF tables, figures, image-only text | Missing or malformed evidence | Warning; no OCR or layout understanding. |
| Public deployment | Unauthorized access or data exposure | No authentication; read-only mode does not provide privacy. Never deploy private data publicly. |
| Models or free quotas change | Service unavailable or cost | Explicit provider selection; inspect account plan, no billing enabled by application; fallback to local evidence. |
| Model download or RAM | Slow or failed indexing | CPU and batch size 8; model build is optional. Resource limits not yet enforced. |

Update: metadata and chunks now commit as one snapshot, so the former two-file update risk is reduced for new writes. Filesystem power loss, cache races, model-version changes and concurrent readers still need deeper testing. Legacy metadata and chunks remain a fallback until the first corpus update.
