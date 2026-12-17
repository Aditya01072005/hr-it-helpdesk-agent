import { useEffect, useState, useLayoutEffect, useRef } from "react";
import {
  ArrowUp,
  ArrowDown,
  X,
  CalendarDays,
  House,
  KeyRound,
  Monitor,
  Mic,
  Square,
  Volume2,
  FileText,
  ChevronDown,
  ArrowUpRight,
} from "lucide-react";

import { Mark, CopyButton } from "./Controls";
const suggestions = [
  [
    CalendarDays,
    "See your remaining time off",
    "Check leave balance",
    "What is my leave balance?",
    "bg-indigo-50 text-indigo-600",
  ],
  [
    House,
    "Explore remote work guidelines",
    "Work from home policy",
    "What is the work from home policy?",
    "bg-teal-50 text-teal-700",
  ],
  [
    KeyRound,
    "Get step-by-step instructions",
    "Reset password",
    "How can I reset my password?",
    "bg-amber-50 text-amber-700",
  ],
  [
    Monitor,
    "View equipment assigned to you",
    "My assigned devices",
    "List my assigned devices",
    "bg-sky-50 text-sky-700",
  ],
];

function Welcome({ suggest }) {
  const hour = new Date().getHours();
  return (
    <section className="welcome m-auto w-full max-w-[780px] px-5 text-center">
      <div className="halo">
        <Mark />
      </div>
      <p className="greeting">
        Good {hour < 12 ? "morning" : hour < 18 ? "afternoon" : "evening"}
      </p>
      <h1>How can I help you today?</h1>
      <div className="grid sm:grid-cols-2 gap-3.5 mt-8">
        {suggestions.map(([Icon, subtitle, title, text, color]) => (
          <button className="suggest" key={title} onClick={() => suggest(text)}>
            <span className={"rounded-xl p-3 " + color}>
              <Icon />
            </span>
            <span>
              {title}
              <small>{subtitle}</small>
            </span>
            <ArrowUpRight className="ml-auto text-slate-400" size={16} />
          </button>
        ))}
      </div>
    </section>
  );
}

function Message({ item, voice }) {
  const stamp = (
    <time>
      {new Date(item.time).toLocaleTimeString(undefined, {
        hour: "2-digit",
        minute: "2-digit",
      })}
    </time>
  );
  if (item.user)
    return (
      <div className="entry text-right">
        <div className="user bubble text-left">{item.user}</div>
        {stamp}
      </div>
    );
  if (item.error) return <p role="alert">{item.error}</p>;
  return (
    <article className="entry flex gap-3">
      <Mark />
      <div className="min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <strong>NovaDesk</strong>
          {stamp}
          <CopyButton value={item.answer} label="Copy answer" />
          <button
            className="icon"
            aria-label={voice.speaking ? "Stop speaking" : "Read answer aloud"}
            disabled={voice.listening}
            onClick={
              voice.speaking ? voice.stop : () => voice.speak(item.answer)
            }
          >
            {voice.speaking ? <Square size={16} /> : <Volume2 size={16} />}
          </button>
        </div>
        <div className="bubble">{item.answer}</div>
        {item.sources.length > 0 && (
          <details className="group mt-2 text-sm text-slate-600">
            <summary className="inline-flex cursor-pointer items-center gap-1 rounded-lg bg-slate-100 px-3 py-1.5 font-medium hover:bg-indigo-50">
              Sources ({item.sources.length})
              <ChevronDown size={15} className="group-open:rotate-180" />
            </summary>
            {item.sources.map((s, i) => (
              <div className="source mt-2 flex items-center gap-2" key={i}>
                <FileText className="shrink-0" />
                {[s.file, s.policy_id, s.section].filter(Boolean).join(" · ")}
              </div>
            ))}
          </details>
        )}
      </div>
    </article>
  );
}

export default function Chat({ messages, busy, voice, send }) {
  const [away, setAway] = useState(false);
  const end = useRef(null);
  const input = useRef(null);
  const { draft, edit, listening, spoken, notice } = voice;
  useLayoutEffect(() => {
    const el = input.current;
    el.style.height = "auto";
    el.style.height = el.scrollHeight + "px";
  }, [draft]);
  const invalid = busy || listening || !draft.trim() || draft.length > 500;
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, busy]);
  function submit() {
    if (!invalid) send(draft.trim(), spoken);
  }
  return (
    <>
      <div
        className="scroll flex flex-col"
        onScroll={({ currentTarget: t }) =>
          setAway(t.scrollHeight - t.scrollTop - t.clientHeight > 90)
        }
      >
        {!messages.length ? (
          <Welcome
            suggest={(text) => {
              if (listening) return;
              voice.reset();
              edit(text);
              input.current.focus();
            }}
          />
        ) : (
          <div
            role="log"
            className="mx-auto w-full max-w-3xl p-5 sm:p-8 space-y-6"
          >
            {messages.map((item, i) => (
              <Message key={i} item={item} voice={voice} />
            ))}
            {busy && (
              <div
                className="flex items-center gap-2 text-indigo-600"
                role="status"
              >
                <Mark />
                <span className="typing">
                  <i />
                  <i />
                  <i />
                </span>{" "}
                Processing…
              </div>
            )}
            <div ref={end} />
          </div>
        )}
      </div>
      <footer className="relative mx-auto w-full max-w-3xl shrink-0 px-4 pb-4">
        {away && (
          <button
            className="jump icon"
            aria-label="Scroll to bottom"
            onClick={() => end.current?.scrollIntoView({ block: "end" })}
          >
            <ArrowDown />
          </button>
        )}
        <div role="status" className="text-center text-sm mb-2 text-indigo-700">
          {notice ||
            (listening ? (
              <>
                {voice.phase === "Listening" && (
                  <span className="wave">
                    <i />
                    <i />
                    <i />
                    <i />
                    <i />
                  </span>
                )}
                {voice.phase}…
              </>
            ) : voice.speaking ? (
              "Speaking…"
            ) : spoken ? (
              "Review your transcript, then send."
            ) : (
              ""
            ))}
          {(listening || spoken) && (
            <button
              onClick={voice.cancel}
              className="inline-flex items-center ml-2"
            >
              <X size={14} />
              Cancel
            </button>
          )}
          {draft.length >= 450 && <span> {draft.length}/500</span>}
        </div>
        <div className={"composer " + (listening ? "listening" : "")}>
          <textarea
            ref={input}
            rows={1}
            maxLength={500}
            value={draft}
            readOnly={listening || busy}
            aria-label="Message NovaDesk"
            placeholder={
              listening ? "Listening…" : "Ask NovaDesk anything about HR or IT…"
            }
            onChange={(e) => edit(e.target.value)}
            onKeyDown={(e) => {
              if (
                e.key === "Enter" &&
                !e.shiftKey &&
                !e.nativeEvent.isComposing
              ) {
                e.preventDefault();
                submit();
              }
            }}
          />
          <button
            className="icon mic"
            disabled={busy || (voice.phase === "Processing" && listening)}
            onClick={voice.mic}
            aria-label={listening ? "Stop listening" : "Start voice input"}
          >
            {listening ? <Square fill="currentColor" /> : <Mic />}
          </button>
          <button
            className="primary send"
            aria-label="Send message"
            disabled={invalid}
            onClick={submit}
          >
            <ArrowUp size={21} />
          </button>
        </div>
        <p className="text-center text-xs text-slate-500 mt-3">
          NovaDesk can make mistakes. Verify important details.
        </p>
      </footer>
    </>
  );
}


