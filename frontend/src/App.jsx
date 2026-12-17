import { useEffect, useRef, useState } from "react";
import {
  Moon,
  Sun,
  PanelLeft,
  Plus,
  Ticket,
  Volume2,
  Square,
  X,
  KeyRound,
  ShieldCheck,
} from "lucide-react";
import Chat from "./Chat";
import Tickets from "./Tickets";
import { request } from "./api";
import { useVoice } from "./useVoice";

import History from "./History";
import { Mark } from "./Controls";
function Auth({ close, login }) {
  const modal = useRef(null);
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);
  useEffect(() => {
    modal.current.showModal();
  }, []);
  async function submit(e) {
    e.preventDefault();
    if (checking) return;
    setChecking(true);
    const value = e.currentTarget.elements.token.value.trim();
    try {
      if (!value) throw new Error("Enter your API token.");
      const data = await request(value, "/health");
      if (data.status !== "ok") throw new Error("Service is unavailable.");
      login(value);
    } catch (e) {
      setError(e.message);
      setChecking(false);
    }
  }
  return (
    <dialog
      ref={modal}
      onCancel={(e) => (checking ? e.preventDefault() : close())}
      aria-labelledby="authTitle"
    >
      <form onSubmit={submit} className="grid gap-4">
        <div className="flex items-center justify-between">
          <KeyRound className="text-indigo-600" />
          <button
            type="button"
            aria-label="Close"
            className="icon"
            disabled={checking}
            onClick={close}
          >
            <X />
          </button>
        </div>
        <h2 id="authTitle">Connect to NovaDesk</h2>
        <label>
          API token
          <input
            name="token"
            required
            type="password"
            autoComplete="off"
            placeholder="Enter your demo token"
          />
        </label>
        <p className="text-sm text-slate-500">
          Your token stays in memory until you disconnect or reload this page.
        </p>
        {error && <p role="alert">{error}</p>}
        <button disabled={checking} className="primary">
          {checking ? "Connecting…" : "Connect"}
        </button>
      </form>
    </dialog>
  );
}

