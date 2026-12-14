import { Sidebar, type Chat, type Doc } from "./Sidebar";
import { lazy, Suspense } from "react";
import { Answer, type Source, type Message } from "./Answer";
const Reader = lazy(() => import("./Reader"));
import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRecognizer, capture, type Capture } from "./speech";
import "./style.css";
type VoicePhase =
  | "idle"
  | "connecting"
  | "listening"
  | "transcribing"
  | "retrieving"
  | "generating"
  | "speaking"
  | "interrupted"
  | "error"
  | "cancelled";
type Progress = {
  stage: string;
  sample?: string;
  page?: number;
  chunks?: number;
  document?: Doc;
  message?: string;
};

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch("/api/" + path, init);
  if (!res.ok) throw Error((await res.json()).detail || "Request failed");
  return res.json();
}
function App() {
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
    [level, setLevel] = useState(0),
    [pulse, setPulse] = useState<Progress[]>([]);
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
  const [recorded, setRecorded] = useState(false);
  const cloud = configured && !browserMode;
  const currentStart = useRef(start);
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
    const u = new SpeechSynthesisUtterance(text.replace(/\[S\d+\]/g, ""));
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
      liveConfigured: boolean;
      readOnly: boolean;
      runtime: string;
      recorded: boolean;
    }>("health")
      .then((v) => {
        runtime.current = v.runtime;
        setRecorded(v.recorded);
        setConfigured(v.liveConfigured);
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
    setLevel(0);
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
          conversation: cid,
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
          ? "Stream microphone audio to Google for live transcription?"
          : "Allow live browser transcription? Your browser vendor may receive your speech.",
      )
    )
      return;
    cycle.current = voice;
    const prefix = voice ? "" : draft;
    setListening(true);
    setPhase("connecting");
    setStatus("Connecting…");
    try {
      session.current = capture(cloud, {
        activity: (level) => {
          setLevel(level);
          if (voice && level > 0.012) {
            clearTimeout(pause.current);
            pause.current = setTimeout(() => session.current?.end(), 1800);
          }
        },
        ready: () => {
          setPhase("listening");
          setStatus(
            cloud
              ? "Listening · live cloud transcription"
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
          clearTimeout(pause.current);
          session.current = null;
          setLevel(0);
          setListening(false);
          setStatus("");
          if (voice && value.trim()) void ask(value, true);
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
          setPulse((prior) => [...prior.slice(-5), event]);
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
    setMessages(await api<Message[]>("conversations/" + cid));
  }
  function closePanel() {
    if (panel === "Voice") interrupt();
    setPanel("");
    setSource(null);
  }
  return (
    <div className={"shell " + (collapsed ? "compact" : "")}>
      <header inert={!!panel}>
        <button title="Toggle sidebar" onClick={() => collapse(!collapsed)}>
          ☰
        </button>
        <strong>RAG Bridge</strong>
        <span className="ready">
          ● {docs.length ? "Knowledge ready" : "No documents"}
        </span>
        <label className="intensity">
          Intensity <b>{profile}</b>
          <input
            type="range"
            aria-label="Processing intensity"
            aria-valuetext={profile}
            min="0"
            max="3"
            value={levels.indexOf(profile)}
            title={profile + " · " + tips[levels.indexOf(profile)]}
            onChange={(e) => setProfile(levels[+e.target.value])}
          />
          <span>
            {levels.map((l, i) => (
              <button key={l} title={tips[i]} onClick={() => setProfile(l)}>
                {l}
              </button>
            ))}
          </span>
        </label>
        <button
          className="voiceBtn"
          onClick={() => setPanel("Voice")}
          aria-label="Voice conversation"
        >
          ≋ Voice
        </button>
      </header>
      <input
        ref={file}
        hidden
        aria-label="Upload document"
        type="file"
        accept=".pdf,.txt,.md"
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
      <main inert={!!panel}>
        <div className="thread">
          {!messages.length && !preview ? (
            <div className="welcome">
              <div className="bridge">⌁</div>
              <h1>
                What would you like
                <br />
                to understand?
              </h1>
              <p>Ask anything about your files.</p>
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
            <details>
              <summary>Document processing · {pulse.at(-1)?.stage}</summary>
              {pulse.map((v, i) => (
                <small key={i}>
                  {v.stage}{" "}
                  {v.chunks !== undefined && " · " + v.chunks + " segments"}{" "}
                  {v.sample}
                </small>
              ))}
            </details>
          )}
          <div className="composer">
            <button
              aria-label="Attach document"
              disabled={readOnly || busy}
              onClick={() => file.current?.click()}
            >
              ＋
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
          </div>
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
          <section role="dialog" aria-label={panel} className="drawer">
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
                <blockquote>{source.passage}</blockquote>
              </>
            )}
            {panel === "Voice" && (
              <>
                <div
                  className="wave"
                  style={{
                    transform:
                      "scaleY(" + String(1 + Math.min(level * 6, 1)) + ")",
                  }}
                >
                  ▂▄▆▃▇▅▂
                </div>
                <h3>{phase}</h3>
                {recorded && (
                  <label>
                    Recorded audio fallback · Groq
                    <input
                      type="file"
                      accept="audio/*"
                      disabled={busy || listening || cycle.current}
                      onChange={async (e) => {
                        const f = e.target.files?.[0];
                        if (
                          !f ||
                          !confirm(
                            "Send this completed recording to Groq for transcription?",
                          )
                        )
                          return;
                        const data = new FormData();
                        data.set("file", f);
                        try {
                          const r = await api<{ text: string }>(
                            "voice/recording",
                            { method: "POST", body: data },
                          );
                          setDraft(r.text);
                          setPanel("");
                        } catch (err) {
                          setStatus(String(err));
                        }
                      }}
                    />
                  </label>
                )}
                <small>
                  {cloud
                    ? "Live cloud transcription"
                    : "Live browser transcription"}
                </small>
                <p>{draft || messages.at(-1)?.text}</p>
                {listening ? (
                  <button onClick={() => session.current?.end()}>
                    Finish utterance
                  </button>
                ) : (
                  <button
                    disabled={
                      busy || cycle.current || (!cloud && !BrowserRecognizer)
                    }
                    onClick={() => start(true)}
                  >
                    Start voice conversation
                  </button>
                )}
                <button
                  onClick={() => {
                    interrupt();
                    setPhase("interrupted");
                  }}
                >
                  Interrupt
                </button>
                <button onClick={closePanel}>End conversation</button>
                <label>
                  <input
                    type="checkbox"
                    checked={muted}
                    onChange={(e) => {
                      interrupt();
                      mute(e.target.checked);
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
                  {phase} · {cloud ? "Gemini" : "Browser"}
                </p>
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
                      <option key={d.id} value={d.id}>
                        {d.name}
                      </option>
                    ))}
                    {scope && !docs.some((d) => d.id === scope) && (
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
createRoot(document.getElementById("root")!).render(<App />);
