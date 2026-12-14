import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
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
type Source = {
  id: string;
  source: string;
  page: number;
  passage: string;
  available: boolean;
};
type Message = {
  id: string;
  text: string;
  role: string;
  model: string;
  sources: Source[];
};
type Chat = { id: string; title: string; updated: string; pinned: number };
function group(c: Chat) {
  if (c.pinned) return "Pinned";
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const day = new Date(c.updated);
  day.setHours(0, 0, 0, 0);
  const age = Math.round((today.getTime() - day.getTime()) / 86400000);
  return age === 0
    ? "Today"
    : age === 1
      ? "Yesterday"
      : age <= 7
        ? "Previous seven days"
        : "Older conversations";
}
type Progress = {
  stage: string;
  sample?: string;
  page?: number;
  chunks?: number;
  document?: Doc;
  message?: string;
};
type Doc = { id: string; name: string; chunks: number };
async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch("/api/" + path, init);
  if (!res.ok) throw Error((await res.json()).detail || "Request failed");
  return res.json();
}
function App() {
  const request = useRef<AbortController | null>(null);
  const [phase, setPhase] = useState<VoicePhase>("idle");
  const [preview, previewText] = useState("");
  const [collapsed, collapse] = useState(false),
    [muted, mute] = useState(false),
    [rate, setRate] = useState(1),
    [voiceName, selectVoice] = useState(""),
    [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]),
    [readOnly, setReadOnly] = useState(true),
    [page, setPage] = useState("Conversation"),
    [list, setConversations] = useState<Chat[]>([]),
    [docs, setDocuments] = useState<Doc[]>([]),
    [cid, setConversationId] = useState(() => crypto.randomUUID() as string),
    [messages, setMessages] = useState<Message[]>([]),
    [draft, setDraft] = useState(""),
    [status, setStatus] = useState(""),
    [profile, setProfile] = useState("Medium"),
    [configured, setConfigured] = useState(false),
    [browserMode, setBrowserMode] = useState(false),
    [save, setSave] = useState(localStorage.historyMode !== "off"),
    [search, setSearch] = useState(""),
    [busy, setBusy] = useState(false),
    [listening, setListening] = useState(false),
    [level, setLevel] = useState(0),
    [pulse, setPulse] = useState<Progress[]>([]);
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
    api<{ liveConfigured: boolean; readOnly: boolean }>("health")
      .then((v) => {
        setConfigured(v.liveConfigured);
        setReadOnly(v.readOnly);
      })
      .catch((e) => setStatus(e.message));
    return () => interrupt();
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
  async function ask(text: string, voice = false) {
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
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text,
          conversation: cid,
          voice,
          save,
          previous_question:
            messages.filter((m) => m.role === "user").at(-1)?.text || "",
        }),
      });
      if (token !== turn.current) return;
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
      setMessages((prev) => [...prev, ...rows]);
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
    const rows = await api<Message[]>("conversations/" + id);
    if (token === turn.current) {
      setConversationId(id);
      setMessages(rows);
      setDraft("");
      setPage("Conversation");
    }
  }
  function fresh() {
    interrupt();
    setConversationId(crypto.randomUUID());
    setMessages([]);
    setDraft("");
    setPage("Conversation");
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
  return (
    <div className={collapsed ? "shell compact" : "shell"}>
      <aside hidden={collapsed}>
        <strong className="brand">
          <svg viewBox="0 0 44 30" width="42" aria-hidden="true">
            <path
              d="M2 23h40M9 28V4m26 24V4M2 21Q9 17 9 6q13 23 26 0 0 10 7 15"
              fill="none"
              stroke="currentColor"
              strokeWidth="3"
            />
          </svg>{" "}
          RAG Bridge
        </strong>
        <small>Intelligent Knowledge &amp; Voice Platform</small>
        <button onClick={fresh}>＋ New conversation</button>
        <label>
          History
          <input
            placeholder="Search conversations"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </label>
        {list.map((c, i) => (
          <div key={c.id}>
            {(!i || group(list[i - 1]) !== group(c)) && (
              <small>{group(c)}</small>
            )}
            <button
              key={c.id}
              onClick={() => open(c.id).catch((e) => setStatus(String(e)))}
            >
              {c.title}
            </button>
          </div>
        ))}
        <footer>Developed by Rajeev Gandhi</footer>
      </aside>
      <main>
        <button
          className="history-toggle"
          aria-expanded={!collapsed}
          onClick={() => collapse(!collapsed)}
        >
          ☰ History
        </button>
        <nav>
          {["Conversation", "Knowledge Studio", "Voice Live"].map((p) => (
            <button
              key={p}
              aria-pressed={p === page}
              onClick={() => {
                interrupt();
                setPage(p);
              }}
            >
              {p}
            </button>
          ))}
        </nav>
        {page === "Knowledge Studio" ? (
          <section>
            <small>DOCUMENT LIBRARY</small>
            <h1>Knowledge Studio</h1>
            <div
              className="drop"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                if (!busy && !readOnly) void upload(e.dataTransfer.files[0]);
              }}
            >
              <h2>{readOnly ? "Read-only library" : "Add a document"}</h2>
              <p>Drop a PDF, Markdown or text file here.</p>
              <input
                aria-label="Upload document"
                type="file"
                accept=".txt,.md,.pdf"
                disabled={busy || readOnly}
                onChange={(e) => upload(e.target.files?.[0])}
              />
            </div>
            <h3>Processing intensity</h3>
            {["Low", "Medium", "High", "High Precision"].map((p) => (
              <button
                aria-pressed={profile === p}
                key={p}
                onClick={() => setProfile(p)}
              >
                {p}
              </button>
            ))}
            {pulse.length > 0 && (
              <article aria-label="Knowledge Pulse">
                <h3>Knowledge Pulse</h3>
                {pulse.map((e, i) => (
                  <div key={i}>
                    <b>{e.stage}</b> {e.page && "· page " + e.page}{" "}
                    {e.chunks !== undefined && "· " + e.chunks + " segments"}
                    {e.sample && <blockquote>{e.sample}</blockquote>}
                  </div>
                ))}
              </article>
            )}
            {docs.map((d) => (
              <article key={d.id}>
                {d.name}
                <small>{d.chunks} segments</small>
                <button
                  disabled={readOnly || busy}
                  aria-label={"Remove " + d.name}
                  onClick={async () => {
                    if (
                      !confirm(
                        "Remove " + d.name + " from the searchable library?",
                      )
                    )
                      return;
                    try {
                      await api("documents/" + d.id, { method: "DELETE" });
                      await refresh();
                      setMessages((previous) =>
                        previous.map((m) => ({
                          ...m,
                          sources: m.sources.map((s) =>
                            s.id.startsWith(d.id.slice(0, 16) + ":")
                              ? { ...s, available: false }
                              : s,
                          ),
                        })),
                      );
                    } catch (e) {
                      setStatus(String(e));
                    }
                  }}
                >
                  Remove
                </button>
              </article>
            ))}
          </section>
        ) : (
          <section>
            <small>
              {page === "Voice Live"
                ? "RAG BRIDGE LIVE"
                : "KNOWLEDGE WORKSPACE"}
            </small>
            <h1>
              {page === "Voice Live"
                ? "Voice conversation"
                : messages.length
                  ? "Conversation"
                  : "Ask your knowledge base"}
            </h1>
            {!messages.length && (
              <p>Knowledge you can see. Intelligence you can trust.</p>
            )}
            {preview && (
              <article aria-live="off">
                <small>Draft · checking citations</small>
                <p>{preview}</p>
              </article>
            )}
            {messages.map((m) => (
              <article key={m.id} className={m.role}>
                <small>{m.role === "user" ? "You" : m.model}</small>
                {m.role === "assistant" ? (
                  <>
                    <Markdown
                      remarkPlugins={[remarkGfm]}
                      skipHtml
                      disallowedElements={["img"]}
                    >
                      {m.text}
                    </Markdown>
                    <button
                      onClick={() =>
                        navigator.clipboard
                          .writeText(m.text)
                          .then(() => setStatus("Answer copied"))
                          .catch(() => setStatus("Copy unavailable"))
                      }
                    >
                      Copy
                    </button>
                  </>
                ) : (
                  <p>{m.text}</p>
                )}
                {m.sources.map((s, i) => (
                  <details key={s.id}>
                    <summary>
                      S{i + 1} · {s.source} · p. {s.page}
                      {s.available ? "" : " · Source removed"}
                    </summary>
                    <blockquote>{s.passage}</blockquote>
                  </details>
                ))}
              </article>
            ))}
            {page === "Voice Live" && window.speechSynthesis && (
              <details>
                <summary>Playback settings</summary>
                <label>
                  <input
                    type="checkbox"
                    checked={muted}
                    onChange={(e) => {
                      mute(e.target.checked);
                      if (e.target.checked) interrupt();
                    }}
                  />
                  Mute replies
                </label>
                <label>
                  Rate{" "}
                  <input
                    type="range"
                    min=".6"
                    max="1.6"
                    step=".1"
                    value={rate}
                    onChange={(e) => setRate(+e.target.value)}
                  />
                  {rate}×
                </label>
                {voices.length > 0 && (
                  <label>
                    Voice{" "}
                    <select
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
                  </label>
                )}
                {messages.some((m) => m.role === "assistant") && (
                  <button
                    disabled={muted || listening || busy}
                    onClick={() => {
                      interrupt();
                      window.speechSynthesis.speak(
                        speak(
                          messages.filter((m) => m.role === "assistant").at(-1)!
                            .text,
                        ),
                      );
                    }}
                  >
                    Replay answer
                  </button>
                )}
              </details>
            )}
            {page === "Voice Live" && (
              <div
                className="orb"
                data-phase={phase}
                title={phase}
                aria-label={"Voice activity: " + phase}
                style={{
                  transform: "scale(" + String(1 + Math.min(level, 0.5)) + ")",
                }}
              />
            )}
            {configured && BrowserRecognizer && (
              <label>
                Transcription provider{" "}
                <select
                  disabled={busy || listening || cycle.current}
                  value={browserMode ? "browser" : "gemini"}
                  onChange={(e) => setBrowserMode(e.target.value === "browser")}
                >
                  <option value="gemini">Gemini Transcribe Live</option>
                  <option value="browser">Browser recognition</option>
                </select>
              </label>
            )}
            {!configured && !BrowserRecognizer && (
              <p>
                Live transcription needs a supported browser or a configured
                Gemini account.
              </p>
            )}
            <div className="compose">
              <textarea
                aria-label="Question"
                placeholder="Ask about your documents…"
                value={draft}
                readOnly={listening}
                maxLength={2000}
                onChange={(e) => setDraft(e.target.value)}
              />
              <div>
                <button
                  disabled={
                    busy ||
                    (!listening && cycle.current) ||
                    (!cloud && !BrowserRecognizer)
                  }
                  onClick={() =>
                    listening
                      ? session.current?.end()
                      : start(page === "Voice Live")
                  }
                >
                  {listening
                    ? "Finish utterance"
                    : page === "Voice Live"
                      ? "Start voice conversation"
                      : "Dictate"}
                </button>
                {(page === "Voice Live" || busy) && (
                  <button
                    onClick={() => {
                      interrupt();
                      setPhase("interrupted");
                      setStatus("Interrupted");
                    }}
                  >
                    Interrupt
                  </button>
                )}
                <button
                  className="send"
                  disabled={!draft.trim() || busy || listening}
                  onClick={() => ask(draft)}
                >
                  Send ↑
                </button>
              </div>
            </div>
            <label>
              <input
                type="checkbox"
                checked={save}
                onChange={(e) => {
                  setSave(e.target.checked);
                  localStorage.historyMode = e.target.checked ? "on" : "off";
                }}
              />{" "}
              Save history
            </label>
            {selected && (
              <details>
                <summary>Conversation options</summary>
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
                <button onClick={() => change({ pinned: !selected.pinned })}>
                  {selected.pinned ? "Unpin" : "Pin"}
                </button>
                <button onClick={() => download(true)}>Export Markdown</button>
                <button onClick={() => download(false)}>Export JSON</button>
              </details>
            )}
            {selected && (
              <button
                onClick={async () => {
                  if (confirm("Delete this saved conversation?")) {
                    await api("conversations/" + cid, { method: "DELETE" });
                    fresh();
                    await refresh();
                  }
                }}
              >
                Delete conversation
              </button>
            )}
          </section>
        )}
        <p role="status">{status}</p>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
