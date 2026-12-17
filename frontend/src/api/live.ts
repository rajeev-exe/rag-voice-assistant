import type { AskHandlers, IngestEvent, RagApi } from './events';

// ---- EDIT HERE to match the FastAPI backend (one place only) ----
const BASE = (import.meta.env.VITE_API_BASE as string) || '';
export const ENDPOINTS = {
  upload: `${BASE}/api/documents/stream`,                          // POST multipart file + profile -> SSE
  ingestEvents: (id: string) => `${BASE}/api/documents/${id}/events`, // JSON event log (optional replay)
  ask: `${BASE}/api/chat/stream`,                                   // POST { text, conversation, scope } -> SSE
};
// Backend event names below follow the V8 spec; adjust field names if yours differ.
function mapIngest(raw: any, state: { embedded: number }): IngestEvent | null {
  switch (raw.type) {
    case 'extract_page': return { type: 'extract_progress', done: raw.page, total: raw.pages_total };
    case 'chunk_created': return { type: 'chunk_created', index: raw.index ?? raw.chunk_index ?? 0, page: raw.page ?? 1, tokens: raw.token_count ?? 0, overlap: raw.overlap_prev_chars ?? 0, text: raw.text_preview ?? raw.text };
    case 'embedding_batch': state.embedded = raw.done ?? (state.embedded + (raw.chunk_ids?.length ?? 0)); return { type: 'embedding_batch', done: state.embedded, total: raw.total };
    case 'index_progress': return { type: 'index_progress', done: raw.done, total: raw.total };
    case 'ingest_ready': return { type: 'ingest_ready', ms: raw.total_ms ?? 0 };
    case 'ingest_error': return { type: 'ingest_error', message: raw.message_safe ?? 'Ingestion failed' };
    default: return null;
  }
}
function mapAsk(raw: any, h: AskHandlers) {
  switch (raw.type) {
    case 'context_selected': h.onRetrieved(raw.chunk_indexes ?? raw.chunk_ids ?? []); break;
    case 'gen_token': h.onToken(raw.text ?? ''); break;
    case 'gen_done': h.onDone((raw.citations ?? []).map((c: unknown, i: number) => (typeof c === 'string' ? c : `S${i + 1}`))); break;
    case 'refusal': case 'clarify': h.onNote(raw.message ?? raw.question ?? "I couldn't find that in your documents."); break;
  }
}
// -------------------------------------------------------------------

async function sse(url: string, init: RequestInit, on: (o: any) => void, signal: AbortSignal) {
  const r = await fetch(url, { ...init, signal });
  if (!r.ok || !r.body) throw new Error(String(r.status));
  const rd = r.body.getReader(), dec = new TextDecoder();
  let buf = '';
  for (;;) {
    const { done, value } = await rd.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i: number;
    while ((i = buf.indexOf('\n\n')) >= 0) {
      const blk = buf.slice(0, i); buf = buf.slice(i + 2);
      const d = blk.split('\n').filter((l) => l.startsWith('data:')).map((l) => l.slice(5).trim()).join('');
      if (d) { try { on(JSON.parse(d)); } catch { /* ignore malformed frame */ } }
    }
  }
}

export function liveApi(): RagApi {
  let ctl = new AbortController();
  const conversation = crypto.randomUUID();
  let scope = '';
  let ready: Promise<void> | undefined;
  const workspace = () => ready ??= fetch(`${BASE}/api/health`).then(r => {
    if (!r.ok) throw new Error(String(r.status));
  }).catch(e => { ready = undefined; throw e; });
  return {
    mode: 'live',
    stop() { ctl.abort(); },
    async ingest(file, emit) {
      ctl = new AbortController();
      emit({ type: 'ingest_start', name: file.name });
      try {
        await workspace();
        const fd = new FormData(); fd.append('file', file); fd.append('profile', 'High');
        const st = { embedded: 0 };
        await sse(ENDPOINTS.upload, { method: 'POST', body: fd, headers: { Accept: 'text/event-stream' } }, (raw) => { if (raw.type === 'ingest_ready') scope = raw.document_id ?? ''; const e = mapIngest(raw, st); if (e) emit(e); }, ctl.signal);
      } catch (e) {
        if ((e as Error).name !== 'AbortError') emit({ type: 'ingest_error', message: 'Could not reach the backend' });
      }
    },
    async ask(question, h) {
      ctl = new AbortController();
      try {
        await workspace();
        await sse(ENDPOINTS.ask, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' }, body: JSON.stringify({ text: question, conversation, scope }) }, (raw) => mapAsk(raw, h), ctl.signal);
      } catch (e) {
        if ((e as Error).name !== 'AbortError') h.onNote('Something went wrong. Please try again.');
      }
    },
  };
}
