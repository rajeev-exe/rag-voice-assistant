# System architecture

```mermaid
flowchart LR
 UI[React stage: text and voice] --> API[FastAPI + session cookie]
 API --> State[Temporary workspace and conversation history]
 API --> Intent[Deterministic intent router]
 Intent --> Conversation[Authorized conversation operations]
 Intent --> Search[BM25 + optional CPU BGE + RRF]
 Search --> Context[Coverage, balanced subjects, bounded parent context]
 Context --> Provider[Authorized generation]
 Provider --> Check[Citation and support checks]
 Check --> SSE[Validated final answer SSE]
 SSE --> UI
 UI --> STT[Browser recognition or labelled recorded STT]
```

`axiom/workspaces.py:workspace` resolves the server-created cookie. `axiom/platform_api.py:chat_events` serializes workspace turns and deduplicates bounded turn IDs. `axiom/intelligence.py:intelligence` coordinates routing, retrieval and generation. State survives page refresh within the backend runtime, not backend restart. This is a loopback, single-user design with separate capability-cookie workspaces; no authenticated enterprise tenant isolation is claimed.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
