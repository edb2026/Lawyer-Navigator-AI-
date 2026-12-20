"use client";
import Link from "next/link";
import type { Card } from "@/lib/api";
import { Column, Gavel, Scales, Shield } from "./Icons";

export default function AttorneyCard({ c, inCompare, onCompare }: { c: Card; inCompare: boolean; onCompare: () => void }) {
  const r = c.scores.client_rating;
  const v = c.scores.verified_status;
  return (
    <article className="card">
      <header className="card-head">
        <div className="card-id">
          <div className="monogram">{c.name.split(" ").map((w) => w[0]).slice(0, 2).join("")}</div>
          <div>
            <Link href={`/attorneys/${c.id}`} className="name">{c.name}</Link>
            <div className="muted small">{c.firm ?? "Solo practice"} · {c.city}, {c.state}</div>
          </div>
        </div>
        <div className="badges">
          {c.is_demo && <span className="badge demo">DEMO</span>}
          {c.sponsored && <span className="badge ad">Sponsored · does not affect ranking</span>}
        </div>
      </header>

      <div className="scores">
        <div className="score">
          <span className="label"><Scales size={14} /> Fit for request</span>
          <span className="value">{c.scores.relevance.total}/100</span>
        </div>
        <div className="score">
          <span className="label"><Column size={14} /> Client rating</span>
          <span className="value">{r ? `${r.average}★` : "—"}</span>
          <span className="sub">{r ? `${r.total_reviews} reviews${r.low_volume ? " · few" : ""}` : "No reviews found"}</span>
        </div>
        <div className={`score ${v.eligible_to_practice ? "ok" : "bad"}`}>
          <span className="label"><Shield size={14} /> License</span>
          <span className="value">{v.license_status}</span>
          <span className="sub">{v.last_verified_at ? `checked ${v.last_verified_at}` : "not verified"}</span>
        </div>
        <div className="score">
          <span className="label"><Gavel size={14} /> Data completeness</span>
          <span className="value">{c.scores.completeness.percent}%</span>
        </div>
      </div>

      <p className="small"><b>Discipline:</b> {v.discipline_label}</p>
      <p className="small"><b>Practice areas:</b> {c.practice_areas.join(", ")} · <b>Languages:</b> {c.languages.join(", ")}</p>

      <details>
        <summary>Why this attorney is shown</summary>
        <ul>{c.reasons.map((x) => <li key={x}>{x}</li>)}</ul>
      </details>
      {c.flags.length > 0 && <ul className="flags">{c.flags.map((f) => <li key={f}>⚠ {f}</li>)}</ul>}

      <footer className="card-foot">
        <Link href={`/attorneys/${c.id}`} className="btn">Profile & report</Link>
        <button className={`btn ghost ${inCompare ? "on" : ""}`} onClick={onCompare}>
          {inCompare ? "✓ In comparison" : "+ Compare"}
        </button>
        {c.phone && <a className="btn ghost" href={`tel:${c.phone}`}>Call</a>}
      </footer>
    </article>
  );
}
