import { useEffect, useRef } from 'react';
import { mountStage } from './engine';
import { createApi } from './api';
import { Tools } from './Tools';

export default function App() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    return mountStage(ref.current, createApi());
  }, []);

  return (
    <>
    <div ref={ref}>
      <div id="glow" />
      <canvas id="orb" aria-hidden="true" />
      <header>
        <span className="rag">RAG</span>
        <span className="bridge">Bridge</span>
      </header>
      <div id="proto" />

      <aside id="tele" aria-label="Ingestion telemetry">
        <h4>INGESTION</h4>
        <div id="file" />
        <div className="grid">
          <div className="stat"><b id="nPages">0</b><span>PAGES</span></div>
          <div className="stat"><b id="nChunks">0</b><span>CHUNKS</span></div>
          <div className="stat"><b id="nOver">0</b><span>OVERLAPS</span></div>
          <div className="stat"><b id="nVec">0</b><span>VECTORS</span></div>
          <div className="stat"><b id="nTok">0</b><span>AVG TOKENS</span></div>
          <div className="stat"><b id="nMs">0</b><span>MS</span></div>
        </div>
        <div className="bars">
          <div className="bar">EXTRACT<i id="bX" /></div>
          <div className="bar">CHUNK<i id="bC" /></div>
          <div className="bar">EMBED<i id="bE" /></div>
          <div className="bar">INDEX<i id="bI" /></div>
        </div>
        <div id="stream" />
      </aside>

      <main id="center">
        <div id="empty">Drop a document. Then just speak.</div>
        <div id="q" />
        <div id="speak" aria-live="polite" />
        <section id="answer-panel" aria-label="Answer" tabIndex={0}><div id="answer-mode">Validated final answer events · no simulated token stream</div><div id="ans" aria-live="polite" /></section>
        <div id="timer"><span id="tn">SENDING IN 5.0</span><i id="tb" /></div>
      </main>
      <div id="state">Idle</div>

      <div id="ctl">
        <button id="add" aria-label="Add document" title="Add document">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><path d="M12 5v14M5 12h14" /></svg>
        </button>
        <button id="mic" aria-label="Microphone" title="Microphone (Space)">
          <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5"><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></svg>
        </button>
        <button id="text-mode" aria-label="Text mode" aria-expanded="false" aria-controls="composer" title="Type a question">T</button>
      </div>
      <div className="tools">
        <button id="snd" title="Speak answers aloud" aria-label="Speak answers aloud">♪</button>
        <button id="stop" aria-label="Stop playback and generation" title="Stop playback and generation">■</button>
        <button id="play" aria-label="Read answer aloud" title="Read answer aloud">▶</button>
        <button id="tm" title="Silence timer length" aria-label="Silence timer length">5s</button>
        <button id="rp" title="Replay ingestion" aria-label="Replay ingestion">↻</button>
      </div>
      <div id="card" role="dialog" aria-label="Chunk inspector" />
      <div id="drop">DROP TO INGEST</div>
      <form id="composer" hidden>
        <label htmlFor="kb">Your question</label>
        <textarea id="kb" aria-label="Type your question" autoComplete="off" rows={2} placeholder="Ask about your documents…" />
        <button id="send" type="submit" aria-label="Send question">Send</button>
        <span>Enter sends · Shift+Enter adds a line</span>
      </form>
      <div id="voice-hint" role="status" />
      <button id="record" hidden title="Recorded audio transcription, not live">Record audio fallback</button>
      <div id="notice" role="status" />
      <input id="fi" type="file" hidden />
    </div>
    <Tools />
    </>
  );
}
