import { useEffect, useRef, useState } from "react";

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const synth = window.speechSynthesis;
const errors = {
  "not-allowed": "Allow microphone access in your browser settings.",
  "service-not-allowed": "Speech recognition is disabled in this browser.",
  "audio-capture": "No microphone available. Check your input device.",
  "no-speech": "No speech detected. Please try again.",
  network: "Voice recognition could not connect. Try typing instead.",
};

export function useVoice() {
  const original = useRef("");
  const [phase, setPhase] = useState("");
  const recorder = useRef(null);
  const utterance = useRef(null);
  const enabled = useRef(Boolean(synth));
  const [auto, setAuto] = useState(Boolean(synth));
  const [speaking, setSpeaking] = useState(false);
  const [listening, setListening] = useState(false);
  const [notice, setNotice] = useState("");
  const [draft, setDraft] = useState("");
  const [spoken, setSpoken] = useState(false);

  function stop() {
    utterance.current = null;
    synth?.cancel();
    setSpeaking(false);
  }
  function speak(answer, automatic = false) {
    if (/^\s*(?:\{|\[\s*[{"]|\x60{3})/.test(answer)) return;
    if (recorder.current || (automatic && !enabled.current)) return;
    if (!synth)
      return setNotice("Speech playback is unavailable in this browser.");
    stop();
    const speech = new SpeechSynthesisUtterance(answer);
    speech.lang = "en-IN";
    speech.onend = speech.onerror = (event) => {
      if (utterance.current !== speech) return;
      utterance.current = null;
      setSpeaking(false);
      if (event.error) setNotice("Playback failed. Try replaying the answer.");
    };
    utterance.current = speech;
    speech.onstart = () => {
      if (utterance.current === speech) setSpeaking(true);
    };
    synth.speak(speech);
  }
  function toggle() {
    if (!synth)
      return setNotice("Speech playback is unavailable in this browser.");
    enabled.current = !enabled.current;
    setAuto(enabled.current);
    if (!enabled.current) stop();
  }
  function edit(value) {
    setDraft(value);
    if (!value.trim()) setSpoken(false);
    setNotice("");
  }
  function mic() {
    if (recorder.current) {
      setPhase("Processing");
      recorder.current.stop();
      return;
    }
    stop();
    if (!Recognition)
      return setNotice(
        "Voice input is unavailable. Try Chrome or Edge, or type your message.",
      );
    if (!spoken) original.current = draft;
    const recognition = new Recognition();
    recorder.current = recognition;
    recognition.lang = "en-IN";
    recognition.interimResults = true;
    recognition.continuous = false;
    let transcript = "";
    let failed = false;
    setNotice("");
    setListening(true);
    setPhase("Starting microphone");
    recognition.onstart = () => {
      if (recorder.current === recognition) setPhase("Listening");
    };
    recognition.onspeechend = () => {
      if (recorder.current === recognition) setPhase("Processing");
    };
    recognition.onresult = (event) => {
      if (recorder.current !== recognition) return;
      transcript = Array.from(event.results, (r) => r[0].transcript)
        .join(" ")
        .trim();
      setDraft([draft.trim(), transcript].filter(Boolean).join(" "));
      setSpoken(spoken || Boolean(transcript));
    };
    recognition.onerror = (event) => {
      if (recorder.current !== recognition) return;
      failed = true;
      setNotice(
        errors[event.error] ||
          "Voice input failed. Try again or type a message.",
      );
    };
    recognition.onend = () => {
      if (recorder.current !== recognition) return;
      recorder.current = null;
      setListening(false);
      if (!failed && !transcript) setNotice(errors["no-speech"]);
    };
    try {
      recognition.start();
    } catch {
      recognition.onerror({});
      recognition.onend();
    }
  }
  function reset() {
    const active = recorder.current;
    recorder.current = null;
    active?.abort();
    setListening(false);
    stop();
    edit("");
  }
  useEffect(
    () => () => {
      recorder.current?.abort();
      synth?.cancel();
    },
    [],
  );
  return {
    phase,
    cancel() {
      reset();
      edit(original.current);
    },
    draft,
    edit,
    spoken,
    listening,
    mic,
    speak,
    stop,
    speaking,
    auto,
    toggle,
    notice,
    reset,
  };
}
