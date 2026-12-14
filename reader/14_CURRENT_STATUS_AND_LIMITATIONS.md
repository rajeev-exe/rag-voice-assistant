# Current status and limitations

| Status | Feature and evidence |
|---|---|
| Implemented | Browser upload in an isolated store, local embedding, hybrid search, authorized generation, evidence-only excerpts, full chunks, cosine display, answer export and allowlisted Reader. Chromium verified a NASA answer and Reader navigation. |
| Implemented | Both configured generation providers completed synthetic probes. A mocked rate-limit test exercises failover. See the evaluation chapter for the separate conflict and injection cases. |
| Partial | Local WebRTC, faster-whisper tiny.en, partial/final text and input waveform ran with a file-backed Chromium microphone. Errors in recognition require transcript review. |
| Partial | Loading and measured progress, chunk sampling, explorer, histogram, source comparison, retrieval journey timings and PCA map are available. Source comparison still requires a human to interpret disagreement. |
| Unverified | Physical microphone, local installed speech voice, automatic interruption during playback, mobile-device accessibility and match thresholds on a second corpus. |
| Missing | Continuous voice conversation, automatic playback, general contradiction resolution and the three resort evaluation fixtures. |

The managed snapshot has one NASA handbook, 734 chunks and a 734 × 384 matrix. Its earlier rebuild took 99.3 seconds with 478.4 MiB process peak RSS. The separate 897-chunk NASA ingestion run used different settings. Neither benchmark establishes overall answer quality. See [resume checkpoints](../PROGRESS.md) and [ranked weak cases](11_AI_EVALUATION_AND_TESTING.md).
