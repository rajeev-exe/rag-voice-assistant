# Current status and limitations

| Status | Feature and evidence |
|---|---|
| Implemented | Browser upload in an isolated store, local embedding, hybrid search, authorized generation, evidence-only excerpts, full chunks, cosine display, answer export and allowlisted Reader. Chromium verified a NASA answer and Reader navigation. |
| Implemented | Both configured generation providers completed synthetic probes. A mocked rate-limit test exercises failover. See the evaluation chapter for the separate conflict and injection cases. |
| Partial | Local WebRTC, faster-whisper tiny.en, partial/final text and input waveform ran with a file-backed Chromium microphone. Errors in recognition require transcript review. |
| Partial | Loading and measured progress, chunk sampling, explorer, histogram, source comparison, retrieval journey timings and PCA map are available. Different numeric literals in otherwise identical statements are marked side by side. Other disagreements require human interpretation. |
| Unverified | Physical microphone, local installed speech voice, audible interruption during playback, mobile-device accessibility and match thresholds on a second corpus. |
| Missing | Continuous voice conversation, automatic playback, general contradiction resolution and the three resort evaluation fixtures. |

The managed snapshot has one NASA handbook, 734 chunks and a 734 × 384 matrix. Its earlier rebuild took 99.3 seconds with 478.4 MiB process peak RSS. The separate 897-chunk NASA ingestion run used different settings. Neither benchmark establishes overall answer quality. See [resume checkpoints](../PROGRESS.md) and [ranked weak cases](11_AI_EVALUATION_AND_TESTING.md).

In the latest isolated browser run the Medium profile produced 734 vectors in 126.6 seconds. The Streamlit server RSS high-water mark at ready was 540.1 MiB. The browser observed the extraction and embedding stages before ready, then displayed evidence for a NASA question. These numbers include a browser-driven server path and should be reported with that context.
