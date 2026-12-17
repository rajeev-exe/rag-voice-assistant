import type { RagApi } from './events';

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

// Real, simple word-window chunking for text files; simulated numbers for other files.
function chunkText(t: string) {
  const w = t.split(/\s+/).filter(Boolean);
  const size = Math.max(70, Math.ceil(w.length / 110));
  const ov = Math.round(size * 0.14);
  const out: string[] = [];
  for (let i = 0; i < w.length; i += size - ov) {
    out.push(w.slice(i, i + size).join(' '));
    if (i + size >= w.length) break;
  }
  return { out, size, ov, words: w.length };
}

export function mockApi(): RagApi {
  let cancel = false;
  return {
    mode: 'mock',
    stop() { cancel = true; },
    async ingest(file, emit) {
      cancel = false;
      const isText = /\.(txt|md)$/i.test(file.name) || file.type.startsWith('text/');
      let chunks: string[] = [];
      let tokens = 312, overlap = 38, total = 48, pages = 12;
      if (isText) {
        const r = chunkText(await file.text());
        chunks = r.out; total = Math.max(1, chunks.length);
        pages = Math.max(1, Math.ceil(r.words / 350));
        tokens = Math.round(r.size * 1.3); overlap = r.ov;
      }
      const t0 = performance.now();
      emit({ type: 'ingest_start', name: file.name + (isText ? '  ·  real chunking' : '  ·  simulated'), pages, total });
      for (let p = 1; p <= pages && !cancel; p++) { emit({ type: 'extract_progress', done: p, total: pages }); await sleep(90); }
      for (let i = 0; i < total && !cancel; i++) {
        emit({ type: 'chunk_created', index: i, page: 1 + Math.floor((i * pages) / total), tokens, overlap: i ? overlap : 0, text: chunks[i] });
        await sleep(45);
      }
      for (let d = 8; d < total + 8 && !cancel; d += 8) { emit({ type: 'embedding_batch', done: Math.min(d, total), total }); await sleep(160); }
      for (let d = 1; d <= 4 && !cancel; d++) { emit({ type: 'index_progress', done: d, total: 4 }); await sleep(120); }
      if (!cancel) emit({ type: 'ingest_ready', ms: Math.round(performance.now() - t0) });
    },
    async ask(_q, h) {
      cancel = false;
      await sleep(1100);
      if (cancel) return;
      h.onRetrieved([3, 12, 25]);
      const words = 'This is a sample answer. In the real build it is written only from your retrieved chunks, with citations like these'.split(' ');
      for (const w of words) { if (cancel) return; h.onToken(w + ' '); await sleep(90); }
      h.onDone(['S1', 'S2']);
    },
  };
}
