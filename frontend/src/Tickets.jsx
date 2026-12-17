import { useState } from "react";
import { Search, TicketPlus } from "lucide-react";

import { CopyButton } from "./Controls";
export default function Tickets({ api, busy, connected, connect }) {
  const [creating, setCreating] = useState(true);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  async function submit(event, create) {
    event.preventDefault();
    if (busy) return;
    if (!connected) return connect();
    const form = event.currentTarget;
    const fields = Object.fromEntries(new FormData(form));
    setError("");
    setResult(null);
    try {
      const data = create
        ? await api("/api/tickets", fields)
        : await api("/api/tickets/" + Number(fields.id));
      setResult({ ...data, create });
      if (create) form.reset();
    } catch (e) {
      setError(e.message);
    }
  }
  return (
    <div className="scroll">
      <section className="tickets mx-auto max-w-2xl p-5 sm:p-10">
        <h1>Tickets</h1>
        <p className="mt-2 text-slate-500">
          Track a request or get help from HR and IT.
        </p>
        <div className="tabs">
          {[true, false].map((create) => (
            <button
              key={String(create)}
              disabled={busy}
              aria-pressed={create === creating}
              onClick={() => {
                if (create !== creating) {
                  setCreating(create);
                  setError("");
                  setResult(null);
                }
              }}
            >
              {create ? (
                <>
                  <TicketPlus />
                  Create Ticket
                </>
              ) : (
                <>
                  <Search />
                  Track Ticket
                </>
              )}
            </button>
          ))}
        </div>
        <form
          hidden={creating}
          className="panel"
          onSubmit={(e) => submit(e, false)}
        >
          <label htmlFor="id">Check ticket status</label>
          <div className="flex gap-2 mt-3">
            <input
              id="id"
              name="id"
              placeholder="Ticket ID"
              type="number"
              min="1"
              max="2147483647"
              required
            />
            <button className="primary" disabled={busy}>
              <Search /> Check
            </button>
          </div>
        </form>
        {error && <p role="alert">{error}</p>}
        {result && (
          <div
            role="status"
            className="receipt flex flex-wrap items-center gap-2 my-4 rounded-xl p-4"
          >
            {result.create && <strong>Ticket created</strong>}
            {result.category} ticket #{result.ticket_id}{" "}
            <CopyButton label="Copy ticket ID" value={result.ticket_id} />
            <span className="badge">{result.status}</span>
          </div>
        )}
        <form
          hidden={!creating}
          className="panel grid gap-4"
          onSubmit={(e) => submit(e, true)}
        >
          <label>
            Category
            <select name="category" required defaultValue="">
              <option value="" disabled>
                Select a team
              </option>
              <option>HR</option>
              <option>IT</option>
            </select>
          </label>
          <label>
            Subject
            <input
              name="subject"
              required
              maxLength={200}
              pattern=".*\S.*"
              placeholder="Briefly describe the issue"
            />
          </label>
          <label>
            Description
            <textarea
              name="description"
              required
              maxLength={500}
              rows={4}
              onChange={(e) =>
                e.target.setCustomValidity(
                  e.target.value.trim() ? "" : "Enter a description.",
                )
              }
              placeholder="Include relevant details, up to 500 characters."
            />
          </label>
          <p className="text-sm text-slate-500">
            Leave out credentials and personal information.
          </p>
          <button className="primary justify-self-start" disabled={busy}>
            {busy ? "Please wait…" : "Submit ticket"}
          </button>
        </form>
      </section>
    </div>
  );
}
