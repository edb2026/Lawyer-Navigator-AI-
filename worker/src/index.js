// Lawyer Navigator: paid plans API (Cloudflare Worker).
// Sign-in by a 6-digit code sent to email, Stripe subscriptions, MailerLite groups by plan,
// and the monthly limit on letter explanations (free plan: 1 letter a month).
// Nothing here is linked from the site until the site's pricing/config.js gets this Worker's address.
import Anthropic from "@anthropic-ai/sdk";
import { LETTER_PROMPT } from "./letter.js";

const TIERS = ["free", "l1", "l2", "l3"];
const FREE_LETTERS = 1;
const CODE_TTL = 10 * 60;            // seconds a code works
const CODE_TRIES = 5;                 // wrong tries before a code is dead
const SESSION_TTL = 30 * 86400;       // seconds a sign-in lasts
const TIER_RECHECK = 10 * 60;         // seconds before /me asks Stripe again

export default {
  async fetch(req, env, ctx) {
    const url = new URL(req.url), cors = corsHeaders(req, env);
    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
    try {
      const r = await route(req, env, ctx, url);
      for (const [k, v] of Object.entries(cors)) r.headers.set(k, v);
      return r;
    } catch (e) {
      console.error("error", e && e.stack || e);
      return json({ error: "server" }, 500, cors);
    }
  },
};

async function route(req, env, ctx, url) {
  const p = url.pathname.replace(/\/+$/, "");
  if (req.method === "POST" && p === "/api/stripe/webhook") return stripeWebhook(req, env);
  if (req.method === "POST" && p === "/api/auth/start") return authStart(req, env);
  if (req.method === "POST" && p === "/api/auth/verify") return authVerify(req, env);
  if (req.method === "GET" && p === "/api/health") return json({ ok: true, stripe: !!env.STRIPE_SECRET_KEY, mail: !!env.RESEND_API_KEY, letters: !!env.ANTHROPIC_API_KEY, prices: TIERS.slice(1).filter(t => priceOf(env, t)) });
  const s = await session(req, env);
  if (!s) return json({ error: "signin" }, 401);
  if (req.method === "GET" && p === "/api/me") return json(await me(env, s.email, url.searchParams.get("fresh") === "1"));
  if (req.method === "POST" && p === "/api/logout") { await env.DB.prepare("DELETE FROM sessions WHERE token_hash=?").bind(s.hash).run(); return json({ ok: true }); }
  if (req.method === "POST" && p === "/api/checkout") return checkout(req, env, s.email);
  if (req.method === "POST" && p === "/api/portal") return portal(env, s.email);
  if (req.method === "POST" && p === "/api/letter") return letter(req, env, s.email);
  return json({ error: "not_found" }, 404);
}

/* ---------- helpers ---------- */
function json(obj, status = 200, headers = {}) {
  return new Response(JSON.stringify(obj), { status, headers: { "Content-Type": "application/json; charset=utf-8", ...headers } });
}
function corsHeaders(req, env) {
  const origin = req.headers.get("Origin") || "";
  const allowed = String(env.ALLOWED_ORIGINS || "").split(",").map(s => s.trim()).filter(Boolean);
  if (!allowed.includes(origin)) return { Vary: "Origin" };
  return { "Access-Control-Allow-Origin": origin, "Access-Control-Allow-Headers": "Content-Type, Authorization", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Max-Age": "86400", Vary: "Origin" };
}
const enc = new TextEncoder();
async function sha256(s) { return hex(await crypto.subtle.digest("SHA-256", enc.encode(s))); }
function hex(buf) { return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join(""); }
function randomToken() { const b = new Uint8Array(32); crypto.getRandomValues(b); return btoa(String.fromCharCode(...b)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); }
function randomCode() { const b = new Uint32Array(1); crypto.getRandomValues(b); return String(b[0] % 1000000).padStart(6, "0"); }
function now() { return Math.floor(Date.now() / 1000); }
function normEmail(e) { e = String(e || "").trim().toLowerCase(); return /^[^\s@]{1,64}@[^\s@]{1,255}\.[a-z]{2,}$/.test(e) && e.length <= 254 ? e : null; }
function monthKey(d = new Date()) { return d.toISOString().slice(0, 7); }
function nextMonthStart(d = new Date()) { return new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1)).toISOString().slice(0, 10); }
async function body(req) { try { return await req.json(); } catch { return {}; } }
function priceOf(env, tier) { return { l1: env.PRICE_L1, l2: env.PRICE_L2, l3: env.PRICE_L3 }[tier] || ""; }
function tierOfPrice(env, price) { return TIERS.slice(1).find(t => priceOf(env, t) && priceOf(env, t) === price) || null; }

