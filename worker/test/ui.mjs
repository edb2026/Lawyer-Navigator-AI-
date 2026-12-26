// Pricing page in jsdom against the local Worker (mocked Stripe/Resend/MailerLite). Run: node ui.mjs <repo>
import { JSDOM, VirtualConsole } from "jsdom";
import { spawn, execSync } from "node:child_process";
import { readFileSync, writeFileSync, rmSync } from "node:fs";
import crypto from "node:crypto";
const REPO = process.argv[2] || new URL("../..", import.meta.url).pathname.replace(/\/$/, ""), WK = REPO + "/worker";
const mock = await import(WK + "/test/mock.mjs");
const MP = 8799, WP = 8798, W = `http://127.0.0.1:${WP}`, M = `http://127.0.0.1:${MP}`, ORIGIN = "http://127.0.0.1:8790";
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
writeFileSync(WK + "/.dev.vars", [`STRIPE_SECRET_KEY=sk_test_mock`, `STRIPE_WEBHOOK_SECRET=whsec_test`, `RESEND_API_KEY=re_mock`, `MAILERLITE_API_KEY=ml`, `ANTHROPIC_API_KEY=x`,
  `STRIPE_API_BASE=${M}/stripe`, `RESEND_API_BASE=${M}/resend`, `ML_API_BASE=${M}/ml`, `ANTHROPIC_API_BASE=${M}/claude`, `ALLOWED_ORIGINS=${ORIGIN}`,
  `PRICE_L1=price_l1`, `PRICE_L2=price_l2`, `PRICE_L3=price_l3`, `ML_GROUP_FREE=g0`, `ML_GROUP_L1=g1`, `ML_GROUP_L2=g2`, `ML_GROUP_L3=g3`].join("\n"));
