"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Scales } from "@/components/Icons";

const TITLES: Record<string, string> = {
  client_rating: "Client rating", verified_status: "Verified professional status",
  relevance: "Fit for your request", completeness: "Data completeness", ordering: "How results are ordered",
};

export default function Methodology() {
  const [m, setM] = useState<Record<string, string> | null>(null);
  useEffect(() => { api.methodology().then(setM); }, []);
  return (
    <section>
      <h1 className="page-title"><Scales size={36} /> How we score</h1>
      <p className="muted">We show four separate indicators instead of one opaque number. Attorneys can dispute any
        fact with the “Report an error” button on their profile.</p>
      {m && Object.entries(m).map(([k, v]) => (
        <div key={k} className="report-section"><h3>{TITLES[k] ?? k}</h3><p>{v}</p></div>
      ))}
    </section>
  );
}
