import { useEffect, useRef } from 'react';
import { mountStage } from './engine';
import { createApi } from './api';

export default function App() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!ref.current) return;
    return mountStage(ref.current, createApi());
  }, []);

  return (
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
        <div id="ans" aria-live="polite" />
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
        <div id="hint">TYPE · ENTER</div>
      </div>
      <div className="tools">
        <button id="snd" title="Speak answers aloud" aria-label="Speak answers aloud">♪</button>
        <button id="tm" title="Silence timer length" aria-label="Silence timer length">5s</button>
        <button id="rp" title="Replay ingestion" aria-label="Replay ingestion">↻</button>
      </div>
      <div id="card" role="dialog" aria-label="Chunk inspector" />
      <div id="drop">DROP TO INGEST</div>
      <input id="kb" aria-label="Type your question" autoComplete="off" />
      <input id="fi" type="file" hidden />
    </div>
  );
}
