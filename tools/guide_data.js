/* Collects the checked data and texts the site already uses (demo/*.js) into seo/guide_data.json,
 * so seo/guides.py can build plain-HTML guide pages from the same facts. Run: node tools/guide_data.js */
const fs = require("fs"), path = require("path"), vm = require("vm");
const ROOT = path.join(__dirname, "..");
const ctx = { window: { I18N: {} } };
ctx.window.I18N = new Proxy({}, { get: (t, k) => (t[k] ||= {}), set: (t, k, v) => ((t[k] = v), true) });
vm.createContext(ctx);
const load = f => vm.runInContext(fs.readFileSync(path.join(ROOT, "demo", f), "utf8"), ctx, { filename: f });
for (const f of ["states.js", "free-states.js", "i18n.js", "i18n-more.js", "i18n-reviews.js", "i18n-congress.js"]) {
  try { load(f); } catch (e) { console.error("skip", f, e.message); }
}
// congress.js is large; only its "checked" date is needed
const cg = fs.readFileSync(path.join(ROOT, "demo", "congress.js"), "utf8").match(/"checked":"([0-9-]+)"/);
const W = ctx.window, LANGS = ["en", "es", "ru"];
const KEYS = /^(cg_|fs_|free_(title|sub|note|criminal)$|det_probono$|imm_|disclaimer$)/;
const text = {};
for (const l of LANGS) {
  text[l] = {};
  for (const [k, v] of Object.entries(W.I18N[l] || {})) if (KEYS.test(k)) text[l][k] = v;
}
const out = {
  states: (W.ALL_STATES || []).map(s => ({ code: s.code, name: s.name })),
  free_states: W.FREE_STATES, free_links: W.FREE_LINKS, aba_no: W.ABA_NO,
  free_checked: W.FREE_STATES_CHECKED, congress_checked: cg ? cg[1] : null, text,
};
for (const k of ["states", "free_states", "free_links"]) if (!out[k] || !Object.keys(out[k]).length) throw new Error("missing " + k);
fs.writeFileSync(path.join(ROOT, "seo", "guide_data.json"), JSON.stringify(out, null, 1) + "\n");
console.log("guide_data.json:", out.states.length, "states,", Object.keys(out.free_states).length, "free-help states");