// fixed-window rate limit kept in D1: true when this key is still under max in the window
async function underLimit(env, key, max, windowSec) {
  const win = Math.floor(now() / windowSec);
  const row = await env.DB.prepare("INSERT INTO rate_limits (k, win, n) VALUES (?, ?, 1) ON CONFLICT(k, win) DO UPDATE SET n = n + 1 RETURNING n").bind(key, win).first();
  return row.n <= max;
}

/* ---------- sign-in by email code ---------- */
async function authStart(req, env) {
  const b = await body(req), email = normEmail(b.email);
  if (!email) return json({ error: "bad_email" }, 400);
  const ip = req.headers.get("CF-Connecting-IP") || "local";
  if (!(await underLimit(env, "start:" + email, 5, 3600)) || !(await underLimit(env, "ip:" + ip, 30, 3600))) return json({ error: "too_many" }, 429);
  const code = randomCode();
  await env.DB.prepare("INSERT INTO codes (email, code_hash, expires, tries) VALUES (?, ?, ?, 0) ON CONFLICT(email) DO UPDATE SET code_hash=excluded.code_hash, expires=excluded.expires, tries=0")
    .bind(email, await sha256(email + ":" + code + ":" + (env.CODE_PEPPER || "")), now() + CODE_TTL).run();
  const sent = await sendCode(env, email, code, String(b.lang || "en"));
  if (!sent) return json({ error: "mail" }, 502);
  return json({ ok: true });
}

const MAIL_TEXT = {
  en: ["Your sign-in code", "Your code for Smart Lawyer Navigator: {code}", "It works for 10 minutes. If you did not ask for it, you can ignore this email."],
  ru: ["Код для входа", "Ваш код для Smart Lawyer Navigator: {code}", "Он действует 10 минут. Если вы его не запрашивали, просто не обращайте внимания на это письмо."],
  es: ["Su código para entrar", "Su código para Smart Lawyer Navigator: {code}", "Funciona durante 10 minutos. Si no lo pidió, puede ignorar este correo."],
};
async function sendCode(env, email, code, lang) {
  const [subject, line, note] = MAIL_TEXT[lang] || MAIL_TEXT.en;
  const text = `${line.replace("{code}", code)}\n\n${note}`;
  const html = `<div style="font-family:Arial,sans-serif;font-size:16px;line-height:1.5"><p>${line.replace("{code}", `<b style="font-size:28px;letter-spacing:4px">${code}</b>`)}</p><p style="color:#555">${note}</p></div>`;
  if (!env.RESEND_API_KEY) { console.log(`[dev] code for ${email}: ${code}`); return env.DEV_ALLOW_NO_MAIL === "1"; }
  const r = await fetch((env.RESEND_API_BASE || "https://api.resend.com") + "/emails", {
    method: "POST", headers: { Authorization: "Bearer " + env.RESEND_API_KEY, "Content-Type": "application/json" },
    body: JSON.stringify({ from: env.MAIL_FROM, to: [email], subject: `${subject}: ${code}`, text, html }),
  });
  if (!r.ok) console.error("resend", r.status, await r.text());
  return r.ok;
}

async function authVerify(req, env) {
  const b = await body(req), email = normEmail(b.email), code = String(b.code || "").replace(/\D/g, "");
  if (!email || code.length !== 6) return json({ error: "wrong_code" }, 400);
  const row = await env.DB.prepare("SELECT code_hash, expires, tries FROM codes WHERE email=?").bind(email).first();
  if (!row) return json({ error: "expired" }, 400);
  if (row.expires < now()) return json({ error: "expired" }, 400);
  if (row.tries >= CODE_TRIES) return json({ error: "too_many" }, 429);
  if (row.code_hash !== await sha256(email + ":" + code + ":" + (env.CODE_PEPPER || ""))) {
    await env.DB.prepare("UPDATE codes SET tries = tries + 1 WHERE email=?").bind(email).run();
    return json({ error: row.tries + 1 >= CODE_TRIES ? "too_many" : "wrong_code" }, 400);
  }
  await env.DB.prepare("DELETE FROM codes WHERE email=?").bind(email).run();
  await env.DB.prepare("INSERT INTO users (email, tier, created) VALUES (?, 'free', ?) ON CONFLICT(email) DO NOTHING").bind(email, now()).run();
  const token = randomToken();
  await env.DB.prepare("INSERT INTO sessions (token_hash, email, expires) VALUES (?, ?, ?)").bind(await sha256(token), email, now() + SESSION_TTL).run();
  return json({ token, ...(await me(env, email, true)) });
}