export default function App() {
  const [dark, setDark] = useState(() => {
    try {
      return localStorage.getItem("nova-theme") === "dark";
    } catch {
      return false;
    }
  });
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    try {
      localStorage.setItem("nova-theme", dark ? "dark" : "light");
    } catch {
      /* Storage unavailable */
    }
  }, [dark]);
  const [open, setOpen] = useState(() => window.innerWidth >= 768);
  const [mobile, setMobile] = useState(() => window.innerWidth < 768);
  useEffect(() => {
    const media = matchMedia("(max-width:767px)");
    function resize() {
      setMobile(media.matches);
      setOpen(!media.matches);
    }
    media.addEventListener("change", resize);
    return () => media.removeEventListener("change", resize);
  }, []);
  const [token, setToken] = useState("");
  const [auth, setAuth] = useState(false);
  const [offline, setOffline] = useState(false);
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const [chats, setChats] = useState([]);
  const [active, setActive] = useState(null);
  const tickets = active === "tickets";
  const voice = useVoice();
  const connected = Boolean(token);
  const messages = chats.find((c) => c.id === active)?.messages || [];
  useEffect(() => {
    if (!token) return;
    let live = true;
    const timer = setInterval(async () => {
      try {
        await request(token, "/health");
        if (live) setOffline(false);
      } catch (e) {
        if (live) {
          setOffline(true);
          if (e.status === 401 || e.status === 403) setToken("");
        }
      }
    }, 30000);
    return () => {
      live = false;
      clearInterval(timer);
    };
  }, [token]);

  function navigate(id) {
    if (busy) return;
    voice.reset();
    setActive(id);
    if (window.innerWidth < 768) setOpen(false);
  }
  function connect() {
    voice.stop();
    setAuth(true);
  }
  function disconnect() {
    if (
      !window.confirm("Disconnect and clear this session's chats and drafts?")
    )
      return;
    navigate(null);
    setChats([]);
    setToken("");
    setOffline(false);
  }
  async function api(path, body) {
    if (lock.current) return;
    lock.current = true;
    setBusy(true);
    try {
      const data = await request(token, path, body);
      setOffline(false);
      return data;
    } catch (e) {
      setOffline(!e.status);
      if (e.status === 401 || e.status === 403) {
        setToken("");
        connect();
      }
      throw e;
    } finally {
      lock.current = false;
      setBusy(false);
    }
  }
  async function send(text, spoken) {
    if (lock.current || voice.listening) return;
    if (!token) return connect();
    voice.reset();
    const id = active ?? Date.now();
    if (!active) {
      setActive(id);
      setChats((prev) => [{ id, title: text, messages: [] }, ...prev]);
    }
    function append(item) {
      item.time = Date.now();
      setChats((prev) =>
        prev.map((c) =>
          c.id === id ? { ...c, messages: [...c.messages, item] } : c,
        ),
      );
    }
    append({ user: text });
    try {
      const result = await api("/api/chat", { message: text });
      if (
        result.route === "error" ||
        typeof result.answer !== "string" ||
        !Array.isArray(result.sources)
      ) {
        append({
          error: "NovaDesk could not complete that request. Please try later.",
        });
        return;
      }
      append({
        answer: result.answer,
        sources: result.sources,
        blocked: result.blocked,
      });
      if (spoken) voice.speak(result.answer, true);
    } catch (e) {
      append({ error: e.message });
    }
  }
  return (
    <div className="flex h-dvh">
      <>
        {" "}
        {open && (
          <button
            className="fixed inset-0 bg-slate-900/25 z-10 md:hidden"
            aria-label="Dismiss sidebar"
            onClick={() => setOpen(false)}
          />
        )}{" "}
        <aside
          inert={!open}
          className={open ? "" : "closed"}
          onKeyDown={(e) => {
            if (e.key === "Escape") setOpen(false);
          }}
        >
          <div className="flex items-center gap-2.5 mb-7">
            <Mark />
            <div>
              <b className="text-xl tracking-tight">NovaDesk</b>
              <div className="text-xs text-slate-500">
                AI-powered HR &amp; IT Helpdesk
              </div>
            </div>
            <button
              className="icon md:hidden"
              aria-label="Close sidebar"
              onClick={() => setOpen(false)}
            >
              <X />
            </button>
          </div>
          <button
            disabled={busy}
            className="primary"
            onClick={() => navigate(null)}
          >
            <Plus />
            New Chat
          </button>
          <button
            disabled={busy}
            className={"nav mt-3 " + (tickets ? "selected" : "")}
            onClick={() => navigate("tickets")}
          >
            <Ticket />
            Tickets
          </button>
          <History
            chats={chats}
            active={active}
            busy={busy}
            navigate={navigate}
            setChats={setChats}
          />
          <div className="border-t border-slate-200 pt-4">
            <button
              className="nav"
              role="switch"
              aria-checked={dark}
              onClick={() => setDark(!dark)}
            >
              {dark ? <Sun /> : <Moon />} Dark mode
              <span className="switch" />
            </button>
            <button
              className="nav"
              role="switch"
              aria-checked={voice.auto}
              onClick={voice.toggle}
            >
              <Volume2 />
              Voice responses
              <span className="switch" />
            </button>
            <p className="flex items-center gap-2 text-xs text-slate-500 mt-4 px-3">
              <span
                className={
                  "dot " + (offline ? "offline" : connected ? "online" : "")
                }
              />
              {offline ? "Offline" : connected ? "Connected" : "Disconnected"}
            </p>
            <p className="flex items-center gap-2 text-xs text-slate-500 mt-3 px-3">
              <ShieldCheck size={15} />
              Chats stay in this session
            </p>
          </div>
        </aside>
      </>
      <main inert={mobile && open} className="min-w-0 flex-1 flex flex-col">
        <header>
          <button
            className="icon"
            aria-label="Toggle sidebar"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            <PanelLeft />
          </button>
          <strong className="text-sm border-l border-slate-200 pl-4">
            {tickets ? "Tickets" : "NovaDesk Assistant"}
          </strong>
          <div className="ml-auto flex items-center gap-2">
            {voice.speaking && (
              <button
                className="icon"
                aria-label="Stop speaking"
                onClick={voice.stop}
              >
                <Square fill="currentColor" />{" "}
                <span className="hidden sm:inline">Stop</span>
              </button>
            )}
            <button
              className="connection"
              disabled={busy || voice.listening}
              title={
                connected
                  ? "Disconnect and clear conversations"
                  : "Connect with API token"
              }
              onClick={connected ? disconnect : connect}
            >
              <span
                className={
                  connected && !offline
                    ? "bg-emerald-500"
                    : offline
                      ? "bg-orange-500"
                      : "bg-slate-400"
                }
              />
              {offline ? "Offline" : connected ? "Connected" : "Connect"}
            </button>
          </div>
        </header>
        {tickets ? (
          <Tickets
            api={api}
            busy={busy}
            connected={connected}
            connect={connect}
          />
        ) : (
          <Chat
            key={active}
            messages={messages}
            busy={busy}
            voice={voice}
            send={send}
          />
        )}
      </main>
      {auth && (
        <Auth
          close={() => setAuth(false)}
          login={(value) => {
            setToken(value);
            setOffline(false);
            setAuth(false);
          }}
        />
      )}
    </div>
  );
}


