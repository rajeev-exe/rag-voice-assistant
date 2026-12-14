import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { useState } from "react";
export type Source = {
  id: string;
  source: string;
  page: number;
  passage: string;
  available: boolean;
  rank?: number;
  score?: number;
  method?: string;
};
export type Message = {
  id: string;
  text: string;
  role: string;
  model: string;
  provider?: string;
  sources: Source[];
  feedback?: number;
};
export function Answer({
  m,
  show,
  speak,
  retry,
  disabled,
}: {
  m: Message;
  show: (s: Source) => void;
  speak: () => void;
  retry: () => void;
  disabled: boolean;
}) {
  const [vote, setVote] = useState(m.feedback || 0),
    [notice, status] = useState("");
  const cite = (s: Source, i: number) => (
    <button
      className="chip"
      aria-label={"Source S" + i}
      onClick={() => show(s)}
    >
      S{i}
      <span role="tooltip">
        {s.source} · p. {s.page}
        <br />
        {s.passage.slice(0, 180)}
      </span>
    </button>
  );
  async function feedback(value: number) {
    const next = value === vote ? 0 : value;
    const response = await fetch("/api/messages/" + m.id + "/feedback", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(next),
    });
    if (response.ok) setVote(next);
    else status("Feedback unavailable");
  }
  return (
    <article className="assistant">
      <Markdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        disallowedElements={["img"]}
        components={{
          a: ({ href, children }) => {
            const match = /^#evidence-(\d+)$/.exec(href || "");
            const n = Number(match?.[1]);
            return n && m.sources[n - 1] ? (
              cite(m.sources[n - 1], n)
            ) : (
              <a href={href}>{children}</a>
            );
          },
        }}
      >
        {m.text.replace(/\[S(\d+)\]/g, "[S$1](#evidence-$1)")}
      </Markdown>
      <div className="actions">
        <button
          title="Copy answer"
          onClick={() =>
            navigator.clipboard
              .writeText(m.text)
              .then(() => status("Copied"))
              .catch(() => status("Copy unavailable"))
          }
        >
          ⧉
        </button>
        {window.speechSynthesis && (
          <>
            <button title="Speak aloud" disabled={disabled} onClick={speak}>
              ▷
            </button>
            <button
              title="Stop speaking"
              onClick={() => window.speechSynthesis.cancel()}
            >
              ■
            </button>
          </>
        )}
        <button title="Regenerate" disabled={disabled} onClick={retry}>
          ↻
        </button>
        {m.sources.length > 0 && (
          <button
            title="View cited passage"
            onClick={() =>
              show(m.sources[Number(/\[S(\d+)\]/.exec(m.text)?.[1] || 1) - 1])
            }
          >
            §
          </button>
        )}
        <button
          aria-pressed={vote === 1}
          title="Helpful"
          onClick={() => feedback(1)}
        >
          ＋
        </button>
        <button
          title="Not helpful"
          aria-pressed={vote === -1}
          onClick={() => feedback(-1)}
        >
          −
        </button>
        <button
          title="Model information"
          onClick={() =>
            status([m.provider, m.model].filter(Boolean).join(" · "))
          }
        >
          ⓘ
        </button>
        <small>{notice}</small>
      </div>
    </article>
  );
}