async function session(req, env) {
  const m = /^Bearer\s+(\S+)$/.exec(req.headers.get("Authorization") || "");
  if (!m) return null;
  const hash = await sha256(m[1]);
  const row = await env.DB.prepare("SELECT email, expires FROM sessions WHERE token_hash=?").bind(hash).first();
  if (!row || row.expires < now()) return null;
  return { email: row.email, hash };
}

/* ---------- plan and letter count for the signed-in person ---------- */
async function me(env, email, fresh) {
  let u = await env.DB.prepare("SELECT * FROM users WHERE email=?").bind(email).first();
  if (env.STRIPE_SECRET_KEY && (fresh || !u.tier_checked || u.tier_checked < now() - TIER_RECHECK)) {
    try { await refreshFromStripe(env, email); } catch (e) { console.error("stripe refresh", e); }
    u = await env.DB.prepare("SELECT * FROM users WHERE email=?").bind(email).first();
  }
  const used = await lettersUsed(env, email);
  return { email, tier: u.tier, status: u.sub_status || null, period_end: u.period_end || null,
    letters: { used, max: u.tier === "free" ? FREE_LETTERS : null, next: nextMonthStart() } };
}
async function lettersUsed(env, email) {
  const r = await env.DB.prepare("SELECT n FROM letter_usage WHERE email=? AND month=?").bind(email, monthKey()).first();
  return r ? r.n : 0;
}

/* ---------- Stripe ---------- */
async function stripe(env, method, path, params) {
  const base = env.STRIPE_API_BASE || "https://api.stripe.com";
  const opts = { method, headers: { Authorization: "Bearer " + env.STRIPE_SECRET_KEY } };
  let u = base + path;
  if (params) {
    const qs = new URLSearchParams();
    const add = (k, v) => { if (v === undefined || v === null) return; if (typeof v === "object") { for (const [k2, v2] of Object.entries(v)) add(`${k}[${k2}]`, v2); } else qs.append(k, String(v)); };
    for (const [k, v] of Object.entries(params)) add(k, v);
    if (method === "GET") u += "?" + qs; else { opts.body = qs; opts.headers["Content-Type"] = "application/x-www-form-urlencoded"; }
  }
  const r = await fetch(u, opts), data = await r.json();
  if (!r.ok) throw new Error(`stripe ${path} ${r.status}: ${data && data.error && data.error.message}`);
  return data;
}
// the plan comes from the subscriptions Stripe holds for this email; the webhook is a faster path to the same result
async function refreshFromStripe(env, email) {
  const u = await env.DB.prepare("SELECT stripe_customer FROM users WHERE email=?").bind(email).first();
  let customers = u && u.stripe_customer ? [u.stripe_customer] : [];
  if (!customers.length) customers = (await stripe(env, "GET", "/v1/customers", { email, limit: 10 })).data.map(c => c.id);
  let best = null;
  for (const c of customers) {
    const subs = (await stripe(env, "GET", "/v1/subscriptions", { customer: c, status: "all", limit: 20 })).data;
    for (const s of subs) {
      const tier = tierOfSub(env, s);
      if (!tier || !["active", "trialing", "past_due"].includes(s.status)) continue;
      if (!best || TIERS.indexOf(tier) > TIERS.indexOf(best.tier)) best = { tier, s, c };
    }
  }
  if (best) await setTier(env, email, best.tier, best.c, best.s.status, periodEnd(best.s));
  else await setTier(env, email, "free", customers[0] || null, null, null);
}
function tierOfSub(env, s) { const it = s.items && s.items.data && s.items.data[0]; return it && it.price ? tierOfPrice(env, it.price.id) : null; }
function periodEnd(s) { const it = s.items && s.items.data && s.items.data[0]; return s.current_period_end || (it && it.current_period_end) || null; }

