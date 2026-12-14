import { useEffect, useState } from "react";
import { ReaderCode } from "./ReaderCode";
import Markdown from "react-markdown";
export default function Reader() {
  const [chapters, list] = useState<string[]>([]),
    [id, select] = useState(""),
    [query, search] = useState(""),
    [body, read] = useState("");
  useEffect(() => {
    fetch("/api/reader")
      .then((r) => r.json())
      .then((items: string[]) => {
        list(items);
        select(items[0]);
      })
      .catch(() => read("Chapters unavailable."));
  }, []);
  useEffect(() => {
    let active = true;
    if (id)
      fetch("/api/reader/" + encodeURIComponent(id))
        .then((r) => r.json())
        .then((text) => {
          if (active) read(text);
        })
        .catch(() => {
          if (active) read("Chapter unavailable.");
        });
    return () => {
      active = false;
    };
  }, [id]);
  const index = chapters.indexOf(id);
  return (
    <>
      <input
        placeholder="Search chapters"
        value={query}
        onChange={(e) => search(e.target.value)}
      />
      <select
        aria-label="Chapter"
        value={id}
        onChange={(e) => select(e.target.value)}
      >
        {chapters
          .filter((c) => c.toLowerCase().includes(query.toLowerCase()))
          .map((c) => (
            <option key={c}>{c}</option>
          ))}
      </select>
      <Markdown components={{ code: ReaderCode }}>{body}</Markdown>
      <button disabled={index < 1} onClick={() => select(chapters[index - 1])}>
        Previous
      </button>
      <button
        disabled={index >= chapters.length - 1}
        onClick={() => select(chapters[index + 1])}
      >
        Next
      </button>
    </>
  );
}
