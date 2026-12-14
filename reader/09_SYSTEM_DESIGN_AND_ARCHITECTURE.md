# System design and architecture

Understand local boundaries and scaling constraints.



Read the existing detailed reference: [System design and architecture](../docs/ARCHITECTURE.md). Relevant code: `app.py, axiom/store.py`.

**Practical exercise:** Sketch how a document and question move through the system.

**Interview question:** Which component would need replacement first for large collections?

```mermaid
flowchart TD
    PDF[PDF or text upload] --> P[Physical pages] --> W[Overlapping chunks] --> S[JSON snapshot]
    S --> B[BM25]
    S --> E[CPU BGE embedding] --> V[Normalized NumPy matrix]
    MIC[Local WebRTC microphone] --> T[CPU Whisper with VAD] --> Q[Review or type question]
    Q --> B
    Q --> V
    B --> F[Rank fusion]
    V --> F
    F --> R[Term reranker and excerpt filter]
    R --> G[Authorized provider]
    R --> X[Local evidence fallback]
    G --> C[Citation ID checks]
    C --> A[Answer and source viewer]
    X --> A
    A --> SP[Local browser voice on Play]
```

The blueprint proposed Chroma, Ollama and Piper. The active application uses a NumPy matrix with exact search, two hosted generation routes and browser speech synthesis. The older generation adapter includes Ollama, but the three-workspace router does not select it. Local microphone transcription now uses faster-whisper alongside the existing opt-in Groq recording path.
