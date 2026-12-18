# Live API mapping

All routes are in `axiom/platform_api.py`. Same-origin requests only. First GET `/api/health` creates an HttpOnly `rag_session` cookie; subsequent requests require it. Workspaces and history are temporary and removed on backend shutdown. The launcher serves `frontend/dist` at `/` on loopback port 8501.

| Operation | Method and route | Request | Response |
|---|---|---|---|
| Upload | POST `/api/documents` | multipart `file`, `profile` (Low, Medium, High, High Precision) | completed document metadata |
| Live upload | POST `/api/documents/stream` | same multipart; `Accept: text/event-stream` | SSE JSON `type`: extract_page(page,pages_total), chunk_created(index,page,token_count,overlap_prev_chars,text_preview), embedding_batch(done,total), index_progress(done,total), ingest_ready(total_ms), ingest_error(message_safe) |
| Legacy upload stream | same | default Accept | NDJSON `stage`: uploaded, validating, cleaning, extraction, detecting_sections, chunking, chunk_created, embedding, indexed, warning, indexing_bm25, indexing_dense, ready(document), error(message) |
| Event log | GET `/api/documents/{document_id}/events` | document digest | JSON `{document_id,events:[stage events]}`; completed log, not a live stream |
| Chat | POST `/api/chat` | JSON `{text,conversation,scope?:documentID,voice?:boolean,general?:boolean,turn_id?:string}` | user and assistant messages; assistant has text, sources, trace, contract |
| Chat stream | POST `/api/chat/stream` | same JSON; `Accept: text/event-stream` | context_selected(chunk_indexes), gen_token(text), gen_done(citations,answer); or refusal/clarify(message,answer). answer includes the actual sources and trace |
| Legacy chat stream | same | default Accept | NDJSON stage/delta events followed by `{messages:[...]}` |
| Recorded STT | POST `/api/voice/recording` | multipart file | `{text}`; disabled unless provider authorization flags and credentials permit |
| Live STT | WebSocket `/api/voice/live` | authenticated same-origin; binary PCM16 mono 16kHz frames, text `end` | ready, transcript/interim events from configured provider, error, turn |

The stage uses English browser SpeechRecognition and browser speech synthesis. A separately labelled recorded fallback calls the existing recorded STT route and requires review before sending. General AI is opt-in; persona remains local. Conversation operations read server-owned history, not client-supplied previous answers. Turn IDs provide bounded runtime idempotency. GET conversation/history, chunk, Reader and evaluation routes power compact overlays.

Decision: preserve existing NDJSON consumers through Accept negotiation. SSE answers publish validated final text in one gen_token frame because this UI cannot retract invalid provisional tokens. No simulated server timing. Chunk indexes are zero-based within the upload; context indexes refer to the currently uploaded document scope; the adapter keeps its document ID from ingest_ready.

Learning questions: Why must workspace initialization precede uploads? How can provisional tokens be retracted after citation rejection? How should upload-local chunk indexes map to a multi-document corpus?
