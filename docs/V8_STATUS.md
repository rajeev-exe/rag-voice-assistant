# V8 implementation evidence

Baseline branch: v7-ui-cleanup; work branch: v8-stage-ui. No remote push.
Baseline production: index-B8m2ZqTz.js, initial JS 133.10 KB gzip; Reader lazy 0.82 KB gzip.
TypeScript and production build passed. Python suite pending completion.

Decision log: preserve the existing NDJSON upload/chat transport and voice WebSocket; no router exists to remove. Keep batch size 8 (EX/AGENTS precedence over CK-014). Approximate word counts must not be called tokenizer tokens. System font fallback until an appropriately licensed local font is available.

Phase A learning questions: How does cold model loading affect baseline comparisons? Which event fields are actually measured at source? How can an existing streaming transport be retained during a UI migration?
Baseline Chromium idle (isolated production, 1440×1000, 3 seconds): rAF 59.61 fps, 1 long task / max 58 ms, FCP 176 ms, 48 DOM nodes, JS heap 3,275,322 bytes. This measures page rAF cadence, not orb draw CPU or resume/NASA upload.
Phase A: 85 Python tests passed, 8 subtests, one Starlette deprecation warning (2.31 s). Sandbox socket restrictions required running the suite and browser measurement with the approved command permissions.

Phase B implemented: root Stage, named CSS grid, token themes, safe immediate shell, reducer, upload rAF batching, retained in-place drawers and skip link. Partial: existing orchestrator still exceeds 300 lines; event bus is not yet the sole source; no new socket was added because upload/chat use NDJSON. Illegal transitions preserve state; Observatory logging pending. FLIP and complete slice subscriptions pending.
Learning questions: Why must hot streams avoid whole-Stage updates? What are the accessibility costs of modal drawers? When should a transport migration be avoided?

Phase C partial: Canvas 2D Fibonacci particle orb is integrated in the Voice overlay, reacts to the existing amplitude ref, and has reduced-motion/static handling plus geometry unit coverage. Full WebGL/adaptive density, analyser/VAD, playback, every OR state, and measured 60 fps remain unfinished.
