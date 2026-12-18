# Frontend implementation

App.tsx preserves the stage markup. engine.ts manages measured telemetry, composer, microphone lifecycle and speech controls. It remains an imperative adapter with ts-nocheck; removing that inherited escape hatch is planned. Tools.tsx provides compact native-dialog overlays, using existing backend routes for history, chunks, Reader and stored evaluation results. Observatory receives the actual final trace, including original, normalized, rewritten question, rankings, context, provider, latency and diagnosis.

The answer panel has bounded vertical scrolling, a comfortable reading width and left-aligned paragraphs. markdown.ts builds text nodes, bullets, bold, code blocks, overflow tables and citation buttons without injecting raw HTML. This is a limited Markdown subset, not a full CommonMark implementation. The panel follows the bottom only while the reader is near it. Citation buttons open actual source passages. Keyboard focus, modal escape and reduced-motion CSS are supported.

The Text mode button reveals a labelled textarea and focuses it. Enter sends; Shift+Enter edits a multiline question. The visible Send control rejects empty/busy submissions. Text and voice share the same context and API. General AI is explicitly enabled in Settings; document-grounded behavior remains primary.

No incremental accepted-token streaming is claimed: SSE transports validated final answer text. The UI labels this behavior. Real page, chunk, embedding and ready events drive counters; embeddings may be fewer than extracted chunks because navigation content is excluded.

Learning questions: What evidence verifies this behavior? Which failure could invalidate the claim? What would change at commercial scale?
