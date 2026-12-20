export type Breakdown = { total: number; max_points: number; items: { criterion: string; points: number; max: number; note: string }[] };
export type ClientRating = { average: number; adjusted: number; total_reviews: number; low_volume: boolean;
  platforms: { platform: string; average: number; count: number; url: string }[] } | null;
export type VerifiedStatus = { license_status: string; eligible_to_practice: boolean; bar_number: string | null;
  admitted_on: string | null; source: string | null; source_url: string | null; last_verified_at: string | null;
  discipline: { checked: boolean; confirmed: number; pending: number; complaints: number }; discipline_label: string };
export type Completeness = { percent: number; missing: string[] };

export type Card = {
  id: string; name: string; firm: string | null; city: string; state: string;
  practice_areas: string[]; languages: string[]; phone: string | null; website: string | null;
  scores: { relevance: Breakdown; client_rating: ClientRating; verified_status: VerifiedStatus; completeness: Completeness };
  reasons: string[]; flags: string[]; sponsored: boolean; is_demo: boolean;
};

export type Question = { key: string; text: string; choices: string[] };
export type ChatReply = {
  session_id: string; message: string; question: Question | null;
  specialization: string | null; specialization_label: string | null; confidence: number; urgent: boolean;
  emergency_resources: { name: string; contact: string; note: string }[];
  ready_to_search: boolean; search_params: Record<string, unknown>; disclaimer: string; results?: Card[];
};

export type Statement = { text: string; source_id: string | null };
export type SourceRef = { id: string; name: string; url: string; retrieved_at: string; last_verified_at: string; official: boolean };
export type Report = { attorney_id: string; attorney_name: string; generated_from_demo_data: boolean;
  sections: Record<string, Statement[]>; sources: SourceRef[]; disclaimer: string };

async function j<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json() as Promise<T>;
}

export const api = {
  chat: (message: string, session_id?: string) =>
    fetch("/api/chat", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, session_id }) }).then(j<ChatReply>),
  search: (params: Record<string, string | number | boolean | undefined | null>) => {
    const q = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => { if (v !== undefined && v !== null && v !== "") q.set(k, String(v)); });
    return fetch(`/api/attorneys?${q}`).then(j<{ count: number; results: Card[]; note: string | null }>);
  },
  specializations: () => fetch("/api/specializations").then(j<{ slug: string; label: string }[]>),
  profile: (id: string) => fetch(`/api/attorneys/${id}`).then(j<any>),
  report: (id: string) => fetch(`/api/attorneys/${id}/report`).then(j<Report>),
  compare: (attorney_ids: string[], specialization?: string | null) =>
    fetch("/api/compare", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ attorney_ids, specialization }) })
      .then(j<{ rows: Record<string, string | number | null>[]; differences: string[] }>),
  reportError: (id: string, body: { field: string; description: string; reporter_role: string; contact?: string }) =>
    fetch(`/api/attorneys/${id}/error-reports`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body) }).then(j<{ id: string }>),
  methodology: () => fetch("/api/methodology").then(j<Record<string, string>>),
};

// Compare tray — per-browser convenience only.
const KEY = "ln-compare";
export function getCompare(): string[] {
  try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; }
}
export function toggleCompare(id: string): string[] {
  const cur = getCompare();
  const next = cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id].slice(-5);
  try { localStorage.setItem(KEY, JSON.stringify(next)); } catch { /* storage unavailable */ }
  return next;
}
