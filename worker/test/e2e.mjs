// Local end-to-end test: wrangler dev + mock.mjs. Run from worker/: node test/e2e.mjs
import { spawn, execSync } from "node:child_process";
import { writeFileSync, rmSync } from "node:fs";
import crypto from "node:crypto";
import * as mock from "./mock.mjs";
const MP = 8799, WP = 8798, W = `http://127.0.0.1:${WP}`, M = `http://127.0.0.1:${MP}`, WHSEC = "whsec_test", ORIGIN = "https://smartlawyernavigator.com";
let fails = 0; const ok = (c, msg) => { console.log((c ? "ok   " : "FAIL ") + msg); if (!c) fails++; };
writeFileSync(".dev.vars", [`STRIPE_SECRET_KEY=sk_test_mock`, `STRIPE_WEBHOOK_SECRET=${WHSEC}`, `RESEND_API_KEY=re_mock`, `MAILERLITE_API_KEY=ml_mock`, `ANTHROPIC_API_KEY=sk-ant-mock`, `CODE_PEPPER=pep`,
  `STRIPE_API_BASE=${M}/stripe`, `RESEND_API_BASE=${M}/resend`, `ML_API_BASE=${M}/ml`, `ANTHROPIC_API_BASE=${M}/claude`,
  `PRICE_L1=price_l1`, `PRICE_L2=price_l2`, `PRICE_L3=price_l3`, `ML_GROUP_FREE=g_free`, `ML_GROUP_L1=g_l1`, `ML_GROUP_L2=g_l2`, `ML_GROUP_L3=g_l3`].join("\n"));
