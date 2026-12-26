/* Paid plans: sign-in by email code, plan and letter count, Stripe Checkout. API in worker/, address in config.js. */
(() => {
  const CFG = window.LN_PAY || {}, API = String(CFG.api || "").replace(/\/+$/, ""), L = window.PAY_I18N || {};
  const TOK = "ln-pay-token";
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let lang = (() => { try { return localStorage.getItem("ln-lang") || ""; } catch { return ""; } })();
  const qlang = new URLSearchParams(location.search).get("lang"); if (qlang && L[qlang]) lang = qlang;
  if (!L[lang]) lang = (navigator.language || "en").slice(0, 2); if (!L[lang]) lang = "en";
  const t = (k, v) => { let s = (L[lang] && L[lang][k]) ?? (L.en && L.en[k]) ?? k; if (v) s = s.replace(/\{(\w+)\}/g, (m, x) => v[x] ?? m); return s; };
  const token = () => { try { return localStorage.getItem(TOK) || ""; } catch { return ""; } };
  const setToken = v => { try { v ? localStorage.setItem(TOK, v) : localStorage.removeItem(TOK); } catch {} };
  async function call(method, path, body) {
    const h = { "Content-Type": "application/json" }, tk = token(); if (tk) h.Authorization = "Bearer " + tk;
    const r = await fetch(API + path, { method, headers: h, body: body ? JSON.stringify(body) : undefined });
    let data = null; try { data = await r.json(); } catch {}
    if (r.status === 401 && tk) setToken("");
    return { status: r.status, data: data || {} };
  }
  // shared with the site (demo/app.js) for the letter limit
  window.LNPay = { on: !!API, api: API, token, setToken, call, t: (k, v, lg) => { const o = lang; if (lg && L[lg]) lang = lg; const s = t(k, v); lang = o; return s; } };

  const grid = document.getElementById("grid"); if (!grid) return;   // the rest is only for the pricing page
  const ST = { me: null, step: "", email: "", msg: "", msgOk: false, busy: false };
  const TIERS = [
    ["free", "free_name", null, ["free_1", "free_2"]],
    ["l1", "l1_name", 1, ["l1_1", "l1_2", ["l1_3", ["l1_3a", "l1_3b", "l1_3c", "l1_3d", "l1_3e", "l1_3f"]]]],
    ["l2", "l2_name", 1, ["l2_1", "l2_2", "l2_3", "l2_4"]],
    ["l3", "l3_name", 1, ["l3_1", "l3_2", "l3_3"]],
  ];
  const tierName = k => t((TIERS.find(x => x[0] === k) || TIERS[0])[1]);
  const $ = id => document.getElementById(id);
  function say(m, good) { ST.msg = m; ST.msgOk = !!good; }
  function render() {
    document.documentElement.lang = lang; document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = t("title") + " · Smart Lawyer Navigator";
    $("back").textContent = t("back"); $("title").textContent = t("title"); $("sub").textContent = t("sub"); $("legal").textContent = t("legal");
    $("lang").setAttribute("aria-label", t("lang"));
    $("lang").innerHTML = (window.PAY_LANGS || [["en", "English"]]).map(([c, n]) => `<option value="${c}"${c === lang ? " selected" : ""}>${esc(n)}</option>`).join("");
    const test = CFG.test !== false;
    $("banner").hidden = !test; $("banner").textContent = t("test_banner") + (API && test ? " " + t("test_card") : "");
    const cur = ST.me ? ST.me.tier : null;
    grid.innerHTML = TIERS.map(([k, nk, paid, items]) => {
      const li = items.map(x => Array.isArray(x) ? `<li>${esc(t(x[0]))}<ul>${x[1].map(y => `<li>${esc(t(y))}</li>`).join("")}</ul></li>` : `<li>${esc(t(x))}</li>`).join("");
      const price = paid ? esc(t("price_soon")) : `$0 <small>${esc(t("per_month"))}</small>`;
      let btn = "";
      if (cur === k) btn = paid ? `<button class="btn ghost" data-manage="1">${esc(t("manage"))}</button>` : `<button class="btn ghost" disabled>${esc(t("current"))}</button>`;
      else if (paid) btn = `<button class="btn" data-tier="${k}"${ST.busy ? " disabled" : ""}>${esc(t("choose"))}</button>`;
      return `<section class="card${cur === k ? " cur" : ""}"><h2>${esc(t(nk))}${cur === k ? `<span class="badge">${esc(t("current"))}</span>` : ""}</h2><div class="price">${price}</div><ul>${li}</ul>${btn}</section>`;
    }).join("");
    $("acct").innerHTML = acct();
    wire();
  }
  function acct() {
    const msg = ST.msg ? `<p class="msg ${ST.msgOk ? "ok" : "bad"}" role="status">${esc(ST.msg)}</p>` : "";
    if (ST.me) {
      const lt = ST.me.letters || {}, left = lt.max == null ? t("letters_unl") : t("letters_left", { n: Math.max(0, lt.max - (lt.used || 0)), max: lt.max });
      return `${msg}<p>${esc(t("signed_as", { email: ST.me.email }))}</p><p><b>${esc(t("tier_now", { tier: tierName(ST.me.tier) }))}</b></p><p class="small muted">${esc(left)}</p>
        <div class="row">${ST.me.tier !== "free" ? `<button class="btn ghost" data-manage="1">${esc(t("manage"))}</button>` : ""}<button class="linkbtn" id="out">${esc(t("signout"))}</button></div>`;
    }
    if (ST.step === "email") return `${msg}<form id="f1"><label for="em">${esc(t("email_label"))}</label><input id="em" type="email" inputmode="email" autocomplete="email" required placeholder="${esc(t("email_ph"))}" value="${esc(ST.email)}">
      <p class="small muted">${esc(t("why_email"))}</p><button class="btn" ${ST.busy ? "disabled" : ""}>${esc(t("send_code"))}</button></form>`;
    if (ST.step === "code") return `${msg}<form id="f2"><p class="small">${esc(t("code_sent", { email: ST.email }))}</p><label for="cd">${esc(t("code_label"))}</label>
      <input id="cd" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" required>
      <div class="row"><button class="btn" ${ST.busy ? "disabled" : ""}>${esc(t("verify"))}</button></div><p class="small"><button type="button" class="linkbtn" id="other">${esc(t("other_email"))}</button></p></form>`;
    return `${msg}<p class="small muted">${esc(t("why_email"))}</p><button class="btn ghost" id="in">${esc(t("signin"))}</button>`;
  }
  const ERR = { bad_email: "bad_email", wrong_code: "wrong_code", expired: "expired", too_many: "too_many" };
  function wire() {
    $("lang").onchange = e => { lang = e.target.value; try { localStorage.setItem("ln-lang", lang); } catch {} render(); };
    const go = (step) => { if (!API) { say(t("no_api")); render(); return; } ST.step = step; ST.msg = ""; render(); const f = $(step === "code" ? "cd" : "em"); if (f) f.focus(); };
    if ($("in")) $("in").onclick = () => go("email");
    if ($("other")) $("other").onclick = () => go("email");
    if ($("out")) $("out").onclick = async () => { await call("POST", "/api/logout"); setToken(""); ST.me = null; ST.step = ""; ST.msg = ""; render(); };
    if ($("f1")) $("f1").onsubmit = async e => { e.preventDefault(); ST.email = $("em").value.trim(); ST.busy = true; render();
      const r = await call("POST", "/api/auth/start", { email: ST.email, lang }).catch(() => ({ status: 0, data: {} })); ST.busy = false;
      if (r.status === 200) { ST.step = "code"; ST.msg = ""; render(); $("cd").focus(); } else { say(t(ERR[r.data.error] || "err")); render(); } };
    if ($("f2")) $("f2").onsubmit = async e => { e.preventDefault(); ST.busy = true; const code = $("cd").value; render();
      const r = await call("POST", "/api/auth/verify", { email: ST.email, code }).catch(() => ({ status: 0, data: {} })); ST.busy = false;
      if (r.status === 200 && r.data.token) { setToken(r.data.token); ST.me = r.data; ST.step = ""; ST.msg = ""; if (ST.want) return buy(ST.want); render(); }
      else { say(t(ERR[r.data.error] || "err")); if (r.data.error === "expired" || r.data.error === "too_many") ST.step = "email"; render(); } };
    grid.querySelectorAll("[data-tier]").forEach(b => b.onclick = () => buy(b.dataset.tier));
    document.querySelectorAll("[data-manage]").forEach(b => b.onclick = manage);
  }
  const toAcct = () => { const a = $("acct"); if (a.scrollIntoView) a.scrollIntoView({ behavior: "smooth", block: "center" }); };
  async function buy(tier) {
    if (!API) { say(t("no_api")); render(); toAcct(); return; }
    if (!ST.me) { ST.want = tier; ST.step = "email"; say(""); render(); toAcct(); $("em").focus(); return; }
    ST.want = null; ST.busy = true; render();
    const r = await call("POST", "/api/checkout", { tier, lang }).catch(() => ({ status: 0, data: {} })); ST.busy = false;
    if (r.status === 200 && r.data.url) { location.href = r.data.url; return; }
    say(t(r.status === 503 ? "no_api" : "err")); render();
  }
  async function manage() {
    const r = await call("POST", "/api/portal").catch(() => ({ status: 0, data: {} }));
    if (r.status === 200 && r.data.url) location.href = r.data.url; else { say(t("err")); render(); }
  }
  async function load(fresh) {
    if (!API || !token()) return;
    const r = await call("GET", "/api/me" + (fresh ? "?fresh=1" : "")).catch(() => ({ status: 0, data: {} }));
    if (r.status === 200) ST.me = r.data;
  }
  (async () => {
    const q = new URLSearchParams(location.search);
    if (q.get("paid") === "1") say(t("paid_ok"), true); else if (q.get("paid") === "0") say(t("paid_cancel"));
    if (location.hash === "#signin" && API && !token()) ST.step = "email";
    render(); await load(q.get("paid") === "1"); render();
    if (q.get("paid") === "1" && ST.me && ST.me.tier === "free") setTimeout(async () => { await load(true); render(); }, 4000);   // the webhook can come a few seconds later
  })();
})();