async function setTier(env, email, tier, customer, status, pend) {
  const old = await env.DB.prepare("SELECT tier, ml_tier FROM users WHERE email=?").bind(email).first();
  await env.DB.prepare("INSERT INTO users (email, tier, created) VALUES (?, 'free', ?) ON CONFLICT(email) DO NOTHING").bind(email, now()).run();
  await env.DB.prepare("UPDATE users SET tier=?, stripe_customer=COALESCE(?, stripe_customer), sub_status=?, period_end=?, tier_checked=? WHERE email=?")
    .bind(tier, customer, status, pend, now(), email).run();
  // MailerLite: paid plans go to their group; someone who leaves a paid plan goes to Free.
  // A free sign-in alone never adds anyone to the mailing list.
  const mlTier = old && old.ml_tier;
  if (tier !== "free" || (mlTier && mlTier !== "free")) {
    if (mlTier !== tier) { const ok = await mailerliteSync(env, email, tier); if (ok) await env.DB.prepare("UPDATE users SET ml_tier=? WHERE email=?").bind(tier, email).run(); }
  }
}

async function checkout(req, env, email) {
  const b = await body(req), tier = String(b.tier || "");
  if (!env.STRIPE_SECRET_KEY || !priceOf(env, tier)) return json({ error: "not_configured" }, 503);
  const m = await me(env, email, true);
  const u = await env.DB.prepare("SELECT stripe_customer FROM users WHERE email=?").bind(email).first();
  if (m.tier !== "free" && u.stripe_customer) return portal(env, email);   // already paying: change the plan in Stripe's own page
  const back = env.PRICING_URL + (env.PRICING_URL.includes("?") ? "&" : "?");
  const lang = String(b.lang || "").slice(0, 5);
  const params = {
    mode: "subscription",
    "line_items[0][price]": priceOf(env, tier), "line_items[0][quantity]": 1,
    success_url: back + "paid=1" + (lang ? "&lang=" + lang : ""), cancel_url: back + "paid=0" + (lang ? "&lang=" + lang : ""),
    client_reference_id: email, "metadata[email]": email, "subscription_data[metadata][email]": email,
    allow_promotion_codes: "true",
  };
  if (u.stripe_customer) params.customer = u.stripe_customer; else params.customer_email = email;
  const s = await stripe(env, "POST", "/v1/checkout/sessions", params);
  return json({ url: s.url });
}

async function portal(env, email) {
  const u = await env.DB.prepare("SELECT stripe_customer FROM users WHERE email=?").bind(email).first();
  if (!env.STRIPE_SECRET_KEY || !u || !u.stripe_customer) return json({ error: "no_customer" }, 400);
  const s = await stripe(env, "POST", "/v1/billing_portal/sessions", { customer: u.stripe_customer, return_url: env.PRICING_URL });
  return json({ url: s.url });
}

