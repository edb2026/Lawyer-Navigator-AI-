// Stand-ins for Stripe, Resend, MailerLite and the Claude API, for local tests only.
import http from "node:http";
export const state = { mails: [], ml: [], claude: 0, customers: {}, subs: {}, sessions: [] };
let seq = 0; const id = p => `${p}_${++seq}`;
function send(res, code, obj) { res.writeHead(code, { "Content-Type": "application/json" }); res.end(JSON.stringify(obj)); }
export function start(port) {
  const srv = http.createServer(async (req, res) => {
    let raw = ""; for await (const c of req) raw += c;
    const u = new URL(req.url, "http://x"), p = u.pathname;
    const form = Object.fromEntries(new URLSearchParams(raw));
    // Resend
    if (p === "/resend/emails") { const b = JSON.parse(raw); state.mails.push(b); return send(res, 200, { id: id("mail") }); }
    // MailerLite
    if (p === "/ml/api/subscribers" && req.method === "POST") { const b = JSON.parse(raw); state.ml.push(["add", b.email, b.groups[0]]); return send(res, 200, { data: { id: "sub_" + b.email.length } }); }
    let m = /^\/ml\/api\/subscribers\/([^/]+)\/groups\/([^/]+)$/.exec(p);
    if (m && req.method === "DELETE") { state.ml.push(["remove", m[1], m[2]]); return send(res, 204, null); }
    // Claude API
    if (p === "/claude/v1/messages") { state.claude++; const b = JSON.parse(raw); state.lastClaude = b;
      return send(res, 200, { id: id("msg"), type: "message", role: "assistant", model: b.model, stop_reason: "end_turn", usage: { input_tokens: 1, output_tokens: 1 },
        content: [{ type: "text", text: JSON.stringify({ readable: true, kind: "Rent notice", from: "Landlord", summary: "Test summary", actions: ["Pay"], dates: [], deadline: null, deadline_what: "", category: null, state: "NY", doc_type: "eviction_rent" }) }] }); }
    // Stripe
    if (p === "/stripe/v1/customers" && req.method === "GET") { const e = u.searchParams.get("email"); return send(res, 200, { data: Object.values(state.customers).filter(c => c.email === e) }); }
    m = /^\/stripe\/v1\/customers\/(.+)$/.exec(p); if (m) return send(res, 200, state.customers[m[1]] || {});
    if (p === "/stripe/v1/subscriptions") { const c = u.searchParams.get("customer"); return send(res, 200, { data: Object.values(state.subs).filter(s => s.customer === c) }); }
    if (p === "/stripe/v1/checkout/sessions") { state.sessions.push(form); return send(res, 200, { id: id("cs"), url: "https://checkout.stripe.test/" + seq }); }
    if (p === "/stripe/v1/billing_portal/sessions") return send(res, 200, { url: "https://billing.stripe.test/" + form.customer });
    send(res, 404, { error: { message: "mock: no route " + p } });
  });
  return new Promise(r => srv.listen(port, () => r(srv)));
}
// what Stripe would hold after a test-card payment
export function paid(email, price) {
  const c = { id: id("cus"), email }; state.customers[c.id] = c;
  const s = { id: id("sub"), customer: c.id, status: "active", current_period_end: Math.floor(Date.now() / 1000) + 30 * 86400, metadata: { email }, items: { data: [{ price: { id: price } }] } };
  state.subs[s.id] = s; return { c, s };
}
