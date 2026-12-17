import { Evaluation, Failure, ChunkMap, Comparison } from "../Labs";
import { Sidebar, type Chat, type Doc } from "../Sidebar";
import { lazy, Suspense } from "react";
import { Answer, type Source, type Message } from "../Answer";
const Reader = lazy(() => import("../Reader"));
import { useEffect, useRef, useState } from "react";

import { BrowserRecognizer, capture, type Capture } from "../speech";
import "../styles/tokens.css";
import "../style.css";
import "./layout.css";
import { useReducer } from "react";
import { stageMachine, modeFor } from "./stageMachine";
import { eventBus } from "./eventBus";
type VoicePhase =
  | "idle"
  | "connecting"
  | "listening"
  | "transcribing"
  | "retrieving"
  | "generating"
  | "speaking"
  | "interrupted"
  | "verifying"
  | "muted"
  | "error"
  | "cancelled";
type Progress = {
  stage: string;
  name?:string; profile?:string; elapsed_ms?:number; total_pages?:number;
  sample?: string;
  page?: number;
  chunks?: number;
  document?: Doc;
  message?: string;
  chunk?: {
    chunk_id:string; parent_section_id:string; page:number; section_title:string;
    char_start:number; char_end:number; token_count:number; text:string;
    overlap_with_previous:number; chunk_type:string;
  };
};

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch("/api/" + path, init);
  if (!res.ok) throw Error((await res.json()).detail || "Request failed");
  return res.json();
}
export default function Stage() {
  const [mode, dispatch] = useReducer(stageMachine, "idle");
  const [theme, setTheme] = useState(() => localStorage.getItem("stage-theme") || "system");
  useEffect(() => {
    const media = matchMedia("(prefers-color-scheme: light)");
    const apply = () => { document.documentElement.dataset.theme = theme === "system" ? (media.matches ? "light" : "dark") : theme; };
    apply(); media.addEventListener("change", apply); localStorage.setItem("stage-theme", theme);
    return () => media.removeEventListener("change", apply);
  }, [theme]);
  const [examined,examine]=useState<Message|null>(null);
  const [spokenLatency,setSpokenLatency]=useState<number|null>(null);
  const [sttMs,setSttMs]=useState<number|null>(null);
  const [wave,setWave]=useState<number[]>([]);
  const speechEnd=useRef<number|null>(null);
  const [experimental,setExperimental]=useState(false), [parent,setParent]=useState(false);
  const [k,setK]=useState(5), [fusion,setFusion]=useState(60),[rerank,setRerank]=useState(false),[recency,setRecency]=useState(false);
  const request = useRef<AbortController | null>(null);
  const [phase, setPhase] = useState<VoicePhase>("idle");
  const [preview, previewText] = useState("");
  const [collapsed, collapse] = useState(window.innerWidth < 701),
    [muted, mute] = useState(false),
    [rate, setRate] = useState(1),
    [voiceName, selectVoice] = useState(""),
    [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]),
    [readOnly, setReadOnly] = useState(true),
    [panel, setPanel] = useState(""),
    [keyboardOpen, setKeyboardOpen] = useState(false),
    [source, setSource] = useState<Source | null>(null),
    [scope, setScope] = useState(""),
    [list, setConversations] = useState<Chat[]>([]),
    [docs, setDocuments] = useState<Doc[]>([]),
    [cid, setConversationId] = useState(() => crypto.randomUUID() as string),
    [messages, setMessages] = useState<Message[]>([]),
    [draft, setDraft] = useState(""),
    [status, setStatus] = useState(""),
    [profile, setProfile] = useState("Medium"),
    [configured, setConfigured] = useState(false),
    [browserMode, setBrowserMode] = useState(false),
    [search, setSearch] = useState(""),
    [busy, setBusy] = useState(false),
    [listening, setListening] = useState(false),
    [pulse, setPulse] = useState<Progress[]>([]);
  const levelRef = useRef(0), orbRef = useRef<HTMLDivElement|null>(null), lastWave = useRef(0);
  useEffect(() => { dispatch({ type: "mode", mode: modeFor(phase, busy, pulse.at(-1)?.stage, !!panel) }); }, [phase, busy, pulse, panel]);
  useEffect(() => { document.title = `RAG Bridge${mode === "listening" ? " · Listening" : mode === "ingesting" ? " · Ingesting" : ""}`; }, [mode]);
  const uploadBuffer = useRef<Progress[]>([]);
  const uploadFlush = useRef<number | undefined>(undefined);
  useEffect(() => {
    if (panel !== "Voice" || phase !== "listening") return;
    let frame = 0;
    const animate = () => {
      if (document.hidden) { frame = 0; return; }
      if (orbRef.current) orbRef.current.style.transform = `scale(${1 + Math.min(levelRef.current * 1.4, .16)})`;
      frame = requestAnimationFrame(animate);
    };
    const onVisible = () => {
      if (!document.hidden && !frame && !window.matchMedia("(prefers-reduced-motion: reduce)").matches)
        frame = requestAnimationFrame(animate);
    };
    document.addEventListener("visibilitychange", onVisible);
    onVisible();
    return () => { document.removeEventListener("visibilitychange", onVisible); cancelAnimationFrame(frame); if (orbRef.current) orbRef.current.style.transform = ""; };
  }, [panel, phase]);
  const [diagnostics, setDiagnostics] = useState("");
  useEffect(() => {
    if (panel === "Developer")
      api<{ backendPeakMiB: number; retrieval: string; warning: string }>(
        "diagnostics",
      )
        .then((d) =>
          setDiagnostics(
            d.retrieval +
              " · Backend peak " +
              d.backendPeakMiB +
              " MiB " +
              d.warning,
          ),
        )
        .catch(() => setDiagnostics("Diagnostics unavailable"));
  }, [panel]);
  const runtime = useRef("");
  const [confirmTranscript,setConfirmTranscript]=useState(false);
  const [pendingVoice,setPendingVoice]=useState(false);
  const [localSpeech,setLocalSpeech]=useState(false);
  const cloud = configured && !browserMode;
  const currentStart = useRef<(voice: boolean, authorized?: boolean) => void>(start);
  currentStart.current = start;
  const session = useRef<Capture | null>(null),
    pause = useRef<ReturnType<typeof setTimeout> | undefined>(undefined),
    cycle = useRef(false),
    turn = useRef(0);
  useEffect(() => {
    const synth = window.speechSynthesis;
    if (!synth) return;
    const update = () => setVoices(synth.getVoices());
    update();
    synth.addEventListener?.("voiceschanged", update);
    return () => synth.removeEventListener?.("voiceschanged", update);
  }, []);
  function speak(text: string) {
    const plain = text.replace(/\[S\d+\]/g,"").replace(/[*#`|]/g,"").trim();
    const sentences = plain.match(/[^.!?]+[.!?]+(?:\s|$)/g);
    const u = new SpeechSynthesisUtterance(plain.length>700 && sentences?.length ? sentences.slice(0,2).join("")+" You can ask me to explain further." : plain);
    u.rate = rate;
    u.voice = voices.find((v) => v.voiceURI === voiceName) || null;
    return u;
  }
  const refresh = async () => {
    setConversations(await api<Chat[]>("conversations"));
    setDocuments(await api<Doc[]>("documents"));
  };
  useEffect(() => {
    refresh().catch((e) => setStatus(e.message));
    api<{
      localSpeech:boolean;
      liveConfigured: boolean;
      readOnly: boolean;
      runtime: string;
    }>("health")
      .then((v) => {
        runtime.current = v.runtime;
        setConfigured(v.liveConfigured);
        setLocalSpeech(v.localSpeech);
        setReadOnly(v.readOnly);
      })
      .catch((e) => setStatus(e.message));
    const active = sessionStorage.getItem("active-chat");
    if (active)
      api<Chat[]>("conversations").then((rows) => {
        if (rows.some((c) => c.id === active)) void open(active);
      });
    const check = async () => {
      try {
        const state = await api<{ runtime: string }>("health");
        if (runtime.current && state.runtime !== runtime.current)
          location.reload();
      } catch {
        /* Server may be restarting. */
      }
    };
    const timer = setInterval(check, 15000);
    window.addEventListener("focus", check);
    return () => {
      clearInterval(timer);
      window.removeEventListener("focus", check);
      interrupt();
    };
  }, []);
  useEffect(() => {
    const abort = new AbortController();
    api<Chat[]>("conversations?search=" + encodeURIComponent(search), {
      signal: abort.signal,
    })
      .then(setConversations)
      .catch((e) => {
        if (!abort.signal.aborted) setStatus(String(e));
      });
    return () => abort.abort();
  }, [search]);
  const selected = list.find((c) => c.id === cid);
  async function change(values: { title?: string; pinned?: boolean }) {
    await api("conversations/" + cid, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values),
    });
    await refresh();
  }
  function download(markdown: boolean) {
    const content = markdown
      ? messages
          .map(
            (m) =>
              "## " +
              m.role +
              "\n\n" +
              m.text +
              "\n" +
              m.sources
                .map(
                  (s, i) =>
                    "[S" +
                    (i + 1) +
                    "] " +
                    s.source +
                    ", p. " +
                    s.page +
                    "\n" +
                    s.passage,
                )
                .join("\n"),
          )
          .join("\n\n")
      : JSON.stringify(messages, null, 2);
    const url = URL.createObjectURL(
      new Blob([content], { type: "text/plain" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download = "conversation." + (markdown ? "md" : "json");
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function interrupt() {
    setPendingVoice(false);
    setPhase("cancelled");
    request.current?.abort();
    previewText("");
    turn.current++;
    cycle.current = false;
    clearTimeout(pause.current);
    session.current?.cancel();
    session.current = null;
    window.speechSynthesis?.cancel();
    setListening(false);
    levelRef.current = 0;
    setBusy(false);
    setStatus("");
  }
  async function ask(text: string, voice = false, retry?: string) {
    if (!text.trim()) return;
    const token = ++turn.current;
    setBusy(true);
    setDraft("");
    if (voice) setPhase("retrieving");
    setStatus("Retrieving evidence…");
    try {
      const controller = new AbortController();
      request.current = controller;
      previewText("");
      const response = await fetch("/api/chat/stream", {
        signal: controller.signal,
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Rag-Runtime": runtime.current,
        },
        body: JSON.stringify({
          text,
          conversation: cid, experimental, parent, top_k:k, fusion_constant:fusion,rerank,recency,
          retry,
          voice,
          save: true,
          scope,
          previous_question:
            messages.filter((m) => m.role === "user").at(-1)?.text || "",
        }),
      });
      if (token !== turn.current) return;
      if (response.status === 409) {
        location.reload();
        return;
      }
      if (!response.ok || !response.body) throw Error("Chat request failed");
      const reader = response.body
        .pipeThrough(new TextDecoderStream())
        .getReader();
      let buffer = "",
        rows: Message[] | undefined;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += value;
        let split: number;
        while ((split = buffer.indexOf("\n")) >= 0) {
          const event = JSON.parse(buffer.slice(0, split));
          buffer = buffer.slice(split + 1);
          if (token !== turn.current) return;
          if (voice && event.stage === "verifying") setPhase("verifying");
          if (event.reset) previewText("");
          if (event.delta) {
            if (voice) setPhase("generating");
            setStatus("Generating · citations pending");
            previewText((prev) => prev + event.delta);
          }
          if (event.messages) rows = event.messages;
        }
      }
      if (!rows) throw Error("Answer stream ended early");
      previewText("");
      sessionStorage.setItem("active-chat", cid);
      setMessages((prev) =>
        retry
          ? prev.map((m) => (m.id === retry ? rows[1] : m))
          : [...prev, ...rows],
      );
      await refresh();
      if (token !== turn.current) return;
      setStatus("");
      if (voice && cycle.current && !muted && window.speechSynthesis) {
        const speech = speak(rows[1].text);
        speech.onstart = () => {
          if(token===turn.current && speechEnd.current!==null) setSpokenLatency(performance.now()-speechEnd.current);
        };
        speech.onend = () => {
          if (cycle.current && token === turn.current)
            currentStart.current(true, true);
        };
        speech.onerror = () => {
          if (token === turn.current) {
            cycle.current = false;
            setPhase("idle");
            setStatus("Playback ended.");
          }
        };
        setPhase("speaking");
        setStatus("Speaking");
        window.speechSynthesis.speak(speech);
      } else if (voice && cycle.current) {
        currentStart.current(true, true);
      }
    } catch (e) {
      if (token === turn.current) {
        setDraft(text);
        setStatus(String(e));
        cycle.current = false;
      }
    } finally {
      if (token === turn.current) {
        setBusy(false);
        previewText("");
      }
    }
  }
  function start(voice: boolean, authorized = false) {
    if (session.current || (!authorized && cycle.current)) return;
    if (
      !authorized &&
      !confirm(
        cloud
          ? localSpeech ? "Activate local microphone transcription?" : "Stream microphone audio to Google for live transcription?"
          : "Allow live browser transcription? Your browser vendor may receive your speech.",
      )
    )
      return;
    speechEnd.current=null;
    setWave([]);
    cycle.current = voice;
    const prefix = voice ? "" : draft;
    setListening(true);
    setPhase("connecting");
    setStatus("Connecting…");
    try {
      session.current = capture(cloud, {
        activity: (level) => {
          levelRef.current = level;
          if (performance.now() - lastWave.current > 100) {
            lastWave.current = performance.now();
            setWave(prev=>[...prev.slice(-31),level]);
          }
          if (voice && level > 0.012) {
            clearTimeout(pause.current);
            pause.current = setTimeout(() => session.current?.end(), 1800);
          }
        },
        speechEnd: () => {speechEnd.current=performance.now()},
        ready: () => {
          setPhase("listening");
          setStatus(
            cloud
              ? localSpeech ? "Listening · local transcription" : "Listening · live cloud transcription"
              : "Listening · live browser transcription",
          );
        },
        text: (value) => {
          setPhase("transcribing");
          setDraft([prefix, value].filter(Boolean).join(" "));
          if (!cloud) clearTimeout(pause.current);
          if (voice && !cloud && value.trim())
            pause.current = setTimeout(() => session.current?.end(), 1800);
        },
        done: (value) => {
          if(speechEnd.current!==null)setSttMs(performance.now()-speechEnd.current);
          clearTimeout(pause.current);
          session.current = null;
          levelRef.current = 0;
          setListening(false);
          setStatus("");
          if (voice && value.trim()) {
            const question = value.replace(/(?:^|\s+)start (?:your )?(?:rag )?operation[.!?]*$/i,"").trim();
            if(question && confirmTranscript){
              setDraft(question);setPendingVoice(true);setPhase("idle");setStatus("Review your transcript before sending.");
            } else if (question) void ask(question, true);
            else if(cycle.current) currentStart.current(true,true);
          }
          else {
            cycle.current = false;
            setPhase("idle");
          }
        },
        fail: (m) => {
          interrupt();
          setPhase("error");
          setStatus(m);
        },
      });
    } catch (e) {
      interrupt();
      setStatus(String(e));
    }
  }
  async function open(id: string) {
    interrupt();
    const token = turn.current;
    const [rows, docScope] = await Promise.all([
      api<Message[]>("conversations/" + id),
      api<string>("conversations/" + id + "/scope"),
    ]);
    if (token === turn.current) {
      sessionStorage.setItem("active-chat", id);
      setScope(docScope);
      setConversationId(id);
      setMessages(rows);
      setDraft("");
      setPanel("");
    }
  }
  function fresh() {
    interrupt();
    setConversationId(crypto.randomUUID());
    setMessages([]);
    setDraft("");
    setPanel("");
    setScope("");
    sessionStorage.removeItem("active-chat");
  }
  async function upload(file?: File) {
    if (!file) return;
    setBusy(true);
    setStatus("Extracting and indexing…");
    const data = new FormData();
    data.set("file", file);
    data.set("profile", profile);
    try {
      setPulse([]);
      const response = await fetch("/api/documents/stream", {
        method: "POST",
        body: data,
      });
      if (!response.ok || !response.body) throw Error("Upload failed");
      const reader = response.body
        .pipeThrough(new TextDecoderStream())
        .getReader();
      let buffer = "",
        ready = false;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += value;
        let split: number;
        while ((split = buffer.indexOf("\n")) >= 0) {
          const event: Progress = JSON.parse(buffer.slice(0, split));
          buffer = buffer.slice(split + 1);
          if (event.stage === "error") throw Error(event.message);
          eventBus.publish(event);
          uploadBuffer.current.push(event);
          if (!uploadFlush.current) {
            uploadFlush.current = requestAnimationFrame(() => {
              const events = uploadBuffer.current.splice(0);
              setPulse((prior) => [...prior, ...events].slice(-10000));
              uploadFlush.current = undefined;
            });
          }
          if (event.document) {
            ready = true;
            setStatus(
              event.document.name +
                " ready · " +
                event.document.chunks +
                " segments",
            );
          }
        }
      }
      if (!ready)
        throw Error("Upload connection closed before indexing completed");
      await refresh();
    } catch (e) {
      setStatus(String(e));
    } finally {
      setBusy(false);
    }
  }

  const file = useRef<HTMLInputElement>(null),
    bottom = useRef<HTMLDivElement>(null);
  const levels = ["Low", "Medium", "High", "High Precision"],
    tips = [
      "Faster document processing",
      "Balanced processing",
      "More detailed segmentation",
      "Greater computational effort",
    ];
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [messages, preview]);
  useEffect(() => {
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape") {
        interrupt();
        setPanel("");
        setSource(null);
      }
    }
    window.addEventListener("keydown", escape);
    return () => window.removeEventListener("keydown", escape);
  }, []);
  async function removeDoc(d: Doc) {
    if (!confirm("Remove " + d.name + " from this session?")) return;
    await api("documents/" + d.id, { method: "DELETE" });
    await refresh();
    if(selected)setMessages(await api<Message[]>("conversations/" + cid));
  }
  function closePanel() {
    if (panel === "Voice") interrupt();
    setPanel("");
    setSource(null);
  }
  return (
    <div className={"shell " + (collapsed ? "compact" : "")} data-mode={mode}>
      <a className="skip" href="#conversation">Skip to conversation</a>
      <header inert={!!panel}>
        <button title="Toggle sidebar" onClick={() => collapse(!collapsed)}>
          ☰
        </button>
        <strong>RAG Bridge</strong>
        <span className="ready">
          ● {docs.length ? `${docs.length} document${docs.length === 1 ? "" : "s"} ready` : "Knowledge base empty"}
        </span>
        {docs.length > 0 && <span className="activeDocument">{docs[0].name}</span>}
        <button aria-label="Toggle theme" title="Toggle theme" onClick={() => setTheme(theme === "light" ? "dark" : "light")}>◐</button>
        <button aria-label="Settings" onClick={() => setPanel("Settings")}>⚙</button>

      </header>
      <input
        ref={file}
        hidden
        aria-label="Upload document"
        type="file"
        accept=".pdf,.txt,.md,.csv,.docx,.pptx,.png,.jpeg,.jpg"
        onChange={(e) => {
          void upload(e.target.files?.[0]);
          e.target.value = "";
        }}
      />
      {!collapsed && (
        <Sidebar
          panel={panel}
          fresh={fresh}
          search={search}
          setSearch={setSearch}
          list={list}
          cid={cid}
          open={open}
          docs={docs}
          readOnly={readOnly}
          removeDoc={removeDoc}
          busy={busy}
          attach={() => file.current?.click()}
          setPanel={setPanel}
        />
      )}
      <main inert={!!panel} id="conversation" tabIndex={-1}>
        <div className="thread">
          {!messages.length && !preview ? (
            <div className="welcome voiceLanding">
              <button
                className="voiceOrbButton"
                aria-label="Start voice conversation"
                onClick={() => { setPanel("Voice"); start(true); }}
              >
                <span className="voiceOrbCore" aria-hidden="true"><i /></span>
              </button>
              <h1>Upload a document, then just talk to it.</h1>
              <p>{docs.length ? "Listening for a question about your documents" : "Add a document, then start speaking"}</p>
              <button className="landingMic" onClick={() => { setPanel("Voice"); start(true); }}>
                <span aria-hidden="true">◉</span> Start speaking
              </button>
            </div>
          ) : (
            messages.map((m, i) =>
              m.role === "user" ? (
                <div className="user" key={m.id}>
                  {m.text}
                </div>
              ) : (
                <Answer
                  key={m.id}
                  m={m}
                  disabled={busy || listening || cycle.current}
                  diagnose={()=>{examine(m);setPanel("Failure Analyzer")}}
                  retry={() => ask(messages[i - 1].text, false, m.id)}
                  show={(s) => {
                    setSource(s);
                    setPanel("Evidence");
                  }}
                  speak={() => {
                    interrupt();
                    window.speechSynthesis.speak(speak(m.text));
                  }}
                />
              ),
            )
          )}
          {preview && <article>{preview}</article>}
          <div ref={bottom} />
        </div>
        <div className="dock">
          <div role="status">{status}</div>
          {pulse.length > 0 && (
            <details className="chunkMonitor" open>
              <summary>Document processing · {pulse.at(-1)?.stage}</summary>
              <div className="pipelineStages">
                {["uploaded","extraction","cleaning","detecting_sections","chunk_created","embedding","indexing_bm25","indexing_dense","ready"].map((stage) => (
                  <span key={stage} className={pulse.some((v) => v.stage === stage || v.stage.startsWith(stage)) ? "seen" : ""}>
                    {stage.replaceAll("_"," ")}
                  </span>
                ))}
              </div>
              <div className="chunkStream" aria-label="Real document chunk stream">
                {pulse.filter((v) => v.chunk).slice(-24).map((v) => (
                  <article key={v.chunk!.chunk_id} className="chunkEvent">
                    <b>{v.chunk!.section_title || "Untitled section"}</b>
                    <small>Page {v.chunk!.page} · {v.chunk!.token_count} tokens · {v.chunk!.chunk_type}</small>
                    {v.chunk!.overlap_with_previous > 0 && <em>{v.chunk!.overlap_with_previous} chars overlap</em>}
                    <p>{v.chunk!.text.slice(0,220)}{v.chunk!.text.length > 220 ? "…" : ""}</p>
                  </article>
                ))}
              </div>
            </details>
          )}
          {keyboardOpen && <div className="composer">
            <button
              aria-label="Attach document"
              disabled={readOnly || busy}
              onClick={() => file.current?.click()}
            >
              ＋
            </button>
        <button
          className="voiceBtn"
          onClick={() => setPanel("Voice")}
          aria-label="Voice conversation"
        >
          ◉
        </button>
            <textarea
              aria-label="Question"
              placeholder="Ask your documents…"
              value={draft}
              readOnly={listening}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing &&
                  !busy &&
                  !listening
                ) {
                  e.preventDefault();
                  void ask(draft);
                }
              }}
            />
            <button
              className="keyboardClose"
              aria-label="Close keyboard"
              onClick={() => setKeyboardOpen(false)}
            >×</button>
            <button
              disabled={busy || (!cloud && !BrowserRecognizer)}
              aria-label={listening ? "Finish utterance" : "Dictate"}
              title="Dictate"
              onClick={() =>
                listening ? session.current?.end() : start(false)
              }
            >
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.7"
                aria-hidden="true"
              >
                <rect x="9" y="2" width="6" height="13" rx="3" />
                <path d="M5 10a7 7 0 0 0 14 0M12 17v5m-4 0h8" />
              </svg>
            </button>
            <button
              className="send"
              aria-label={busy ? "Stop" : "Send"}
              disabled={!busy && (!draft.trim() || listening)}
              onClick={() => (busy ? interrupt() : ask(draft))}
            >
              {busy ? "■" : "↑"}
            </button>
          </div>}
          {!keyboardOpen && <div className="compactDock">
            <button aria-label="Add document" disabled={readOnly || busy} onClick={() => file.current?.click()}>＋</button>
            <button aria-label="Start voice conversation" className="compactMic" onClick={() => {setPanel("Voice");start(true)}}>◉</button>
            <button aria-label="Open keyboard" onClick={() => setKeyboardOpen(true)}>⌨</button>
          </div>}
          <small className="privacy">
            Documents and conversations are retained only during the current
            application session.
          </small>
        </div>
      </main>
      {panel && (
        <div
          className="backdrop"
          onMouseDown={(e) => {
            if (e.target === e.currentTarget) closePanel();
          }}
        >
          <section role="dialog" aria-modal="true" aria-label={panel} className="drawer" onKeyDown={e => {
            if(e.key !== "Tab") return;
            const items = Array.from(e.currentTarget.querySelectorAll<HTMLElement>('button:not(:disabled),input:not(:disabled),select,textarea,a[href],summary'));
            const first=items[0], last=items.at(-1);
            if(e.shiftKey && document.activeElement===first){e.preventDefault();last?.focus();}
            else if(!e.shiftKey && document.activeElement===last){e.preventDefault();first?.focus();}
          }}>
            <div className="panelhead">
              <h2>{panel}</h2>
              <button autoFocus aria-label="Close panel" onClick={closePanel}>
                ×
              </button>
            </div>
            {panel === "Evidence" && source && (
              <>
                <h3>{source.source}</h3>
                <small>
                  Physical page {source.page}
                  {!source.available && " · Source removed"}
                </small>
                <p>Version {source.version} · {source.method} · Rank {source.rank}</p>
                {source.section && <h4>{source.section}</h4>}
                <blockquote>{source.passage}</blockquote><small>Parent {source.parent}</small>
              </>
            )}
            {panel === "Voice" && (
              <>
                <div className="wave">
                  <div ref={orbRef} className={"orb "+phase} aria-hidden="true" />
                  <div className="wavebars" aria-label="Recent microphone amplitude">{wave.map((v,i)=><i key={i} style={{height:2+Math.min(1,v*6)*32}}/>)}</div>
                </div>
                <h3>{phase}</h3>
                <small>
                  {cloud
                    ? localSpeech ? "Local rolling transcription" : "Live cloud transcription"
                    : "Live browser transcription"}
                </small>
                <p aria-live="polite">{draft}</p><p>{messages.at(-1)?.text}</p>
                {messages.at(-1)?.sources.map((s,i)=><button key={s.id} onClick={()=>{interrupt();setSource(s);setPanel("Evidence")}}>S{i+1}</button>)}
                {sttMs!==null && <small>Speech-end estimate to final transcript · {sttMs.toFixed(0)} ms</small>}
                {spokenLatency!==null && <small>Speech end to playback start · {spokenLatency.toFixed(0)} ms (proxy)</small>}
                <p role="alert">{status}</p>
                {pendingVoice ? <><textarea aria-label="Review transcript" value={draft} onChange={e=>setDraft(e.target.value)}/>
                  <button disabled={!draft.trim()} onClick={()=>{setPendingVoice(false);void ask(draft,true)}}>Confirm and send</button></> : listening ? (
                  <button onClick={() => session.current?.end()}>
                    Finish utterance
                  </button>
                ) : (
                  <button
                    disabled={
                      muted || busy || cycle.current || (!cloud && !BrowserRecognizer)
                    }
                    onClick={() => start(true)}
                  >
                    {phase==="error" ? "Reconnect microphone" : "Start voice conversation"}
                  </button>
                )}
                <button
                  onClick={() => {
                    const cycleWasActive=cycle.current && phase==="speaking";
                    interrupt();
                    setPhase("interrupted");
                    if(cycleWasActive) currentStart.current(true,true);
                  }}
                >
                  Interrupt
                </button>
                <button onClick={closePanel}>End conversation</button>
                <label><input type="checkbox" disabled={listening || busy} checked={confirmTranscript} onChange={e=>setConfirmTranscript(e.target.checked)}/> Review transcript before sending</label>
                {messages.at(-1)?.trace?.status==="answered" && window.speechSynthesis && /\d|@/.test(messages.at(-1)!.text.replace(/\[S\d+\]/g,"")) &&
                  <button onClick={()=>{
                    interrupt();
                    const values=messages.at(-1)!.text.replace(/\[S\d+\]/g,"").match(/[\w.+-]+@[\w.-]+\.\w+|\b[\w.-]*\d[\w.-]*\b/g)||[];
                    window.speechSynthesis.speak(speak(values.map(v=>v.split("").join(" ")).join(". ")+". Please confirm against the source."));
                  }}>Read back numbers and identifiers</button>}
                <label>
                  <input
                    type="checkbox"
                    checked={muted}
                    onChange={(e) => {
                      interrupt();
                      mute(e.target.checked);
                      setPhase(e.target.checked?"muted":"idle");
                    }}
                  />
                  Mute
                </label>
                {window.speechSynthesis &&
                  messages.some((m) => m.role === "assistant") && (
                    <button
                      onClick={() => {
                        interrupt();
                        window.speechSynthesis.speak(
                          speak(
                            messages
                              .filter((m) => m.role === "assistant")
                              .at(-1)!.text,
                          ),
                        );
                      }}
                    >
                      Replay response
                    </button>
                  )}
              </>
            )}
            {panel === "Failure Analyzer" && examined && <Failure message={examined}/>}
            {panel === "Comparison Lab" && <Comparison/>}
            {panel === "Evaluation Lab" && <Evaluation/>}
            {panel === "Reader" && (
              <Suspense fallback="Opening reader…">
                <Reader />
              </Suspense>
            )}
            {panel === "Developer" && (
              <>
                <h3>Retrieval and generation</h3>
                <p>{diagnostics}</p>
                {messages
                  .filter((m) => m.role === "assistant")
                  .map((m) => (
                    <details key={m.id}>
                      <summary>
                        {m.provider} {m.model}
                      </summary>
                      <pre>{JSON.stringify(m.trace,null,2)}</pre>
                      {m.sources.map((s, i) => (
                        <p key={s.id}>
                          {i + 1}. {s.source} · page {s.page} · {s.method} rank
                          score {s.score?.toFixed(2)}
                          <br />
                          {s.passage}
                        </p>
                      ))}
                    </details>
                  ))}
                <h3>Voice connection</h3>
                <p>
                  {phase} · {cloud ? localSpeech ? "Local" : "Gemini" : "Browser"}
                </p>
                <a download="failure-counts.json" href="/api/failures/export">Export anonymous failure records</a>
                <h3>Document map</h3>{docs.map(d=><details key={d.id}><summary>{d.name}</summary><ChunkMap document={d.document_id} selected={messages.at(-1)?.trace?.context||[]}/></details>)}
                <h3>Ingestion</h3>
                {pulse.map((v, i) => (
                  <small key={i}>
                    {v.stage} {v.chunks}
                  </small>
                ))}
                <p>{status}</p>
              </>
            )}
            {panel === "Settings" && (
              <>
                <label className="intensity">
                  Processing profile <b>{profile}</b>
                  <input type="range" aria-label="Processing intensity" aria-valuetext={profile}
                    min="0" max="3" value={levels.indexOf(profile)}
                    title={profile + " · " + tips[levels.indexOf(profile)]}
                    onChange={(e) => setProfile(levels[+e.target.value])} />
                  <span>{levels.map((l, i) => <button key={l} title={tips[i]}
                    onClick={() => setProfile(l)}>{l}</button>)}</span>
                </label>
                <details><summary>Advanced retrieval</summary>
                  <label>Top k<input type="number" min={1} max={12} value={k} onChange={e=>setK(Math.max(1,Math.min(12,Number(e.target.value))))}/></label>
                  <label>RRF constant<input type="number" min={1} max={1000} value={fusion} onChange={e=>setFusion(Math.max(1,Math.min(1000,Number(e.target.value))))}/></label>
                  <label><input type="checkbox" checked={rerank} onChange={e=>setRerank(e.target.checked)}/>Use cached CPU reranker</label>
                  <label><input type="checkbox" checked={recency} onChange={e=>setRecency(e.target.checked)}/>Prefer recorded effective dates</label></details>
                <label><input type="checkbox" checked={experimental} onChange={e=>setExperimental(e.target.checked)}/> Experimental table and relationship routes</label>
                <label><input type="checkbox" checked={parent} onChange={e=>setParent(e.target.checked)}/> Include parent context</label>
                <label>
                  Search documents
                  <select
                    value={scope}
                    onChange={async (e) => {
                      const value = e.target.value;
                      await api("conversations/" + cid + "/scope", {
                        method: "PUT",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify(value),
                      });
                      setScope(value);
                    }}
                  >
                    <option value="">All session documents</option>
                    {docs.map((d) => (
                      <option key={d.id} value={d.document_id}>
                        {d.name}
                      </option>
                    ))}
                    {scope && !docs.some((d) => d.document_id === scope) && (
                      <option value={scope}>Removed document</option>
                    )}
                  </select>
                </label>
                <label>
                  Speech rate
                  <input
                    type="range"
                    min=".6"
                    max="1.6"
                    step=".1"
                    value={rate}
                    onChange={(e) => setRate(+e.target.value)}
                  />
                </label>
                {voices.length > 0 && (
                  <select
                    aria-label="Playback voice"
                    value={voiceName}
                    onChange={(e) => selectVoice(e.target.value)}
                  >
                    <option value="">Browser default</option>
                    {voices.map((v) => (
                      <option key={v.voiceURI} value={v.voiceURI}>
                        {v.name}
                      </option>
                    ))}
                  </select>
                )}
                {configured && BrowserRecognizer && (
                  <label>
                    <input
                      type="checkbox"
                      checked={browserMode}
                      onChange={(e) => setBrowserMode(e.target.checked)}
                    />
                    Use browser recognition
                  </label>
                )}
                {selected && (
                  <>
                    <h3>Current conversation</h3>
                    <button
                      onClick={() => {
                        const title = prompt(
                          "Conversation title",
                          selected.title,
                        )?.trim();
                        if (title) void change({ title });
                      }}
                    >
                      Rename
                    </button>
                    <button onClick={() => download(true)}>
                      Export Markdown
                    </button>
                    <button onClick={() => download(false)}>Export JSON</button>
                    <button
                      onClick={async () => {
                        if (confirm("Delete this conversation?")) {
                          await api("conversations/" + cid, {
                            method: "DELETE",
                          });
                          fresh();
                          await refresh();
                        }
                      }}
                    >
                      Delete conversation
                    </button>
                  </>
                )}
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
