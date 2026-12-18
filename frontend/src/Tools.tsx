import { useEffect, useRef, useState } from 'react';
import { apiRead, liveContext } from './api/live';

type Answer = { text: string; sources: { id: string; source: string; page: number; section: string; passage: string }[]; trace?: Record<string, unknown> };
const tabs = ['Observatory', 'Sources', 'Chunks', 'History', 'Reader', 'Evaluation', 'Settings'];
export function Tools() {
  const [open, setOpen] = useState(false), [tab, setTab] = useState('Observatory');
  const [answer, setAnswer] = useState<Answer | null>(null), [data, setData] = useState<unknown>(null), [error, setError] = useState('');
  const [source, setSource] = useState(0), [general, setGeneral] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null), launcher = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    const receive = (e: Event) => setAnswer((e as CustomEvent).detail);
    const inspect = (e: Event) => { setSource((e as CustomEvent).detail); setTab('Sources'); setOpen(true); };
    window.addEventListener('rag:answer', receive); window.addEventListener('rag:source', inspect);
    return () => { window.removeEventListener('rag:answer', receive); window.removeEventListener('rag:source', inspect); };
  }, []);
  useEffect(() => { if (open) dialog.current?.showModal(); else if (dialog.current?.open) { dialog.current.close(); launcher.current?.focus(); } }, [open]);
  useEffect(() => {
    if (!open) return;
    let current = true; setError(''); setData(null);
    const route: Record<string, string> = { Chunks: `/api/chunks?document=${encodeURIComponent(liveContext.scope)}`, History: '/api/conversations', Reader: '/api/reader', Evaluation: '/api/evaluation' };
    if (route[tab]) apiRead(route[tab]).then(d => { if (current) setData(d); }).catch(e => { if (current) setError(tab === 'Evaluation' ? 'No evaluation result is available. No benchmark has been run by this panel.' : e.message); });
    return () => { current = false; };
  }, [open, tab]);
  const sources = answer?.sources ?? [];
  const chooseHistory = async (id: string) => {
    try {
      const messages = await apiRead(`/api/conversations/${encodeURIComponent(id)}`);
      liveContext.conversation = id;
      const last = [...messages].reverse().find(m => m.role === 'assistant');
      if (last) { liveContext.scope = last.trace?.memory?.scope ?? ''; setAnswer(last); window.dispatchEvent(new CustomEvent('rag:history-answer', { detail: last })); }
      setData(messages);
    } catch (e) { setError((e as Error).message); }
  };
  return <>
    <button id="tools-open" ref={launcher} aria-label="Engineering tools" title="Engineering tools" onClick={() => setOpen(true)}>⌘</button>
    <dialog ref={dialog} className="engineering" onCancel={() => setOpen(false)} aria-label="Engineering tools">
      <div className="overlay-heading"><h2>{tab}</h2><button aria-label="Close tools" onClick={() => setOpen(false)}>×</button></div>
      <nav aria-label="Engineering panels">{tabs.map(name => <button key={name} aria-pressed={name === tab} onClick={() => setTab(name)}>{name}</button>)}</nav>
      {error && <p role="status">{error}</p>}
      <div className="overlay-body">
        {tab === 'Observatory' && <>{answer ? <pre>{JSON.stringify(answer.trace, null, 2)}</pre> : <p>Ask a question to inspect its actual server trace. No measurements yet.</p>}<p>Answers arrive after validation. Token-by-token generation is not displayed.</p></>}
        {tab === 'Sources' && <><div className="source-tabs">{sources.map((s, i) => <button key={s.id} onClick={() => setSource(i)} aria-pressed={source === i}>S{i + 1} · p{s.page}</button>)}</div>{sources[source] ? <article><h3>{sources[source].source} · physical page {sources[source].page}</h3><p>{sources[source].section}</p><pre className="passage">{sources[source].passage}</pre></article> : <p>No document sources for this response.</p>}</>}
        {tab === 'Chunks' && (Array.isArray(data) ? <>{data.length} searchable chunks{data.slice(0, 100).map((c: { id: string; page: number; section: string; text: string; embedded: boolean }) => <details key={c.id}><summary>{c.id} · p{c.page} · {c.embedded ? 'embedded' : 'lexical only'}</summary><p>{c.section}</p><pre className="passage">{c.text}</pre></details>)}{data.length > 100 && <p>Showing the first 100 to limit rendering work.</p>}</> : !error && <p>Loading chunks…</p>)}
        {tab === 'History' && <><button onClick={() => { liveContext.conversation = crypto.randomUUID(); setAnswer(null); setData(null); window.dispatchEvent(new CustomEvent('rag:history-answer', { detail: { text: '' } })); setOpen(false); }}>New conversation</button>{Array.isArray(data) && data.map((m: Record<string, string>) => m.role ? <article key={m.id}><strong>{m.role}</strong><p>{m.text}</p></article> : <button className="history-item" key={m.id} onClick={() => chooseHistory(m.id)}>{m.title}</button>)}</>}
        {tab === 'Reader' && (Array.isArray(data) ? data.map((name: string) => <button className="history-item" key={name} onClick={() => apiRead(`/api/reader/${encodeURIComponent(name)}`).then(setData).catch(e => setError(e.message))}>{name}</button>) : typeof data === 'string' ? <pre className="passage">{data}</pre> : <p>Loading Reader…</p>)}
        {tab === 'Evaluation' && data !== null && <><p>Stored evaluation result. Its dataset and date determine what these numbers mean; this panel does not run a benchmark.</p><pre>{JSON.stringify(data, null, 2)}</pre></>}
        {tab === 'Settings' && <><label><input type="checkbox" checked={general} onChange={e => { setGeneral(e.target.checked); liveContext.general = e.target.checked; }} /> Enable General AI for questions outside documents</label><p>Document questions retain grounding. General answers are explicitly labelled. Provider authorization remains controlled by backend configuration.</p><p>Voice: English browser recognition; browser services may process microphone audio. Recorded fallback is a separate, labelled batch transcription request. Check browser and provider privacy settings.</p></>}
      </div>
    </dialog>
  </>;
}
