"use client";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import type { ReactElement } from "react";
import { api, type Report, type SourceRef } from "@/lib/api";
import { Column, Divider, Gavel, Scales, Shield } from "@/components/Icons";

export default function Profile() {
  const { id } = useParams<{ id: string }>();
  const [p, setP] = useState<any>(null);
  const [rep, setRep] = useState<Report | null>(null);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.profile(id), api.report(id)]).then(([a, r]) => { setP(a); setRep(r); })
      .catch(() => setErr("Could not load this profile."));
  }, [id]);

  if (err) return <p>{err}</p>;
  if (!p || !rep) return <p className="muted">Loading…</p>;

  const src = (sid: string | null): SourceRef | undefined => rep.sources.find((s) => s.id === sid);
  const v = p.scores.verified_status;

  return (
    <article className="profile">
      {p.is_demo && <div className="banner">DEMO PROFILE — fictional person and data, for testing only.</div>}
      <header className="profile-head">
        <div className="avatar">{p.photo_url ? <img src={p.photo_url} alt="" /> : p.first_name[0] + p.last_name[0]}</div>
        <div>
          <h1>{p.full_name}</h1>
          <div className="muted">{p.firm ?? "Solo practice"} · {p.city}, {p.state}</div>
          <div className="small">{p.address}</div>
          <div className="actions">
            {p.phone && <a className="btn" href={`tel:${p.phone}`}>Call {p.phone}</a>}
            {p.website && <a className="btn ghost" href={p.website} target="_blank" rel="noreferrer">Website</a>}
          </div>
        </div>
      </header>

      <div className="scores">
        <div className={`score ${v.eligible_to_practice ? "ok" : "bad"}`}>
          <span className="label">License</span><span className="value">{v.license_status}</span>
          <span className="sub">{v.source} · checked {v.last_verified_at}</span>
        </div>
        <div className="score"><span className="label">Client rating</span>
          <span className="value">{p.scores.client_rating ? `${p.scores.client_rating.average}★` : "—"}</span>
          <span className="sub">{p.scores.client_rating ? `${p.scores.client_rating.total_reviews} reviews` : "No reviews found"}</span></div>
        <div className="score"><span className="label">Data completeness</span>
          <span className="value">{p.scores.completeness.percent}%</span></div>
      </div>

      <Divider />
      <h2 className="page-title"><Scales size={30} /> Analytical report</h2>
      <p className="muted small">{rep.disclaimer}</p>
      {Object.entries(rep.sections).map(([title, items]) => (
        <section key={title} className="report-section">
          <h3>{ICON[title] ?? <Scales size={18} />}{title}</h3>
          {items.length === 0 ? <p className="muted small">Nothing to show.</p> : (
            <ul>
              {items.map((s, i) => {
                const so = src(s.source_id);
                return (
                  <li key={i}>
                    {s.text}{" "}
                    {so && <a className="cite" href={so.url} target="_blank" rel="noreferrer"
                      title={`Retrieved ${so.retrieved_at}, verified ${so.last_verified_at}`}>[{so.name}]</a>}
                  </li>
                );
              })}
            </ul>
          )}
        </section>
      ))}

      <h2 className="page-title"><Column size={28} /> Sources</h2>
      <ul className="small">
        {rep.sources.map((s) => (
          <li key={s.id}><a href={s.url} target="_blank" rel="noreferrer">{s.name}</a>
            {s.official && <span className="badge ok">official</span>} — retrieved {s.retrieved_at}, last verified {s.last_verified_at}</li>
        ))}
      </ul>

      <ErrorForm id={id} />
    </article>
  );
}

const ICON: Record<string, ReactElement> = {
  "License Status": <Shield size={18} />, "Disciplinary History": <Gavel size={18} />,
  "Public Information": <Column size={18} />, "Experience": <Column size={18} />,
};

function ErrorForm({ id }: { id: string }) {
  const [open, setOpen] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [f, setF] = useState({ field: "", description: "", reporter_role: "user", contact: "" });
  if (done) return <p className="ok-box">Thank you. Report #{done} was received and will be reviewed.</p>;
  if (!open) return <button className="btn ghost" onClick={() => setOpen(true)}>Report an error in this profile</button>;
  return (
    <form className="error-form" onSubmit={async (e) => {
      e.preventDefault();
      const r = await api.reportError(id, { ...f, contact: f.contact || undefined });
      setDone(r.id);
    }}>
      <h3>Report an error</h3>
      <select value={f.reporter_role} onChange={(e) => setF({ ...f, reporter_role: e.target.value })}>
        <option value="user">I am a user</option><option value="attorney">I am this attorney</option><option value="other">Other</option>
      </select>
      <input required placeholder="Which information is wrong? (e.g. license status)" value={f.field} onChange={(e) => setF({ ...f, field: e.target.value })} />
      <textarea required minLength={5} placeholder="What is correct, and where can we verify it?" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} />
      <input placeholder="Contact (optional)" value={f.contact} onChange={(e) => setF({ ...f, contact: e.target.value })} />
      <button className="btn">Send report</button>
    </form>
  );
}