rmSync(WK + "/.wrangler/state", { recursive: true, force: true });
const env = { ...process.env, WRANGLER_SEND_METRICS: "false" };
execSync("npx wrangler d1 execute ln-pay --local --file=schema.sql", { cwd: WK, stdio: "ignore", env });
const srv = await mock.start(MP);
const wr = spawn("npx", ["wrangler", "dev", "--local", "--port", String(WP), "--ip", "127.0.0.1"], { detached: true, cwd: WK, env, stdio: ["ignore", "pipe", "pipe"] }); let wlog = ""; wr.stdout.on("data", d => wlog += d); wr.stderr.on("data", d => wlog += d);
for (let i = 0; i < 60; i++) { try { if ((await fetch(W + "/api/health")).ok) break; } catch {} await new Promise(r => setTimeout(r, 500)); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function page(api, query = "", lang = "ru", token = "") {
  const errs = [], vc = new VirtualConsole(); vc.on("jsdomError", e => errs.push(String(e))); vc.on("error", e => errs.push(String(e)));
  const html = readFileSync(REPO + "/pricing/index.html", "utf8").replace(/<script src="[^"]+"><\/script>/g, "");
  const dom = new JSDOM(html, { url: ORIGIN + "/pricing/" + query, runScripts: "outside-only", pretendToBeVisual: true, virtualConsole: vc });
  const w = dom.window; w.localStorage.setItem("ln-lang", lang); if (token) w.localStorage.setItem("ln-pay-token", token);
  w.fetch = async (u, o = {}) => { try { const r = await fetch(u, { ...o, headers: { ...(o.headers || {}), Origin: ORIGIN } }); if (!r.ok) console.log("HTTP", r.status, u, await r.clone().text()); return r; } catch (e) { console.log("FETCHERR", u, e.message, e.cause && e.cause.message); throw e; } };
  w.HTMLElement.prototype.scrollIntoView = () => {};
  let nav = null; w.__nav = u => { nav = u; };
  w.eval(`window.LN_PAY = { api: ${JSON.stringify(api)} };`);
  w.eval(readFileSync(REPO + "/pricing/i18n.js", "utf8"));
  w.eval(readFileSync(REPO + "/pricing/pay.js", "utf8").replaceAll("location.href = r.data.url", "window.__nav(r.data.url)"));
  await sleep(400);
  return { w, d: w.document, errs, nav: () => nav };
}
const typeIn = (w, id, v) => { w.document.getElementById(id).value = v; };
const submit = (w, id) => w.document.getElementById(id).dispatchEvent(new w.Event("submit", { cancelable: true }));
try {
  // 1. switched off (today's state): page shows, buttons only say payments aren't connected
  let p = await page("");
  ok(p.d.querySelectorAll(".card").length === 4, "4 plans shown");
  ok(p.d.getElementById("title").textContent === "Тарифы" && /Уровень 2/.test(p.d.getElementById("grid").textContent), "Russian texts");
  ok([...p.d.querySelectorAll(".price")].map(x => x.textContent).join("|") === "$0 в месяц|Цена скоро|Цена скоро|Цена скоро", "no prices, 'Цена скоро'");
  ok(!/составление/i.test(p.d.body.textContent), "unfinished 'составление' left out");
  ok(/Мы не даём юридических консультаций/.test(p.d.getElementById("legal").textContent), "legal line shown");
  ok(!p.d.getElementById("banner").hidden, "test banner shown");
  ok(p.d.querySelector('meta[name="robots"]').content.includes("noindex"), "noindex");
  p.d.querySelector('[data-tier="l1"]').click(); await sleep(50);
  ok(/Оплата ещё не подключена/.test(p.d.getElementById("acct").textContent), "with no API: choose says payments are not connected");
  ok(!p.errs.length, "no script errors (off)");
  for (const l of ["en", "es", "ar", "zh", "ht"]) { const q = await page("", "", l); ok(q.d.querySelectorAll(".card li").length === 18 && !q.errs.length && (l !== "ar" || q.d.documentElement.dir === "rtl"), "renders in " + l); }
  // 2. switched on: choose Level 2 before signing in -> email -> code -> Stripe Checkout
  p = await page(W);
  p.d.querySelector('[data-tier="l2"]').click(); await sleep(50);
  ok(!!p.d.getElementById("em"), "choosing a plan asks for email first");
  typeIn(p.w, "em", "phone.user@example.com"); submit(p.w, "f1"); await sleep(600);
  ok(/код из 6 цифр на phone.user@example.com/.test(p.d.getElementById("acct").textContent), "code sent message");
  const code = /(\d{6})/.exec(mock.state.mails.at(-1).text)[1];
  typeIn(p.w, "cd", "000000" === code ? "111111" : "000000"); submit(p.w, "f2"); await sleep(400);
  ok(/Код не подошёл/.test(p.d.getElementById("acct").textContent), "wrong code message");
  typeIn(p.w, "cd", code); submit(p.w, "f2"); await sleep(800);
  ok(/checkout\.stripe\.test/.test(p.nav() || ""), "after sign-in goes straight to Stripe Checkout for the chosen plan");
  ok(mock.state.sessions.at(-1)["line_items[0][price]"] === "price_l2", "Checkout is for Level 2");
  const token = p.w.localStorage.getItem("ln-pay-token");
  // 3. back from Stripe after the test-card payment
  const { c } = mock.paid("phone.user@example.com", "price_l2");
  const raw = JSON.stringify({ id: "evt_ui", type: "checkout.session.completed", data: { object: { customer: c.id, client_reference_id: "phone.user@example.com" } } }), ts = Math.floor(Date.now() / 1000);
  await fetch(W + "/api/stripe/webhook", { method: "POST", headers: { "Stripe-Signature": `t=${ts},v1=${crypto.createHmac("sha256", "whsec_test").update(ts + "." + raw).digest("hex")}` }, body: raw });
  p = await page(W, "?paid=1&lang=ru", "ru", token); await sleep(500);
  const a = p.d.getElementById("acct").textContent;
  ok(/Оплата прошла/.test(a) && /Ваш тариф: Уровень 2/.test(a) && /без ограничений/.test(a), "after payment: 'Оплата прошла', plan Level 2, letters unlimited");
  ok(p.d.querySelector(".card.cur h2").textContent.startsWith("Уровень 2") && !!p.d.querySelector("[data-manage]"), "Level 2 card marked, 'Управлять подпиской' shown");
  p.d.querySelector("[data-manage]").click(); await sleep(400); ok(/billing\.stripe\.test/.test(p.nav() || ""), "manage opens Stripe's billing page");
  p = await page(W, "?paid=0", "ru"); ok(/Оплата отменена/.test(p.d.getElementById("acct").textContent), "cancel message");
  ok(mock.state.ml.some(x => x[2] === "g2"), "MailerLite group Level 2 set");
  
} catch (e) { fails++; console.error(e); console.log(wlog.slice(-2500)); }
try { process.kill(-wr.pid, "SIGTERM"); } catch {} srv.close(); rmSync(WK + "/.dev.vars", { force: true });
console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
