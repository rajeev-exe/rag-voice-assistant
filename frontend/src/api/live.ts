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
export const liveContext = { conversation: crypto.randomUUID() as string, scope: '', general: false, voice: false };
export async function apiRead(path: string) {
  await fetch(`${BASE}/api/health`);
  const r = await fetch(`${BASE}${path}`);
  if (!r.ok) throw new Error(`Request failed (${r.status})`);
  return r.json();
}
function mapAsk(raw: any, h: AskHandlers) {
  if (raw.answer) window.dispatchEvent(new CustomEvent('rag:answer', { detail: raw.answer }));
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
        await sse(ENDPOINTS.upload, { method: 'POST', body: fd, headers: { Accept: 'text/event-stream' } }, (raw) => { if (raw.type === 'ingest_ready') { liveContext.scope = raw.document_id ?? ''; if (typeof raw.vectors === 'number') emit({ type: 'embedding_batch', done: raw.vectors, total: raw.vectors }); if (raw.embedding_available === false) window.dispatchEvent(new CustomEvent('rag:notice', { detail: 'Embeddings unavailable. This document uses lexical retrieval.' })); } const e = mapIngest(raw, st); if (e) emit(e); }, ctl.signal);
      } catch (e) {
        if ((e as Error).name !== 'AbortError') emit({ type: 'ingest_error', message: 'Could not reach the backend' });
      }
    },
    async ask(question, h) {
      ctl = new AbortController();
      try {
        await workspace();
        await sse(ENDPOINTS.ask, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' }, body: JSON.stringify({ text: question, ...liveContext, turn_id: crypto.randomUUID() }) }, (raw) => mapAsk(raw, h), ctl.signal);
      } catch (e) {
        if ((e as Error).name !== 'AbortError') h.onNote('Something went wrong. Please try again.');
      }
    },
  };
}

export async function transcribeRecording(blob: Blob): Promise<string> {
  await apiRead('/api/health');
  const fd = new FormData(); fd.append('file', blob, 'recording.webm');
  const r = await fetch(`${BASE}/api/voice/recording`, { method: 'POST', body: fd });
  if (!r.ok) throw new Error(r.status === 403 ? 'Recorded transcription is disabled in provider settings.' : 'Recorded transcription failed. You can type instead.');
  return (await r.json()).text;
}
