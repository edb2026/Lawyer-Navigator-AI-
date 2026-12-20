"use client";
import { useEffect, useState } from "react";
import { api, getCompare, toggleCompare } from "@/lib/api";
import { Gavel, Scales } from "@/components/Icons";

export default function Compare() {
  const [ids, setIds] = useState<string[]>([]);
  const [data, setData] = useState<{ rows: Record<string, string | number | null>[]; differences: string[] } | null>(null);

  useEffect(() => setIds(getCompare()), []);
  useEffect(() => {
    if (ids.length >= 2) api.compare(ids).then(setData).catch(() => setData(null));
    else setData(null);
  }, [ids]);

  if (ids.length < 2) return (
    <section><h1 className="page-title"><Scales size={36} /> Compare attorneys</h1>
      <p className="muted">Add at least two attorneys with “+ Compare” on the search results.</p></section>
  );
  if (!data) return <p className="muted">Loading…</p>;

  const fields = Object.keys(data.rows[0]).filter((k) => k !== "id" && data.rows.some((r) => r[k] !== null));
  return (
    <section>
      <h1 className="page-title"><Scales size={36} /> Compare attorneys</h1>
      <div className="table-wrap">
        <table className="compare">
          <tbody>
            {fields.map((f) => (
              <tr key={f}>
                <th>{f}</th>
                {data.rows.map((r) => <td key={String(r.id)}>{f === "Attorney"
                  ? <a href={`/attorneys/${r.id}`}>{r[f]}</a> : String(r[f] ?? "—")}</td>)}
              </tr>
            ))}
            <tr><th></th>{data.rows.map((r) => (
              <td key={String(r.id)}><button className="btn ghost" onClick={() => setIds(toggleCompare(String(r.id)))}>Remove</button></td>
            ))}</tr>
          </tbody>
        </table>
      </div>
      {data.differences.length > 0 && (
        <>
          <h2 className="page-title"><Gavel size={28} /> What differs, and why it may matter</h2>
          <ul>{data.differences.map((d) => <li key={d}>{d}</li>)}</ul>
          <p className="muted small">These notes describe the data; they are not a recommendation. Ask each attorney about
            their experience with cases like yours, fees, and who will handle your matter.</p>
        </>
      )}
    </section>
  );
}
