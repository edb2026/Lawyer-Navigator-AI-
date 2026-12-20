"use client";
import { useEffect, useRef, useState } from "react";
import AttorneyCard from "@/components/AttorneyCard";
import { Column, Courthouse, Divider, Gavel, Scales, Shield } from "@/components/Icons";
import { api, getCompare, toggleCompare, type Card, type ChatReply } from "@/lib/api";

type Msg = { role: "user" | "assistant"; text: string };

const CATEGORIES = ["Car accident", "Immigration", "Divorce or custody", "Criminal charge",
  "Problem at work", "Landlord / tenant", "Debt / bankruptcy", "Will or estate"];

export default function Home() {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [reply, setReply] = useState<ChatReply | null>(null);
  const [sid, setSid] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [results, setResults] = useState<Card[]>([]);
  const [compare, setCompare] = useState<string[]>([]);
  const [listening, setListening] = useState(false);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => setCompare(getCompare()), []);
  useEffect(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), [msgs, results]);

  async function send(text: string) {
    if (!text.trim() || busy) return;
    setMsgs((m) => [...m, { role: "user", text }]);
    setInput("");
    setBusy(true);
    try {
      const r = await api.chat(text, sid);
      setSid(r.session_id);
      setReply(r);
      setMsgs((m) => [...m, { role: "assistant", text: r.message }]);
      if (r.results) setResults(r.results);
    } catch {
      setMsgs((m) => [...m, { role: "assistant", text: "Sorry — something went wrong. Please try again." }]);
    } finally {
      setBusy(false);
    }
  }

  function voice() {
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) { alert("Voice input is not supported in this browser."); return; }
    const rec = new SR();
    rec.lang = "en-US";
    rec.onresult = (e: any) => setInput((p) => (p ? p + " " : "") + e.results[0][0].transcript);
    rec.onend = () => setListening(false);
    setListening(true);
    rec.start();
  }

  const started = msgs.length > 0;

  return (
    <>
      {!started && (
        <section className="hero">
          <Courthouse className="courthouse" />
          <Scales size={72} className="emblem" />
          <div className="eyebrow">Washington State · Verified attorneys</div>
          <h1>What legal issue can we <span className="gold-text">help you with?</span></h1>
          <p className="muted">Describe it in your own words. We&apos;ll ask a few questions, then show Washington
            attorneys with verified license status, discipline records and reviews — every fact linked to its source.</p>
          <div className="trust">
            <span><Shield /> License checked with the State Bar</span>
            <span><Gavel size={18} /> Official discipline records</span>
            <span><Column size={18} /> Sources for every fact</span>
          </div>
          <div className="chips">
            {CATEGORIES.map((c) => <button key={c} className="chip" onClick={() => send(`I need help with: ${c}`)}>{c}</button>)}
          </div>
        </section>
      )}

      <section className="chat">
        {msgs.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            {m.role === "assistant" && <Scales size={20} className="who" />}
            <div>{m.text.split("\n\n").map((p, j) => <p key={j} dangerouslySetInnerHTML={{ __html: md(p) }} />)}</div>
          </div>
        ))}

        {reply?.emergency_resources?.length ? (
          <div className="emergency">
            {reply.emergency_resources.map((e) => (
              <div key={e.name}><b>{e.name}:</b> {e.contact.startsWith("http")
                ? <a href={e.contact} target="_blank" rel="noreferrer">{e.contact}</a> : e.contact} — {e.note}</div>
            ))}
          </div>
        ) : null}

        {reply?.question?.choices?.length && !busy ? (
          <div className="chips">
            {reply.question.choices.map((c) => <button key={c} className="chip" onClick={() => send(c)}>{c}</button>)}
          </div>
        ) : null}
        <div ref={endRef} />
      </section>

      <form className="composer" onSubmit={(e) => { e.preventDefault(); send(input); }}>
        <textarea value={input} onChange={(e) => setInput(e.target.value)} rows={started ? 1 : 3}
          placeholder={started ? "Type your answer…" : "For example: I was rear-ended in Seattle last week and the other driver's insurer keeps calling me."}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); send(input); } }} />
        <button type="button" className={`btn ghost ${listening ? "on" : ""}`} onClick={voice} aria-label="Voice input">🎤</button>
        <button className="btn" disabled={busy || !input.trim()}>{busy ? "…" : "Send"}</button>
      </form>
      <p className="disclaimer">{reply?.disclaimer ?? "Not legal advice. Lawyer Navigator AI is not a law firm."}</p>

      {results.length > 0 && (
        <section>
          <Divider />
          <h2 className="page-title"><Gavel size={30} /> Attorneys matching your request</h2>
          <p className="muted small">Ordered by fit for your request. Scores are shown separately on purpose —
            see <a href="/methodology">how we score</a>.</p>
          <Filters base={reply?.search_params ?? {}} onResults={setResults} />
          <div className="grid">
            {results.map((c) => (
              <AttorneyCard key={c.id} c={c} inCompare={compare.includes(c.id)} onCompare={() => setCompare(toggleCompare(c.id))} />
            ))}
          </div>
          {compare.length >= 2 && <a className="btn floating" href="/compare">Compare {compare.length} attorneys →</a>}
        </section>
      )}
    </>
  );
}

function Filters({ base, onResults }: { base: Record<string, unknown>; onResults: (c: Card[]) => void }) {
  const [f, setF] = useState({
    city: (base.city as string) ?? "", zip_code: "", language: (base.language as string) ?? "",
    min_years: "", strict_city: false, require_contact: false, include_ineligible: false,
  });
  async function apply() {
    const r = await api.search({ state: "WA", specialization: base.specialization as string, ...f,
      min_years: f.min_years ? Number(f.min_years) : undefined });
    onResults(r.results);
  }
  return (
    <div className="filters">
      <input placeholder="City" value={f.city} onChange={(e) => setF({ ...f, city: e.target.value })} />
      <input placeholder="ZIP" value={f.zip_code} onChange={(e) => setF({ ...f, zip_code: e.target.value })} />
      <input placeholder="Language" value={f.language} onChange={(e) => setF({ ...f, language: e.target.value })} />
      <input placeholder="Min. years" inputMode="numeric" value={f.min_years} onChange={(e) => setF({ ...f, min_years: e.target.value })} />
      <label><input type="checkbox" checked={f.strict_city} onChange={(e) => setF({ ...f, strict_city: e.target.checked })} /> This city only</label>
      <label><input type="checkbox" checked={f.require_contact} onChange={(e) => setF({ ...f, require_contact: e.target.checked })} /> Has contact info</label>
      <label><input type="checkbox" checked={f.include_ineligible} onChange={(e) => setF({ ...f, include_ineligible: e.target.checked })} /> Show suspended / disbarred</label>
      <button className="btn" onClick={apply}>Update</button>
    </div>
  );
}

function md(s: string) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
}