rmSync(".wrangler/state", { recursive: true, force: true });
execSync("npx wrangler d1 execute ln-pay --local --file=schema.sql", { stdio: "ignore", env: { ...process.env, WRANGLER_SEND_METRICS: "false" } });
const srv = await mock.start(MP);
const wr = spawn("npx", ["wrangler", "dev", "--local", "--port", String(WP), "--ip", "127.0.0.1"], { detached: true, env: { ...process.env, WRANGLER_SEND_METRICS: "false" }, stdio: ["ignore", "pipe", "pipe"] });
let log = ""; wr.stdout.on("data", d => log += d); wr.stderr.on("data", d => log += d);
for (let i = 0; i < 60; i++) { try { if ((await fetch(W + "/api/health")).ok) break; } catch {} await new Promise(r => setTimeout(r, 500)); }
const call = async (method, path, body, token, extra = {}) => {
  const r = await fetch(W + path, { method, headers: { "Content-Type": "application/json", Origin: ORIGIN, ...(token ? { Authorization: "Bearer " + token } : {}), ...extra }, body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, cors: r.headers.get("access-control-allow-origin"), data: await r.json().catch(() => null) };
};
const hook = async (ev, secret = WHSEC) => {
  const raw = JSON.stringify(ev), t = Math.floor(Date.now() / 1000);
  const sig = crypto.createHmac("sha256", secret).update(`${t}.${raw}`).digest("hex");
  const r = await fetch(W + "/api/stripe/webhook", { method: "POST", headers: { "Stripe-Signature": `t=${t},v1=${sig}`, "Content-Type": "application/json" }, body: raw });
  return { status: r.status, data: await r.json() };
};
try {
  const email = "test.person@example.com";
  let r = await call("GET", "/api/health"); ok(r.status === 200 && r.data.prices.length === 3 && r.cors === ORIGIN, "health + CORS for the site");
  r = await fetch(W + "/api/health", { headers: { Origin: "https://evil.example" } }); ok(!r.headers.get("access-control-allow-origin"), "no CORS for other sites");
  r = await call("POST", "/api/auth/start", { email: "not-an-email" }); ok(r.status === 400 && r.data.error === "bad_email", "bad email refused");
  r = await call("POST", "/api/auth/start", { email: "Test.Person@Example.com ", lang: "ru" }); ok(r.status === 200, "code requested");
  const mail = mock.state.mails.at(-1), code = /(\d{6})/.exec(mail.text)[1];
  ok(mail.to[0] === email && /Код для входа/.test(mail.subject), "code email sent in Russian to the normalised address");
  r = await call("POST", "/api/auth/verify", { email, code: code === "000000" ? "111111" : "000000" }); ok(r.status === 400 && r.data.error === "wrong_code", "wrong code refused");
  r = await call("GET", "/api/me"); ok(r.status === 401, "/me needs sign-in");
  r = await call("POST", "/api/auth/verify", { email, code }); const token = r.data.token;
  ok(r.status === 200 && token && r.data.tier === "free" && r.data.letters.max === 1 && r.data.letters.used === 0, "signed in, free plan, 0 of 1 letters");
  r = await call("POST", "/api/auth/verify", { email, code }); ok(r.status === 400, "code works only once");
  r = await call("POST", "/api/letter", { image: "aGVsbG8=", lang_name: "Russian", categories: ["landlord-tenant"] }, token);
  ok(r.status === 200 && r.data.result.readable && r.data.letters.used === 1, "first letter explained");
  ok(mock.state.lastClaude.model === "claude-opus-5-6" && mock.state.lastClaude.messages[0].content[0].type === "image", "Claude got the image and the server-side prompt");
  r = await call("POST", "/api/letter", { image: "aGVsbG8=", lang_name: "Russian" }, token); ok(r.status === 402 && r.data.error === "limit" && /^\d{4}-\d{2}-01$/.test(r.data.next), "second letter this month blocked on free plan");
  ok(mock.state.claude === 1, "Claude not called for the blocked letter");
  ok(mock.state.ml.length === 0, "free sign-in does not add anyone to MailerLite");
  r = await call("POST", "/api/checkout", { tier: "l9" }, token); ok(r.status === 503, "unknown plan refused");
  r = await call("POST", "/api/checkout", { tier: "l1", lang: "ru" }, token);
  const cs = mock.state.sessions.at(-1);
  ok(r.status === 200 && r.data.url && cs.mode === "subscription" && cs["line_items[0][price]"] === "price_l1" && cs.customer_email === email && cs.client_reference_id === email && /paid=1&lang=ru/.test(cs.success_url), "Checkout session for Level 1");
  // the person pays with the test card on Stripe's page; Stripe then holds this and sends the webhook
  const { c, s } = mock.paid(email, "price_l1");
  r = await hook({ id: "evt_1", type: "checkout.session.completed", data: { object: { customer: c.id, client_reference_id: email } } }, "wrong"); ok(r.status === 400, "webhook with a bad signature refused");
  r = await hook({ id: "evt_1", type: "checkout.session.completed", data: { object: { customer: c.id, client_reference_id: email } } }); ok(r.status === 200, "webhook accepted");
  r = await hook({ id: "evt_1", type: "checkout.session.completed", data: { object: { customer: c.id, client_reference_id: email } } }); ok(r.data.duplicate, "same webhook twice is ignored");
  r = await call("GET", "/api/me", null, token); ok(r.data.tier === "l1" && r.data.letters.max === null && r.data.status === "active", "plan is Level 1, letters without limit");
  ok(JSON.stringify(mock.state.ml.slice(0, 1)) === JSON.stringify([["add", email, "g_l1"]]), "MailerLite: added to Level 1 group");
  r = await call("POST", "/api/letter", { image: "aGVsbG8=", lang_name: "Russian" }, token); ok(r.status === 200, "Level 1 can explain more letters");
  r = await call("POST", "/api/checkout", { tier: "l3" }, token); ok(r.status === 200 && /billing\.stripe\.test/.test(r.data.url), "paying person who picks another plan goes to Stripe's billing page");
  s.items.data[0].price.id = "price_l3"; mock.state.ml.length = 0;
  r = await hook({ id: "evt_2", type: "customer.subscription.updated", data: { object: s } });
  r = await call("GET", "/api/me", null, token); ok(r.data.tier === "l3", "plan change to Level 3 seen");
  ok(mock.state.ml.some(x => x[0] === "add" && x[2] === "g_l3") && mock.state.ml.some(x => x[0] === "remove" && x[2] === "g_l1"), "MailerLite: moved from Level 1 to Level 3 group");
  s.status = "canceled"; mock.state.ml.length = 0;
  r = await hook({ id: "evt_3", type: "customer.subscription.deleted", data: { object: s } });
  r = await call("GET", "/api/me", null, token); ok(r.data.tier === "free" && r.data.letters.max === 1, "after cancel: back to free");
  ok(mock.state.ml.some(x => x[0] === "add" && x[2] === "g_free") && mock.state.ml.some(x => x[0] === "remove" && x[2] === "g_l3"), "MailerLite: moved to Free group");
  r = await call("POST", "/api/portal", null, token); ok(r.status === 200 && r.data.url, "billing page link for a past customer");
  // a second person who paid but whose webhook never came: plan found from Stripe at sign-in
  const e2 = "second@example.com"; mock.paid(e2, "price_l2");
  await call("POST", "/api/auth/start", { email: e2, lang: "en" }); const code2 = /(\d{6})/.exec(mock.state.mails.at(-1).text)[1];
  r = await call("POST", "/api/auth/verify", { email: e2, code: code2 }); ok(r.data.tier === "l2", "plan found from Stripe at sign-in without a webhook");
  for (let i = 0; i < 5; i++) await call("POST", "/api/auth/verify", { email: e2, code: "123456" });
  await call("POST", "/api/auth/start", { email: e2 }); const code3 = /(\d{6})/.exec(mock.state.mails.at(-1).text)[1];
  for (let i = 0; i < 5; i++) await call("POST", "/api/auth/verify", { email: e2, code: code3 === "123456" ? "654321" : "123456" });
  r = await call("POST", "/api/auth/verify", { email: e2, code: code3 }); ok(r.status === 429, "after 5 wrong tries even the right code is refused");
  r = await call("POST", "/api/logout", null, token); r = await call("GET", "/api/me", null, token); ok(r.status === 401, "sign out ends the session");
} catch (e) { fails++; console.error(e); console.error(log.slice(-3000)); }
try { process.kill(-wr.pid, "SIGTERM"); } catch {} srv.close(); rmSync(".dev.vars", { force: true });
console.log(fails ? `${fails} FAILED` : "all passed"); process.exit(fails ? 1 : 0);
