# RAG Bridge — Frontend (single-stage UI)

Vite + React + TypeScript. One page, no routes.

## Run
    npm install
    npm run dev        # http://localhost:5173 (mock mode, no backend needed)
    npm run build      # outputs dist/

## Connect to the backend
All backend access lives in `src/api/live.ts` (endpoints + event mapping).
Set `VITE_API_MODE=live` in `.env`, then run the backend:
    .venv/bin/python run.py all --port 8501

## Structure
- `src/App.tsx`        markup of the Stage
- `src/engine.ts`      orb, telemetry, mic, silence timer, chunk constellation
- `src/api/events.ts`  the UI/backend contract (events the UI understands)
- `src/api/mock.ts`    simulated backend (real chunking for .txt/.md)
- `src/api/live.ts`    real backend adapter (edit endpoints/field names here)
- `src/styles.css`     all styling (tokens at the top)
