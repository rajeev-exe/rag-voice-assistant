export type Chat = {
  id: string;
  title: string;
  updated: string;
  pinned: number;
};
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
export type Doc = { id: string; document_id:string; name: string; chunks: number };
interface Props {
  panel: string;
  fresh: () => void;
  search: string;
  setSearch: (s: string) => void;
  list: Chat[];
  cid: string;
  open: (id: string) => void;
  docs: Doc[];
  readOnly: boolean;
  removeDoc: (d: Doc) => void;
  busy: boolean;
  attach: () => void;
  setPanel: (s: string) => void;
}
export function Sidebar({
  panel,
  fresh,
  search,
  setSearch,
  list,
  cid,
  open,
  docs,
  readOnly,
  removeDoc,
  busy,
  attach,
  setPanel,
}: Props) {
  return (
    <aside inert={!!panel}>
      <button className="new" onClick={fresh}>
        ＋ New Chat
      </button>
      <input
        placeholder="Search chats"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      <div className="history">
        {list.map((c, i) => (
          <div key={c.id}>
            {(!i || group(list[i - 1]) !== group(c)) && <h5>{group(c)}</h5>}
            <button aria-current={c.id === cid} onClick={() => open(c.id)}>
              {c.title}
            </button>
          </div>
        ))}
      </div>
      <h5>Documents</h5>
      <div className="docs">
        {docs.map((d) => (
          <div key={d.id}>
            <span title={d.name}>▤ {d.name}</span>
            <button
              disabled={readOnly}
              aria-label={"Remove " + d.name}
              onClick={() => removeDoc(d)}
            >
              ×
            </button>
          </div>
        ))}
      </div>
      <button disabled={busy || readOnly} onClick={attach}>
        ＋ Add Document
      </button>
      <footer>
        {["Evaluation Lab","Comparison Lab", "Developer", "Reader", "Settings"].map((p) => (
          <button key={p} onClick={() => setPanel(p)}>
            {p}
          </button>
        ))}
      </footer>
    </aside>
  );
}
