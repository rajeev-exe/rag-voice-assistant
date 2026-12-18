# API reference

See [API_MAP.md](../API_MAP.md) for route shapes. First GET /api/health creates the session cookie. Upload is multipart file+profile to POST /api/documents/stream with Accept: text/event-stream. Chat is POST /api/chat/stream with text, conversation, scope, general, voice and optional turn_id. The non-streaming /api/chat route remains available for consecutive API tests.

SSE events include context_selected, gen_token, gen_done, refusal and clarify. Final events include the actual assistant message and trace for overlays. The event name gen_token is retained for compatibility; the new UI receives validated final text, not simulated typing. Existing NDJSON consumers still work through Accept negotiation.

GET /api/conversations and /api/conversations/{id} return authorized workspace history. GET /api/chunks?document=... returns searchable chunks and measured embedded flags. Reader and evaluation use /api/reader and /api/evaluation. An absent evaluation result is shown as unavailable, not zero quality.

Repeated turn_id within a conversation reuses the stored final message within a bounded 64-turn cache. This is runtime idempotency, not a durable distributed delivery guarantee.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
