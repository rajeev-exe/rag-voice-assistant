// @ts-nocheck — imperative stage engine ported from the approved prototype.
// All data comes through the RagApi events; nothing here talks to a backend directly.
import type { RagApi, IngestEvent } from './api/events';
import { markdown } from './markdown';
import { liveContext, transcribeRecording } from './api/live';

export function mountStage(root: HTMLElement, api: RagApi): () => void {
  const $ = (s: string) => root.querySelector(s) as HTMLElement;
  const offs: (() => void)[] = [];
  const on = (t: any, e: string, f: any) => { t.addEventListener(e, f); offs.push(() => t.removeEventListener(e, f)); };
  const timers = new Set<any>();
  const later = (f: () => void, ms: number) => { const t = setTimeout(() => { timers.delete(t); f(); }, ms); timers.add(t); return t; };
  const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));

  /* ---------- orb ---------- */
  const cv = $('#orb') as HTMLCanvasElement, cx = cv.getContext('2d')!;
  const N = 1500, P: number[][] = [];
  for (let i = 0; i < N; i++) { const y = 1 - 2 * (i + .5) / N, r = Math.sqrt(1 - y * y), t = i * 2.399963; P.push([Math.cos(t) * r, y, Math.sin(t) * r]); }
  let W = 0, H = 0, dpr = 1, ang = 0, amp = 0, scale = 1, raf = 0, alive = true;
  const size = () => { dpr = Math.min(devicePixelRatio || 1, 2); W = innerWidth; H = innerHeight; cv.width = W * dpr; cv.height = H * dpr; };
  on(window, 'resize', size); size();

  const labels = { idle: 'Idle', listening: 'Listening', ingesting: 'Ingesting', searching: 'Searching documents', speaking: 'Speaking' };
  let state = 'idle';
  let busy = false, requestEpoch = 0, lastAnswer = '', speaking = false;
  const panel = $('#answer-panel'); let followBottom = true;
  on(panel, 'scroll', () => { followBottom = panel.scrollHeight - panel.scrollTop - panel.clientHeight < 48; });
  const scrollAnswer = () => { if (followBottom) panel.scrollTo({ top: panel.scrollHeight, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); };
  const composer = $('#composer');
  const showComposer = () => { root.classList.add('composer-open'); composer.hidden = false; $('#text-mode').setAttribute('aria-expanded','true'); ($('#kb') as HTMLTextAreaElement).focus(); };
  $('#text-mode').onclick = showComposer;
  const notice = (text: string) => { $('#notice').textContent = text; later(() => { $('#notice').textContent = ''; }, 5000); };
  const setState = (s: string) => { state = s; $('#state').textContent = labels[s]; };
  $('#proto').textContent = api.mode === 'mock' ? 'MOCK MODE · SIMULATED BACKEND' : '';

  /* ---------- telemetry state (event sourced) ---------- */
  const S = { pages: 0, pagesT: 0, chunks: 0, tot: 0, emb: 0, idx: 0, ms: 0, tok: 0, tokSum: 0, ov: 0, done: false, t0: 0 };
  const CH: Record<number, string> = {}, META: Record<number, any> = {};
  let doc = false, retr: number[] = [], ripple = 0, lastFile: File | null = null;
  let micOn = false, buffer = '', last = 0, SIL = 5, snd = true, mt: any = null, rec: any = null;
  const kb = $('#kb') as HTMLTextAreaElement;
  let audioStream: MediaStream | null = null, audioContext: AudioContext | null = null, analyser: AnalyserNode | null = null, audioData: Uint8Array | null = null, micLevel = 0;
  let recorder: MediaRecorder | null = null;
  async function meter() {
    const epoch = requestEpoch;
    audioStream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
    if (epoch !== requestEpoch) { audioStream.getTracks().forEach(t => t.stop()); audioStream = null; return; }
    audioContext = new AudioContext(); analyser = audioContext.createAnalyser(); analyser.fftSize = 512;
    audioContext.createMediaStreamSource(audioStream).connect(analyser); audioData = new Uint8Array(analyser.fftSize);
  }
  function releaseAudio() { audioStream?.getTracks().forEach(t => t.stop()); audioStream = null; analyser = null; audioData = null; micLevel = 0; void audioContext?.close(); audioContext = null; }
  const cache = new Map<string, string>();
  const put = (id: string, v: string) => { if (cache.get(id) !== v) { cache.set(id, v); $(id).textContent = v; } };
  const bar = (id: string, p: number) => $(id).style.setProperty('--p', String(clamp(p)));

  function addRow(ev: any) {
    META[ev.index] = ev;
    const d = document.createElement('div');
    d.dataset.n = String(ev.index);
    d.innerHTML = '<span>c-' + String(ev.index + 1).padStart(3, '0') + ' · p' + ev.page + '</span><span>↔ ' + (ev.overlap || 0) + '</span>';
    d.onclick = () => inspect(ev.index); d.tabIndex = 0; d.setAttribute('role', 'button'); d.setAttribute('aria-label', `Inspect chunk ${ev.index + 1}`); d.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); inspect(ev.index); } };
    const s = $('#stream'); s.prepend(d); while (s.children.length > 7) s.lastChild!.remove();
  }
  function inspect(i: number) {
    const c = $('#card'); c.innerHTML = '';
    const b = document.createElement('b'); const m = META[i] || {};
    b.textContent = 'c-' + String(i + 1).padStart(3, '0') + ' · page ' + (m.page ?? '?') + ' · ' + (m.tokens ?? '?') + ' tokens';
    const t = document.createElement('div');
    t.textContent = CH[i] || 'The backend did not send text for this chunk.';
    c.append(b, t); c.classList.add('on');
  }
  function handle(ev: IngestEvent) {
    switch (ev.type) {
      case 'ingest_start':
        Object.assign(S, { pages: 0, pagesT: ev.pages || 0, chunks: 0, tot: ev.total || 0, emb: 0, idx: 0, ms: 0, tok: 0, tokSum: 0, ov: 0, done: false, t0: performance.now() });
        for (const key of Object.keys(CH)) delete CH[key]; for (const key of Object.keys(META)) delete META[key];
        doc = true; retr = []; ripple = 0; setState('ingesting');
        $('#empty').style.opacity = '0'; $('#tele').classList.add('on'); $('#card').classList.remove('on');
        $('#file').textContent = ev.name; $('#stream').innerHTML = ''; break;
      case 'extract_progress': S.pages = ev.done; if (ev.total) S.pagesT = ev.total; break;
      case 'chunk_created':
        S.chunks = Math.max(S.chunks, ev.index + 1); S.tokSum += ev.tokens; S.tok = Math.round(S.tokSum / S.chunks);
        if (ev.overlap) S.ov++; if (ev.text) CH[ev.index] = ev.text; addRow(ev); break;
      case 'embedding_batch': S.emb = Math.min(ev.done, Math.max(S.tot, S.chunks)); if (ev.total) S.tot = ev.total; break;
      case 'index_progress': S.idx = ev.total ? ev.done / ev.total : 0; break;
      case 'ingest_ready': S.done = true; S.ms = ev.ms || S.ms; S.idx = 1; ripple = performance.now(); if (!micOn) setState('idle'); break;
      case 'ingest_error': S.done = true; $('#file').textContent = 'Error: ' + ev.message; setState('idle'); break;
    }
  }
  function paint(now: number) {
    if (!doc) return;
    if (!S.done) S.ms = Math.round(now - S.t0);
    const tot = Math.max(S.tot, S.chunks, 1);
    put('#nPages', String(S.pages)); put('#nChunks', String(S.chunks)); put('#nOver', String(S.ov));
    put('#nVec', String(S.emb)); put('#nTok', String(S.tok)); put('#nMs', String(S.ms));
    bar('#bX', S.pagesT ? S.pages / S.pagesT : S.chunks ? 1 : 0); bar('#bC', S.chunks / tot); bar('#bE', S.emb / tot); bar('#bI', S.idx);
  }
  async function startIngest(f: File) {
    lastFile = f; interrupt();
    await api.ingest(f, handle);
  }

  /* ---------- frame loop ---------- */
  function frame(now: number) {
    if (!alive) return;
    const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
    const time = reduced ? 0 : now / 1000;
    if (analyser && audioData) { analyser.getByteTimeDomainData(audioData); micLevel = Math.sqrt(audioData.reduce((s, x) => s + ((x - 128) / 128) ** 2, 0) / audioData.length); if (micOn && micLevel > .035) last = now; }
    let tgt = 0, spd = .12;
    if (state === 'listening') { tgt = Math.min(.8, micLevel * 5); spd = .2; }
    else if (state === 'speaking') { tgt = .08; spd = .18; }
    else if (state === 'searching') { tgt = .12; spd = .45; }
    else if (state === 'ingesting') { tgt = .14; spd = .3; }
    else tgt = .03 * Math.sin(time * 1.2) + .04;
    amp += (tgt - amp) * .12;
    scale += ((state === 'searching' ? .94 : 1) - scale) * .1;
    if (!reduced) ang += spd * .016;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, W, H);
    const mob = W < 760, R = Math.min(W, H) * (mob ? .24 : .27) * scale * (root.classList.contains('has-answer') ? .45 : 1), ox = W / 2, oy = H * (root.classList.contains('has-answer') ? .17 : (mob ? .34 : .4));
    const ca = Math.cos(ang), sa = Math.sin(ang);
    cx.fillStyle = '#fff';
    for (let i = 0; i < N; i++) {
      const p = P[i], d = 1 + amp * .18 * Math.sin(i * .37 + time * 2.2) * Math.sin(i * 1.13 - time * 1.7);
      const x = (p[0] * ca + p[2] * sa) * d, z = (-p[0] * sa + p[2] * ca) * d, y = p[1] * d, s = (z + 1.5) / 2.5;
      cx.globalAlpha = .12 + .88 * s * s; const sz = .5 + 1.4 * s; cx.fillRect(ox + x * R, oy + y * R, sz, sz);
    }
    if (doc) {
      const n = Math.max(S.tot, S.chunks, 1), M = Math.min(n, 120), rx = R * 1.6, ry = R * .55;
      cx.strokeStyle = '#fff'; cx.lineWidth = 1;
      for (let k = 0; k < M; k++) {
        const idx = Math.floor(k * n / M), a = k / M * 6.2832 + time * .06;
        const sx = ox + Math.cos(a) * rx, sy = oy + Math.sin(a) * ry + Math.cos(a) * R * .12, f = (Math.sin(a) + 1) / 2;
        const made = idx < S.chunks, emb = idx < S.emb, hit = retr.some((r) => Math.floor(r * M / n) === k);
        if (!made) { cx.globalAlpha = .08; cx.fillRect(sx, sy, 2, 2); continue; }
        if (hit) { cx.globalAlpha = .4; cx.beginPath(); cx.moveTo(sx, sy); cx.lineTo(ox, oy); cx.stroke(); }
        cx.globalAlpha = hit ? 1 : (emb ? .35 + .5 * f : .22 + .2 * f);
        const q = hit ? 5 : (emb ? 3 : 2); cx.fillRect(sx - q / 2, sy - q / 2, q, q);
      }
      if (ripple) { const r = (now - ripple) / 1300; if (r < 1) { cx.globalAlpha = .5 * (1 - r); cx.beginPath(); cx.arc(ox, oy, R * (1.05 + r * .9), 0, 6.2832); cx.stroke(); } else ripple = 0; }
    }
    cx.globalAlpha = 1;
    paint(now); silence(now);
    if (!document.hidden) raf = requestAnimationFrame(frame);
  }
  on(document, 'visibilitychange', () => { if (!document.hidden) { cancelAnimationFrame(raf); raf = requestAnimationFrame(frame); } });

  /* ---------- text, mic, silence timer ---------- */
  function render() {
    const sp = $('#speak'); sp.innerHTML = ''; if (!buffer) return;
    const t = document.createElement('span'); t.textContent = buffer; sp.append(t);
    const c = document.createElement('span'); c.className = 'c'; sp.append(c);
  }
  function silence(now: number) {
    const tm = $('#timer');
    if (micOn && buffer && now - last > 800) {
      const rem = SIL - (now - last - 800) / 1000;
      tm.classList.add('on'); $('#tn').textContent = 'SENDING IN ' + Math.max(0, rem).toFixed(1); bar('#tb', rem / SIL);
      if (rem <= 0) send();
    } else tm.classList.remove('on');
  }
  on(window, 'keydown', (e: KeyboardEvent) => {
    const element = e.target as HTMLElement;
    if (e.key === 'Escape') { interrupt(); $('#card').classList.remove('on'); return; }
    if (element.closest('button,select,a,[role="dialog"]') || (element.id !== 'kb' && /INPUT|TEXTAREA/.test(element.tagName))) return;
    if (e.key === 'Enter' && element === kb && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); return; }
    if (element !== kb && e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) showComposer();
  });
  on(kb, 'input', () => { buffer = kb.value; last = performance.now(); if (micOn) stopMic(); $('#empty').style.opacity = '0'; render(); });
  on(composer, 'submit', (e: Event) => { e.preventDefault(); send(); });
  on(root, 'pointermove', (e: PointerEvent) => { if (!matchMedia('(prefers-reduced-motion: reduce)').matches) { $('#glow').style.left = `${48 + e.clientX / innerWidth * 4}%`; $('#glow').style.top = `${30 + e.clientY / innerHeight * 5}%`; } });

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  const PHRASE = 'Tell about this document'.split(' ');
  function demo() { let i = 0; clearInterval(mt); mt = setInterval(() => { if (i < PHRASE.length) { buffer += (buffer ? ' ' : '') + PHRASE[i++]; kb.value = buffer; last = performance.now(); render(); } else clearInterval(mt); }, 320); }
  function toggleMic() { micOn ? stopMic() : startMic(); }
  function startMic() {
    interrupt();
    micOn = true; liveContext.voice = true; buffer = ''; kb.value = ''; last = performance.now(); $('#mic').classList.add('on'); setState('listening');
    $('#empty').style.opacity = '0'; render();
    void meter().catch(() => { notice('Audio meter unavailable; browser recognition may still work.'); });
    if (SR) {
      try {
        rec = new SR(); rec.lang = 'en-IN'; rec.interimResults = true; rec.continuous = true;
        $('#voice-hint').textContent = 'Live browser recognition · English';
        rec.onresult = (e: any) => {
          if (!micOn || speaking || busy) return;
          let final = '', interim = '';
          for (const result of e.results) { if (result.isFinal) final += result[0].transcript + ' '; else interim += result[0].transcript + ' '; }
          buffer = (final + interim).trim(); kb.value = buffer; last = performance.now(); render();
          $('#voice-hint').textContent = interim ? 'Interim transcript · listening…' : 'Final transcript · pause to send';
        };
        rec.onerror = () => { stopMic(); $('#record').hidden = false; $('#voice-hint').textContent = 'Live recognition failed. Type or use recorded audio fallback.'; };
        rec.onend = () => { if (micOn && !busy && !speaking) { if (buffer) send(); else { stopMic(); $('#record').hidden = false; } } };
        rec.start(); return;
      } catch { rec = null; }
    }
    stopMic(); $('#record').hidden = false; $('#voice-hint').textContent = 'Live recognition unavailable. Type or record audio (batch transcription).';
  }
  function stopMic() {
    micOn = false; clearInterval(mt); const active = rec; rec = null; if (active) { active.onend = null; try { active.stop(); } catch {} }
    releaseAudio(); $('#mic').classList.remove('on'); if (state === 'listening') setState('idle');
  }
  function interrupt() { requestEpoch++; busy = false; speaking = false; window.speechSynthesis?.cancel(); stopMic(); api.stop(); $('#send').disabled = false; setState('idle'); }
  $('#stop').onclick = interrupt;
  $('#play').onclick = () => speak(lastAnswer);
  $('#record').onclick = async () => {
    if (recorder?.state === 'recording') { recorder.stop(); return; }
    interrupt();
    try {
      await meter(); recorder = new MediaRecorder(audioStream!); const parts: Blob[] = [];
      recorder.ondataavailable = e => { if (e.data.size) parts.push(e.data); };
      recorder.onstop = async () => {
        const blob = new Blob(parts, { type: recorder!.mimeType }); releaseAudio(); $('#record').textContent = 'Record audio fallback';
        try { buffer = await transcribeRecording(blob); kb.value = buffer; showComposer(); render(); $('#voice-hint').textContent = 'Recorded transcript · review and press Send (not live)'; } catch (e) { notice((e as Error).message); }
      };
      recorder.start(); $('#record').textContent = 'Stop recording'; $('#voice-hint').textContent = 'Recording · click Stop recording to transcribe';
      later(() => { if (recorder?.state === 'recording') recorder.stop(); }, 30000);
    } catch { releaseAudio(); notice('Microphone permission unavailable. You can type instead.'); }
  };
  $('#mic').onclick = toggleMic;

  /* ---------- ask ---------- */
  function speak(text: string) {
    if (!snd || !window.speechSynthesis || !text.trim()) { later(() => setState('idle'), 900); return; }
    stopMic(); speaking = true; speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text.replace(/\[S\d+\]|[*#`]/g, '')); u.lang = 'en-IN'; u.onend = () => { speaking = false; setState('idle'); }; u.onerror = () => { speaking = false; setState('idle'); };
    speechSynthesis.speak(u);
  }
  function send() {
    const q = buffer.trim(); if (!q || busy) return;
    const wasVoice = micOn || liveContext.voice; liveContext.voice = wasVoice; window.speechSynthesis?.cancel(); speaking = false; busy = true; const epoch = ++requestEpoch; $('#send').disabled = true; root.classList.add('has-answer'); followBottom = true;
    stopMic(); buffer = ''; kb.value = ''; render();
    const ans = $('#ans'); $('#q').textContent = q; ans.innerHTML = ''; retr = [];
    let text = '', first = true;
    const finish = () => { busy = false; liveContext.voice = false; $('#send').disabled = false; };
    const note = (t: string) => { if (epoch !== requestEpoch) return; finish(); lastAnswer = t; markdown(ans, t); scrollAnswer(); retr = []; setState('speaking'); speak(t); };
    setState('searching');
    const formatAnswer = () => { markdown(ans, text); scrollAnswer(); };
    api.ask(q, {
      onRetrieved: (idx) => { if (epoch !== requestEpoch) return; retr = idx; root.querySelectorAll('#stream div').forEach((d: any) => d.classList.toggle('hit', idx.includes(+d.dataset.n))); },
      onToken: (t) => { if (epoch !== requestEpoch) return; first = false; text += t; ans.textContent = text; scrollAnswer(); },
      onDone: () => { if (epoch !== requestEpoch) return; finish(); lastAnswer = text; formatAnswer(); setState('speaking'); speak(text); },
      onNote: note,
    });
  }

  /* ---------- upload ---------- */
  const loadFile = (f?: File) => { if (f) startIngest(f); };
  $('#add').onclick = () => ($('#fi') as HTMLInputElement).click();
  on($('#fi'), 'change', (e: any) => loadFile(e.target.files[0]));
  ['dragenter', 'dragover'].forEach((n) => on(window, n, (e: Event) => { e.preventDefault(); $('#drop').classList.add('on'); }));
  ['dragleave', 'drop'].forEach((n) => on(window, n, (e: Event) => { e.preventDefault(); $('#drop').classList.remove('on'); }));
  on(window, 'drop', (e: DragEvent) => loadFile(e.dataTransfer?.files[0]));

  /* ---------- tools ---------- */
  $('#snd').onclick = () => { snd = !snd; $('#snd').classList.toggle('off', !snd); if (!snd) window.speechSynthesis?.cancel(); };
  $('#tm').onclick = () => { SIL = SIL === 5 ? 10 : SIL === 10 ? 3 : 5; $('#tm').textContent = SIL + 's'; };
  $('#rp').onclick = () => { if (lastFile) startIngest(lastFile); };

  on(window, 'rag:notice', (e: CustomEvent) => notice(e.detail));
  on(window, 'rag:history-answer', (e: CustomEvent) => { interrupt(); lastAnswer = e.detail.text; $('#q').textContent = 'Conversation history'; markdown($('#ans'), lastAnswer); root.classList.add('has-answer'); });
  raf = requestAnimationFrame(frame);
  return () => {
    alive = false; cancelAnimationFrame(raf); offs.forEach((f) => f()); timers.forEach(clearTimeout); clearInterval(mt);
    recorder?.state === 'recording' && recorder.stop(); stopMic(); window.speechSynthesis?.cancel(); api.stop();
  };
}
