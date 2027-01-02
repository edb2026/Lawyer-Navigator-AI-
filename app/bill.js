/* BillAlly page (#billally): help with a US hospital bill. Moved here from the edb2026/BillAlly repo (owner's ask 2026-12-31).
   Top: FREE block (hospital financial assistance programs + official links).
   Below: BillAlly as part of Ultimate Access Premium. Premium is not on sale yet, so the tool is in the code but hidden.
   ONE SWITCH: BILL_ON. false = visitors see only the description with "Part of Ultimate Access Premium · coming soon"
   (no price, no buy button). true = the BillAlly form is shown under the description (photo of the bill read in the browser,
   personal numbers removed, then the visitor's own ChatGPT or Claude opens with a ready request). Nothing is stored or sent to us.
   Texts: app/bill-i18n.js (14 languages, built by /mnt/project-files/billally/build.py). Field reader: app/bill-parse.js (BillAlly's parse.js).
   app/app.js is one block, so its helpers are not global: billPage() in app.js calls
   window.billAllyPage({ $, t, esc, backLink, premOpen, LANG }) and this file uses what it is given. */
{
let $, t, esc, backLink, premOpen, LANG = "en";
const BILL_ON = false;
const BILL_IRS = "https://www.irs.gov/charities-non-profits/financial-assistance-policy-and-emergency-medical-care-policy-section-501r4";
const BILL_CMS = "https://www.cms.gov/medical-bill-rights";
const BILL_AI_LANG = { en: "English", es: "Spanish", ru: "Russian", uk: "Ukrainian", zh: "Simplified Chinese", ar: "Arabic", hi: "Hindi", pl: "Polish", tl: "Tagalog", vi: "Vietnamese", ko: "Korean", ht: "Haitian Creole", pt: "Portuguese", bn: "Bengali" };
{ const st = document.createElement("style"); st.id = "bill-css"; st.textContent = `
.blpage h2.blh{font-size:1.25rem;margin:18px 0 8px}
.blpage .blfree{border:1px solid rgba(255,255,255,.18);border-radius:14px;padding:12px 14px;margin:12px 0}
.blpage .blfree ol{margin:6px 0;padding-inline-start:22px;display:grid;gap:6px}
.blpage .blprem{margin:22px 0 8px;padding:14px;border:2px solid #e3c470;border-radius:18px;background:rgba(227,196,112,.06)}
.blpage .blprem h2{margin:0 0 6px;font-size:1.25rem}
.blpage .pmsoon em{font-style:normal;font-size:12px;font-weight:600;background:#14306e;color:#fff;border-radius:999px;padding:2px 10px}
.blpage .mwbig{position:relative;margin:12px 0;padding:14px 14px 12px;border:2px solid #e3c470;border-radius:16px;background:linear-gradient(160deg,#fffaf0,#fdf0cc);color:#1a1a1a}
.blpage .mwbig h3{margin:0 0 6px;padding-inline-start:38px;font-size:18px;line-height:1.25;font-weight:700;color:#14306e}
.blpage .mwnum{position:absolute;top:12px;inset-inline-start:12px;width:28px;height:28px;border-radius:50%;background:#14306e;color:#fff;font-weight:800;display:flex;align-items:center;justify-content:center;font-size:15px}
.blpage .mwbig p{margin:6px 0;font-size:15px}
.blpage .blmore{display:inline-block;background:#14306e;color:#fff;border:0;border-radius:999px;padding:8px 16px;font:inherit;font-weight:600;font-size:14px;cursor:pointer}
.blpage .bltool{margin-top:16px}
.blpage .bltool label{display:block;font-weight:600;font-size:14px;margin:10px 0 4px}
.blpage .bltool input,.blpage .bltool select,.blpage .bltool textarea{width:100%;box-sizing:border-box;padding:10px 12px;border-radius:10px;min-height:44px;font:inherit}
.blpage .bltool textarea{min-height:110px;resize:vertical}
.blpage .bltool fieldset{border:0;padding:0;margin:0 0 16px}
.blpage .bltool legend{font-weight:700;font-size:1.1rem;margin-bottom:4px;padding:0}
.blpage .blgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:0 14px}
.blpage .blscan{border:2px solid #e3c470;border-radius:16px;padding:14px;margin-bottom:14px}
.blpage .blnote{font-size:13px;opacity:.8;margin:6px 0 0}
.blpage .blbar{height:10px;background:rgba(255,255,255,.2);border-radius:99px;overflow:hidden;margin:10px 0 6px}
.blpage .blbar i{display:block;height:100%;width:0;background:#e3c470;transition:width .3s}
.blpage .blthumbs{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.blpage .blthumbs img{width:72px;height:94px;object-fit:cover;border-radius:8px}
.blpage .blauto{outline:2px solid #f08a24!important}
.blpage .blsample{display:inline-block;font-size:13px;opacity:.8;margin:0 0 8px}
.blpage .blgo{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:12px 0}
.blpage #blout{display:none;margin-top:16px;padding-top:12px;border-top:4px solid #e3c470}
.blpage #blout.on{display:block}
.blpage #blptext{white-space:pre-wrap;font-size:13px;max-height:360px;overflow:auto}
`; document.head.appendChild(st); }

window.billAllyPage = function (h) {
  ({ $, t, esc, backLink, premOpen, LANG } = h);
  billDraw();
};
function billDraw() {
  const ex = (href, label) => `<a class="btn gh" href="${esc(href)}" target="_blank" rel="noopener">${esc(label)} ↗</a>`;
  $("#app").innerHTML = `${backLink("#home", "← " + t("nav_home"))}<section class="onepage blpage">
    <h1 class="ptitle"><img src="app/icons/bill.webp" alt="" width="40" height="40" class="ptico"> ${esc(t("ic_bill"))}</h1>
    <div class="cgdisc"><h2>${esc(t("bld_h"))}</h2>${t("bld").map(x => `<p>${esc(x)}</p>`).join("")}</div>
    <div class="aihint"><p>${esc(t("aih_t"))}</p><p class="aiprem">${esc(t("aih_prem"))}</p><p><a class="btn big" href="#lawfinder">${esc(t("aih_btn"))}</a></p></div>
    <p class="nllegal">${esc(t("nl_legal"))}</p>
    <div class="blfree"><h2 class="blh">${esc(t("bl_free_h"))}</h2>
      <p>${esc(t("bl_free_p"))}</p>
      <h3>${esc(t("bl_how_h"))}</h3>
      <ol>${[1, 2, 3].map(i => `<li>${esc(t("bl_how" + i))}</li>`).join("")}</ol>
      <p class="cft">${ex(BILL_CMS, t("bl_l_cms"))}${ex(BILL_IRS, t("bl_l_irs"))}</p></div>
    <div class="blprem"><h2>${esc(t("bl_prem_h"))}</h2>
      <p class="pmsoon"><em>${esc(t("mw_part"))}${BILL_ON ? "" : " · " + esc(t("ab_soon"))}</em></p>
      ${[1, 2, 3].map(i => `<div class="mwbig"><span class="mwnum">${i}</span><h3>${esc(t("bl" + i + "_t"))}</h3><p>${esc(t("bl" + i))}</p></div>`).join("")}
      <p><button type="button" class="blmore" id="blmore">${esc(t("mw_more"))}</button></p>
      ${BILL_ON ? billTool() : ""}</div>
  </section>`;
  $("#blmore").addEventListener("click", () => premOpen());
  if (BILL_ON) billWire();
}

/* ---------- the BillAlly tool (shown only when BILL_ON is true) ---------- */
const billT = k => t("ba_" + k);
function billTool() {
  const inp = (id, key, val, extra = "") => `<div><label for="bl_${id}">${esc(billT(key))}</label><input id="bl_${id}" value="${esc(val)}" ${extra}></div>`;
  return `<form id="blform" class="bltool">
    <div class="blscan"><h3>${esc(billT("scan_t"))}</h3><p>${esc(billT("scan_d"))}</p>
      <button class="btn big" type="button" id="bl_pick">${esc(billT("btn_file"))}</button>
      <p class="blnote">${esc(billT("scan_opts"))}</p>
      <input id="bl_file" type="file" accept="image/*,application/pdf,.pdf" multiple hidden>
      <div class="blbar" id="bl_bar" hidden><i></i></div><p id="bl_msg" role="status"></p>
      <p class="blnote">${esc(billT("scan_note"))}</p><div class="blthumbs" id="bl_thumbs"></div></div>
    <p><b>${esc(billT("scan_or"))}</b></p><span class="blsample" id="bl_sample">${esc(billT("sample"))}</span>
    <fieldset><legend>${esc(billT("lg_hospital"))}</legend><div class="blgrid">
      ${inp("hosp", "l_hosp", "Providence St. Joseph Hospital", "required")}${inp("city", "l_city", "Orange, CA", "required")}
      ${inp("dos", "l_dos", "October 2026")}${inp("svc", "l_svc", "ER visit, CT scan, overnight observation")}</div></fieldset>
    <fieldset><legend>${esc(billT("lg_money"))}</legend><div class="blgrid">
      <div><label for="bl_ins">${esc(billT("l_ins"))}</label><select id="bl_ins">${["Insurance denied the claim", "No insurance", "Insured, but bill is still too high", "Lost coverage (e.g. Medicaid or marketplace)", "Out-of-network surprise bill"].map((v, i) => `<option value="${esc(v)}">${esc(billT("ins" + (i + 1)))}</option>`).join("")}</select></div>
      ${inp("insname", "l_insname", "Blue Shield of California")}${inp("billed", "l_billed", "14,820", 'inputmode="decimal"')}
      ${inp("paid", "l_paid", "250", 'inputmode="decimal"')}${inp("hh", "l_hh", "3", 'inputmode="numeric"')}${inp("inc", "l_inc", "52,000", 'inputmode="decimal"')}</div></fieldset>
    <fieldset><legend>${esc(billT("lg_story"))}</legend><label for="bl_story">${esc(billT("l_story"))}</label>
      <textarea id="bl_story">Insurance denied the claim saying the observation stay was "not medically necessary". The hospital sent me to collections notice after 90 days. Nobody told me about financial assistance. I can't pay this.</textarea>
      <p class="blnote">${esc(billT("note_privacy"))}</p></fieldset>
    <div class="blgo"><button class="btn big" type="submit">${esc(billT("btn_prepare"))}</button></div>
    <div id="blout" aria-live="polite"><h3>${esc(billT("ready_h"))}</h3><p>${esc(billT("ready_p"))}</p><p><b>${esc(billT("steps_p"))}</b></p>
      <div class="blgo"><button class="btn big" type="button" id="bl_gpt">${esc(billT("btn_gpt"))}</button><button class="btn big" type="button" id="bl_cld">${esc(billT("btn_cld"))}</button><button class="btn gh" type="button" id="bl_cpy">${esc(billT("btn_copy"))}</button></div>
      <details><summary>${esc(billT("see_prompt"))}</summary><pre id="blptext"></pre></details>
      <p class="blnote">${esc(billT("disc"))}</p></div>
  </form>`;
}
function billWire() {
  const g = id => document.getElementById("bl_" + id), val = id => g(id).value.trim();
  const IDS = ["hosp", "city", "dos", "svc", "insname", "billed", "paid", "story"];
  let billText = "", prompt = "";
  const fill = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k]);
  const loadJs = (src, test) => new Promise((ok, no) => { if (test()) return ok(); const s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  const PDFB = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/";
  const toCanvas = file => new Promise((ok, no) => { const img = new Image(); img.onload = () => { const k = Math.min(1, 2200 / Math.max(img.width, img.height)); const c = document.createElement("canvas"); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k); const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height); x.drawImage(img, 0, 0, c.width, c.height); ok({ c, url: img.src }); }; img.onerror = no; img.src = URL.createObjectURL(file); });
  async function pdfPages(file, max) {
    await loadJs(PDFB + "pdf.min.js", () => window.pdfjsLib); pdfjsLib.GlobalWorkerOptions.workerSrc = PDFB + "pdf.worker.min.js";
    const doc = await pdfjsLib.getDocument({ data: await file.arrayBuffer() }).promise, out = [];
    for (let i = 1; i <= Math.min(doc.numPages, max); i++) {
      const pg = await doc.getPage(i), tc = await pg.getTextContent(); let text = "", lastY = null;
      for (const it of tc.items) { const y = Math.round(it.transform[5]); text += (lastY !== null && Math.abs(y - lastY) > 2 ? "\n" : " ") + it.str; lastY = y; }
      const vp = pg.getViewport({ scale: 1 }), v2 = pg.getViewport({ scale: Math.min(2.5, 2200 / Math.max(vp.width, vp.height)) });
      const c = document.createElement("canvas"); c.width = v2.width; c.height = v2.height; const x = c.getContext("2d"); x.fillStyle = "#fff"; x.fillRect(0, 0, c.width, c.height);
      await pg.render({ canvasContext: x, viewport: v2 }).promise;
      out.push({ c, url: c.toDataURL("image/jpeg", .6), text: text.trim().length > 80 ? text : "" });
    }
    return out;
  }
  async function scan(files) {
    files = [...files].filter(f => f.type.startsWith("image/") || f.type === "application/pdf" || /\.pdf$/i.test(f.name)); if (!files.length) return;
    const msg = g("msg"), bar = g("bar"), fb = x => bar.firstElementChild.style.width = Math.round(x * 100) + "%";
    g("pick").disabled = true; bar.hidden = false; fb(0); msg.textContent = billT("scan_load"); g("thumbs").innerHTML = "";
    let text = "";
    try {
      const pages = [];
      for (const f of files) { if (pages.length >= 6) break; if (f.type.startsWith("image/")) pages.push(await toCanvas(f)); else pages.push(...await pdfPages(f, 6 - pages.length)); }
      for (const pg of pages) { const im = document.createElement("img"); im.src = pg.url; im.alt = ""; g("thumbs").appendChild(im); }
      let worker = null, page = 0;
      if (pages.some(pg => !pg.text)) {
        await loadJs("https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js", () => window.Tesseract);
        worker = await Tesseract.createWorker("eng", 1, { logger: m => { if (m.status === "recognizing text") { fb((page + m.progress) / pages.length); msg.textContent = fill(billT("scan_read"), { i: page + 1, n: pages.length, p: Math.round(m.progress * 100) }); } } });
      }
      for (; page < pages.length; page++) { const pg = pages[page]; if (pg.text) { text += "\n" + pg.text; fb((page + 1) / pages.length); continue; } const r = await worker.recognize(pg.c); text += "\n" + r.data.text; }
      if (worker) await worker.terminate();
    } catch { msg.textContent = billT("scan_fail"); bar.hidden = true; g("pick").disabled = false; return; }
    fb(1);
    const r = window.parseBill(text);
    for (const id of [...IDS, "hh", "inc"]) { const e = g(id); if (e.value === e.defaultValue) e.value = ""; e.classList.remove("blauto"); }
    g("ins").classList.remove("blauto");
    let n = 0;
    for (const id of IDS) if (r[id]) { g(id).value = r[id]; g(id).classList.add("blauto"); n++; }
    if (r.ins) { g("ins").selectedIndex = r.ins - 1; g("ins").classList.add("blauto"); n++; }
    billText = text.trim().length > 40 ? window.redactBill(text.trim()).slice(0, 3000) : "";
    g("sample").style.display = "none";
    msg.textContent = n ? fill(billT("scan_done"), { n }) + " " + billT("scan_more") : billT("scan_none");
    g("pick").disabled = false; setTimeout(() => { bar.hidden = true; }, 800);
  }
  function build() {
    const lang = BILL_AI_LANG[LANG] || "English";
    return `You are my patient advocate and US medical billing expert. Help me with a hospital bill.

${billText ? "FIRST: the text read from my bill is at the end (scanned, may have errors; personal numbers removed). Ask me once for photos of the bill and any letters (insurance denial, collections notice, Explanation of Benefits) to double-check; if I have none, go on with the text." : "FIRST: ask me to upload photos of my hospital bill and any letters I got (insurance denial, collections notice, Explanation of Benefits). Wait for them, or for me to say I have none."} Then read each document: amounts, dates, codes, denial reason, deadlines, email addresses.

THEN do all of this, explanations in ${lang}:
1. Billing problems: duplicate charges, upcoding, unbundling, care not received, observation vs inpatient, insurance processed wrong, No Surprises Act, balance billing, collections before a financial assistance notice (IRS 501(r): nonprofit hospitals must wait 120 days and notify about the FAP). Only what the documents or my story support.
2. Charity care: my income as % of the current Federal Poverty Level for my household; likely result under this hospital's financial assistance policy and my state's law.
3. Search the web for this hospital's financial assistance policy and the EMAIL address of its financial assistance / patient financial services office. Give the link to the source.
4. If insurance denied: internal appeal and external review steps and deadlines.
5. Step-by-step plan with deadlines.
6. Ready-to-send EMAILS in English (I send everything by email only, no mail or fax): request for financial assistance and a hold on collections; request for an itemized bill with CPT codes; insurance appeal if denied; dispute if errors found. For each: To (exact email), Subject, Body. Use [BLANKS] for my name, account number, member ID, date of birth. Tell me to attach the photos.
7. A short phone script to ask for the right email if you couldn't find it.

MY CASE
Hospital: ${val("hosp")} (${val("city")})
Date of service: ${val("dos")}
Care: ${val("svc")}
Insurance: ${val("ins")}; insurer: ${val("insname") || "none"}
Hospital is asking: $${val("billed")}; I already paid: $${val("paid")}
Household: ${val("hh")} people; income $${val("inc")} per year
My story: ${val("story")}

This is general help, not legal advice; remind me to check contacts before sending.${billText ? "\n\nTEXT READ FROM MY BILL\n" + billText : ""}`;
  }
  const openSide = url => { let w = null; if (screen.availWidth >= 1000) { const W = Math.round(screen.availWidth / 2); w = window.open(url, "billally_ai", `popup=yes,width=${W},height=${screen.availHeight},left=${screen.availWidth - W},top=0`); } if (!w) w = window.open(url, "_blank", "noopener"); if (!w) location.href = url; };
  g("pick").addEventListener("click", () => g("file").click());
  g("file").addEventListener("change", e => { scan(e.target.files); e.target.value = ""; });
  const sc = document.querySelector(".blscan"); sc.addEventListener("dragover", e => e.preventDefault()); sc.addEventListener("drop", e => { e.preventDefault(); scan(e.dataTransfer.files); });
  $("#blform").addEventListener("input", e => e.target.classList?.remove("blauto"));
  $("#blform").addEventListener("submit", e => { e.preventDefault(); prompt = build(); $("#blptext").textContent = prompt; $("#blout").classList.add("on"); $("#blout").scrollIntoView({ behavior: "smooth", block: "start" }); });
  g("gpt").addEventListener("click", () => openSide("https://chatgpt.com/?q=" + encodeURIComponent(prompt)));
  g("cld").addEventListener("click", () => openSide("https://claude.ai/new?q=" + encodeURIComponent(prompt)));
  g("cpy").addEventListener("click", async e => { const b = e.currentTarget; try { await navigator.clipboard.writeText(prompt); b.textContent = billT("copied"); } catch { b.textContent = billT("copy_fail"); } setTimeout(() => { b.textContent = billT("btn_copy"); }, 2500); });
}
/* app.js may have routed to #billally before this file loaded (it then showed its placeholder): route again. */
if (location.hash === "#billally") dispatchEvent(new HashChangeEvent("hashchange"));
}