// Stripe-Signature: t=<unix>,v1=<hex hmac of "t.body">
async function verifyStripe(env, raw, header) {
  const parts = Object.fromEntries(String(header || "").split(",").map(x => x.split("=")).filter(x => x.length === 2).map(([k, v]) => [k.trim(), v]));
  const sigs = String(header || "").split(",").filter(x => x.startsWith("v1=")).map(x => x.slice(3));
  if (!parts.t || !sigs.length || Math.abs(now() - Number(parts.t)) > 300) return false;
  const key = await crypto.subtle.importKey("raw", enc.encode(env.STRIPE_WEBHOOK_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const mac = hex(await crypto.subtle.sign("HMAC", key, enc.encode(parts.t + "." + raw)));
  return sigs.some(s => s.length === mac.length && timingSafe(s, mac));
}
function timingSafe(a, b) { let x = 0; for (let i = 0; i < a.length; i++) x |= a.charCodeAt(i) ^ b.charCodeAt(i); return x === 0; }

async function stripeWebhook(req, env) {
  const raw = await req.text();
  if (!env.STRIPE_WEBHOOK_SECRET || !(await verifyStripe(env, raw, req.headers.get("Stripe-Signature")))) return json({ error: "signature" }, 400);
  const ev = JSON.parse(raw), o = ev.data && ev.data.object;
  const seen = await env.DB.prepare("INSERT INTO stripe_events (id, created) VALUES (?, ?) ON CONFLICT(id) DO NOTHING RETURNING id").bind(ev.id, now()).first();
  if (!seen) return json({ ok: true, duplicate: true });
  let email = null, customer = null;
  if (ev.type === "checkout.session.completed") {
    customer = o.customer; email = normEmail(o.client_reference_id || (o.customer_details && o.customer_details.email) || o.customer_email);
  } else if (ev.type.startsWith("customer.subscription.")) {
    customer = o.customer;
    email = normEmail(o.metadata && o.metadata.email);
    if (!email) { const r = await env.DB.prepare("SELECT email FROM users WHERE stripe_customer=?").bind(customer).first(); email = r && r.email; }
    if (!email) { const c = await stripe(env, "GET", "/v1/customers/" + customer); email = normEmail(c.email); }
  } else return json({ ok: true, ignored: ev.type });
  if (!email) return json({ ok: true, no_email: true });
  if (customer) await env.DB.prepare("INSERT INTO users (email, tier, created) VALUES (?, 'free', ?) ON CONFLICT(email) DO NOTHING").bind(email, now()).run();
  if (customer) await env.DB.prepare("UPDATE users SET stripe_customer=? WHERE email=?").bind(customer, email).run();
  await refreshFromStripe(env, email);
  return json({ ok: true });
}

/* ---------- MailerLite ---------- */
async function ml(env, method, path, payload) {
  const r = await fetch((env.ML_API_BASE || "https://connect.mailerlite.com") + path, {
    method, headers: { Authorization: "Bearer " + env.MAILERLITE_API_KEY, "Content-Type": "application/json", Accept: "application/json" },
    body: payload ? JSON.stringify(payload) : undefined,
  });
  const text = await r.text();
  return { ok: r.ok, status: r.status, data: text ? JSON.parse(text) : null };
}
async function mailerliteSync(env, email, tier) {
  if (!env.MAILERLITE_API_KEY) return false;
  const groups = { free: env.ML_GROUP_FREE, l1: env.ML_GROUP_L1, l2: env.ML_GROUP_L2, l3: env.ML_GROUP_L3 };
  if (!groups[tier]) return false;
  const up = await ml(env, "POST", "/api/subscribers", { email, groups: [groups[tier]] });   // adds the group, keeps other groups
  if (!up.ok) { console.error("mailerlite upsert", up.status, JSON.stringify(up.data)); return false; }
  const id = up.data.data.id;
  for (const t of TIERS) if (t !== tier && groups[t]) {
    const d = await ml(env, "DELETE", `/api/subscribers/${id}/groups/${groups[t]}`);
    if (!d.ok && d.status !== 404) console.error("mailerlite unassign", t, d.status);
  }
  return true;
}

/* ---------- letter explanation with the monthly limit ---------- */
async function letter(req, env, email) {
  if (!env.ANTHROPIC_API_KEY) return json({ error: "letters_off" }, 503);
  const b = await body(req);
  const img = String(b.image || ""), media = ["image/jpeg", "image/png"].includes(b.media_type) ? b.media_type : "image/jpeg";
  if (!img || img.length > 6_000_000) return json({ error: "bad_image" }, 400);
  const m = await me(env, email, false);
  if (m.tier === "free" && m.letters.used >= FREE_LETTERS) return json({ error: "limit", ...m.letters }, 402);
  if (!(await underLimit(env, "letter:" + email, 30, 86400))) return json({ error: "too_many" }, 429);
  const client = new Anthropic({ apiKey: env.ANTHROPIC_API_KEY, baseURL: env.ANTHROPIC_API_BASE || undefined });
  const prompt = LETTER_PROMPT(String(b.lang_name || "English"), new Date().toISOString().slice(0, 10), b.doc_types || [], b.categories || []);
  const resp = await client.beta.messages.create({
    model: env.LETTER_MODEL || "claude-opus-5-6",
    max_tokens: 4000,
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    output_config: { effort: "low" },
    messages: [{ role: "user", content: [
      { type: "image", source: { type: "base64", media_type: media, data: img } },
      { type: "text", text: prompt },
    ] }],
  });
  if (resp.stop_reason === "refusal") return json({ result: { readable: false } });
  const text = resp.content.filter(c => c.type === "text").map(c => c.text).join("");
  let result;
  try { result = JSON.parse(text.slice(text.indexOf("{"), text.lastIndexOf("}") + 1)); } catch { result = { readable: false }; }
  if (result && result.readable !== false) {   // only a letter that was actually read uses up the month's free one
    await env.DB.prepare("INSERT INTO letter_usage (email, month, n) VALUES (?, ?, 1) ON CONFLICT(email, month) DO UPDATE SET n = n + 1").bind(email, monthKey()).run();
  }
  return json({ result, letters: (await me(env, email, false)).letters });
}
