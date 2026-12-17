import { useState } from "react";
import { Search, Pencil, Trash2, MessageSquare } from "lucide-react";
function day(id) {
  const date = new Date(id),
    today = new Date();
  if (date.toDateString() === today.toDateString()) return "Today";
  today.setDate(today.getDate() - 1);
  return date.toDateString() === today.toDateString()
    ? "Yesterday"
    : date.toLocaleDateString(undefined, { dateStyle: "medium" });
}
export default function History({ chats, active, busy, navigate, setChats }) {
  const [query, search] = useState("");
  const matches = chats.filter((c) =>
    [c.title, ...c.messages.map((m) => m.user || m.answer || m.error)].some(
      (t) => t.toLowerCase().includes(query.trim().toLowerCase()),
    ),
  );
  function rename(c) {
    const title = window.prompt("Rename conversation", c.title)?.trim();
    if (title)
      setChats((list) =>
        list.map((item) => (item.id === c.id ? { ...item, title } : item)),
      );
  }
  function remove(c) {
    if (!window.confirm("Delete “" + c.title + "” from this session?")) return;
    if (active === c.id) navigate(null);
    setChats((list) => list.filter((item) => item.id !== c.id));
  }
  return (
    <>
      <label className="search">
        <Search size={17} />
        <input
          type="search"
          aria-label="Search conversations"
          placeholder="Search conversations"
          value={query}
          onChange={(e) => search(e.target.value)}
        />
      </label>
      <h2 className="caption">Conversations</h2>
      <nav className="flex-1 overflow-auto min-h-24" aria-label="Conversations">
        {!matches.length && (
          <p className="px-3 py-2 text-sm text-slate-500">
            {chats.length ? "No matching chats" : "No conversations yet"}
          </p>
        )}
        {matches.map((c, i) => (
          <div key={c.id}>
            {(!i || day(matches[i - 1].id) !== day(c.id)) && (
              <h3 className="px-3 py-2 text-xs text-slate-500">{day(c.id)}</h3>
            )}
            <div className={"row " + (active === c.id ? "selected" : "")}>
              <button
                disabled={busy}
                className="nav min-w-0"
                onClick={() => navigate(c.id)}
              >
                <MessageSquare size={16} />
                <span className="truncate">{c.title}</span>
              </button>
              <button
                className="icon"
                disabled={busy}
                aria-label={"Rename " + c.title}
                onClick={() => rename(c)}
              >
                <Pencil size={14} />
              </button>
              <button
                className="icon"
                disabled={busy}
                aria-label={"Delete " + c.title}
                onClick={() => remove(c)}
              >
                <Trash2 size={14} />
              </button>
            </div>
          </div>
        ))}
      </nav>
    </>
  );
}
