"use client";
import { useEffect, useRef, useState } from "react";

type Citation = { n: number; title: string; heading: string; url: string };
type Reply = { conversation_id: string; text: string; decision: "answered" | "handoff"; lang: string; citations: Citation[];
  score: number | null; ticket_id: string | null; latency_ms: number };
type Msg = { role: "you" | "bot"; text: string; reply?: Reply };

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// Models write **bold** for UI names and `code` for commands; show them as such, never as raw marks. No HTML is injected.
function Inline({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g).map((t, i) =>
        /^\*\*[^*\n]+\*\*$/.test(t) ? <strong key={i}>{t.slice(2, -2)}</strong>
        : /^`[^`\n]+`$/.test(t) ? <code key={i} className="rounded bg-zinc-200 px-1 font-mono text-[12px]">{t.slice(1, -1)}</code>
        : t,
      )}
    </>
  );
}

function Body({ m }: { m: Msg }) {
  const parts = m.text.split(/(\[\d+\])/g);
  const byN = new Map((m.reply?.citations || []).map((c) => [c.n, c]));
  return (
    <span className="whitespace-pre-wrap">
      {parts.map((p, i) => {
        const n = /^\[(\d+)\]$/.exec(p)?.[1];
        const c = n ? byN.get(Number(n)) : undefined;
        return c ? <a key={i} href={c.url} target="_blank" rel="noreferrer" className="mx-0.5 rounded bg-blue-50 px-1 text-xs font-medium text-blue-700 hover:underline">{n}</a> : <span key={i}><Inline text={p} /></span>;
      })}
    </span>
  );
}

export default function ChatWidget() {
  const [open, setOpen] = useState(true);
  const [msgs, setMsgs] = useState<Msg[]>([{ role: "bot", text: "Hi! Ask me anything about your account, issues, merge requests or pipelines." }]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const conv = useRef<string | null>(null);
  const end = useRef<HTMLDivElement>(null);
  useEffect(() => {
    end.current?.scrollIntoView({ behavior: "smooth" });
  }, [msgs, busy]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setMsgs((m) => [...m, { role: "you", text }]);
    setInput("");
    setBusy(true);
    try {
      const r = await fetch(`${API}/chat`, { method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ message: text, conversation_id: conv.current }) });
      const reply: Reply = await r.json();
      conv.current = reply.conversation_id;
      setMsgs((m) => [...m, { role: "bot", text: reply.text, reply }]);
    } catch {
      setMsgs((m) => [...m, { role: "bot", text: "Connection problem. Please try again." }]);
    } finally {
      setBusy(false);
    }
  }

  if (!open) return (
    <button onClick={() => setOpen(true)} className="fixed bottom-6 right-6 rounded-full bg-[var(--brand)] px-5 py-3 text-sm font-medium text-white shadow-lg">Ask support</button>
  );
  return (
    <div className="fixed bottom-6 right-6 flex h-[620px] w-[400px] flex-col overflow-hidden rounded-xl border border-zinc-200 bg-white shadow-2xl">
      <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-3">
        <div><div className="text-sm font-semibold">Support assistant</div><div className="text-xs text-zinc-500">Answers from the help center · any language</div></div>
        <button onClick={() => setOpen(false)} className="text-zinc-400 hover:text-zinc-700" aria-label="Close">✕</button>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4 text-sm">
        {msgs.map((m, i) => (
          <div key={i} className={m.role === "you" ? "flex justify-end" : ""}>
            <div className={m.role === "you" ? "max-w-[85%] rounded-lg bg-[var(--brand)] px-3 py-2 text-white" : "max-w-[92%] rounded-lg bg-zinc-100 px-3 py-2"}>
              <Body m={m} />
              {m.reply?.decision === "answered" && (
                <div className="mt-2 border-t border-zinc-200 pt-2">
                  {m.reply.citations.map((c) => (
                    <a key={c.n} href={c.url} target="_blank" rel="noreferrer" className="block truncate text-xs text-blue-700 hover:underline">[{c.n}] {c.heading}</a>
                  ))}
                  <div className="mt-1 flex items-center gap-2 text-[11px] text-zinc-500">
                    <span className="rounded bg-emerald-100 px-1.5 py-0.5 font-medium text-emerald-800">score {m.reply.score?.toFixed(2)}</span>
                    <span>{(m.reply.latency_ms / 1000).toFixed(1)} s</span>
                    <button onClick={() => send("I want to talk to a person")} className="ml-auto text-zinc-600 underline">Talk to a person</button>
                  </div>
                </div>
              )}
              {m.reply?.decision === "handoff" && (
                <div className="mt-2 text-[11px]"><span className="rounded bg-amber-100 px-1.5 py-0.5 font-medium text-amber-800">handed to support · ticket {m.reply.ticket_id}</span></div>
              )}
            </div>
          </div>
        ))}
        {busy && <div className="w-16 rounded-lg bg-zinc-100 px-3 py-2 text-zinc-500">···</div>}
        <div ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(input); }} className="flex gap-2 border-t border-zinc-200 p-3">
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Type your question" className="flex-1 rounded-md border border-zinc-300 px-3 py-2 text-sm outline-none focus:border-[var(--brand)]" />
        <button disabled={busy} className="rounded-md bg-[var(--brand)] px-4 py-2 text-sm font-medium text-white disabled:opacity-50">Send</button>
      </form>
    </div>
  );
}
