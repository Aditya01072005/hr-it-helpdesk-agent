import { useState } from "react";
import { Copy, Check, Sparkles } from "lucide-react";
export function Mark() {
  return (
    <span className="mark" aria-hidden="true">
      <Sparkles fill="currentColor" />
    </span>
  );
}
export function CopyButton({ value, label }) {
  const [state, set] = useState("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(String(value));
      set("Copied");
    } catch {
      set("Copy failed");
    }
    setTimeout(() => set(""), 2000);
  }
  return (
    <button
      className="icon text-xs"
      title={label}
      aria-label={state || label}
      onClick={copy}
    >
      {state === "Copied" ? <Check size={16} /> : <Copy size={16} />}
      <span aria-live="polite" className={!state ? "sr-only" : ""}>
        {state}
      </span>
    </button>
  );
}
