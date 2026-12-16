import { useEffect, useRef } from "react";
import {
  ArrowUp,
  AudioLines,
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
  LoaderCircle,
} from "lucide-react";

const suggestions = [
  [
    CalendarDays,
    "Check leave balance",
    "What is my leave balance?",
    "bg-indigo-50 text-indigo-600",
  ],
  [
    House,
    "Work from home policy",
    "What is the work from home policy?",
    "bg-teal-50 text-teal-700",
  ],
  [
    KeyRound,
    "Reset password",
    "How can I reset my password?",
    "bg-amber-50 text-amber-700",
  ],
  [
    Monitor,
    "My assigned devices",
    "List my assigned devices",
    "bg-sky-50 text-sky-700",
  ],
];

function Welcome({ suggest }) {
  return (
    <section className="welcome m-auto w-full max-w-[680px] px-5 text-center">
      <div className="signal" aria-hidden="true">
        {Array.from({ length: 39 }, (_, i) => (
          <i
            key={i}
            style={{
              height:
                4 +
                Math.sin(i * 1.65) ** 2 *
                  37 *
                  Math.sin((i * Math.PI) / 38) ** 2,
              opacity: 1 - Math.abs(i - 19) / 20,
            }}
          />
        ))}
        <span>
          <AudioLines />
        </span>
      </div>
      <h1>How can I help today?</h1>
      <p className="mt-2 text-slate-500">
        Ask about HR policies, your work details, or IT support.
      </p>
      <div className="grid sm:grid-cols-2 gap-3 mt-5">
        {suggestions.map(([Icon, title, text, color]) => (
          <button className="suggest" key={title} onClick={() => suggest(text)}>
            <span className={"rounded-xl p-3 " + color}>
              <Icon />
            </span>
            {title}
            <ArrowUpRight className="ml-auto text-slate-400" size={16} />
          </button>
        ))}
      </div>
    </section>
  );
}

function Message({ item, voice }) {
  if (item.user) return <div className="user bubble">{item.user}</div>;
  if (item.error) return <p role="alert">{item.error}</p>;
  return (
    <article className="flex gap-3">
      <span className="mark shrink-0">
        <AudioLines />
      </span>
      <div className="min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <strong>NovaDesk</strong>
          <button
            className="icon"
            aria-label="Read answer aloud"
            disabled={voice.listening}
            onClick={() => voice.speak(item.answer)}
          >
            <Volume2 size={16} />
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
              <div className="mt-2 flex items-center gap-2" key={i}>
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
  const end = useRef(null);
  const input = useRef(null);
  const { draft, edit, listening, spoken, notice } = voice;
  const invalid = busy || listening || !draft.trim() || draft.length > 500;
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, busy]);
  function submit() {
    if (!invalid) send(draft.trim(), spoken);
  }
  return (
    <>
      <div className="scroll flex flex-col">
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
                <LoaderCircle className="animate-spin" /> NovaDesk is working…
              </div>
            )}
            <div ref={end} />
          </div>
        )}
      </div>
      <footer className="mx-auto w-full max-w-3xl shrink-0 px-4 pb-4">
        <div role="status" className="text-center text-sm mb-2 text-indigo-700">
          {notice ||
            (listening
              ? "Listening in English (India)… Tap stop to review."
              : spoken
                ? "Review your transcript, then send."
                : "")}
          {draft.length >= 450 && <span> {draft.length}/500</span>}
        </div>
        <div className={"composer " + (listening ? "listening" : "")}>
          <button
            className="icon"
            disabled={busy}
            onClick={voice.mic}
            aria-label={listening ? "Stop listening" : "Start voice input"}
          >
            {listening ? <Square fill="currentColor" /> : <Mic />}
          </button>
          <textarea
            ref={input}
            rows={1}
            maxLength={500}
            value={draft}
            readOnly={listening}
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
