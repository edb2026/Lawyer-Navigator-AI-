"""Static SEO landing pages for Lawyer Navigator AI (GitHub Pages).

One page per  language x city area x kind of case, e.g. /ru/new-york/brooklyn/immigration-lawyer/
Pages are plain HTML so search engines can read them without running JavaScript.

Rules we keep (see docs/SEO.md):
- Every fact on a page comes from an official source listed in seo/facts.json, with its link.
- Lawyers come only from the official NY attorney registration open data (data.ny.gov).
  NY data has no practice areas, so we match on the firm name and say so on the page.
- No page is generated for an area + case type with no matching lawyers (when --attorneys is given).
- Without --attorneys (sample mode) the lawyer list is loaded live in the browser from data.ny.gov.

Usage:
    python seo/build.py --sample                      # sample pages (live lawyer list)
    python seo/build.py --attorneys data/ny.json      # full build from an export made with
                                                      # backend/app/sources/ny_open_data.py
"""
from __future__ import annotations

import argparse
import html
import json
import os
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://edb2026.github.io/Lawyer-Navigator-AI-/"
FACTS = json.load(open(os.path.join(ROOT, "seo", "facts.json"), encoding="utf-8"))
T = json.load(open(os.path.join(ROOT, "seo", "strings.json"), encoding="utf-8"))
NY_API = "https://data.ny.gov/resource/eqw2-r5nb.json"
ACTIVE = ["Currently registered", "Due to reregister within 30 days of birthday"]

e = lambda s: html.escape(str(s), quote=True)


def url(lang, city, area, cat):
    return f"{lang}/{city}/{area}/{cat}/"


def fmt(s, **kw):
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def page(lang, city_key, area_key, cat_key, langs, attorneys=None):
    L, city, area, cat = T[lang], FACTS["cities"][city_key], FACTS["cities"][city_key]["areas"][area_key], FACTS["categories"][cat_key]
    A = area["name"][lang] if lang in area["name"] else area["name"]["en"]
    C = cat["name"][lang]
    kw = dict(area=A, cat=C, Cat=C[:1].upper() + C[1:], city=city["name"].get(lang, city["name"]["en"]))
    path = url(lang, city_key, area_key, cat_key)
    title = fmt(L["title"], **kw)
    desc = fmt(L["desc"], **kw)
    h1 = fmt(L["h1"], **kw)
    alts = "\n".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}{url(x, city_key, area_key, cat_key)}">' for x in langs)
    alts += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{url("en", city_key, area_key, cat_key)}">'

    # lawyers: static list when we have data, otherwise a live list from the official open data
    words = cat["firm_words"]
    if attorneys is not None:
        # export format of backend/app/sources/ny_open_data.py
        rows = [a for a in attorneys if a.get("county") == area["county"] and a.get("license_status") == "active"
                and any(w in (a.get("firm") or "").upper() for w in words)][:25]
        lis = "".join(f'<li><b>{e(r["first_name"] + " " + r["last_name"])}</b>{" · " + e(r["firm"]) if r.get("firm") else ""} · {e(r.get("city", ""))}'
                      f' · {e(L["registered"])} · NY #{e(r["bar_number"])}</li>' for r in rows)
        lawyers = f'<ul class="law">{lis}</ul>'
    else:
        where = f"county = '{area['county']}' AND status in({','.join(repr(s) for s in ACTIVE)}) AND (" + " OR ".join(f"upper(company_name) like '%{w}%'" for w in words) + ")"
        lawyers = (f'<ul class="law" id="law" data-where="{e(where)}" data-reg="{e(L["registered"])}" data-none="{e(L["none"])}"><li>{e(L["loading"])}</li></ul>'
                   f'<noscript><p>{e(L["noscript"])}</p></noscript>')

    courts = "".join(f'<li><b>{e(c["name"])}</b><br>{e(c["address"])}<br><a href="{e(c["source"])}" rel="noopener">{e(L["source"])}</a></li>' for c in cat.get("courts", []))
    offices = "".join(f'<li><b>{e(o["name"])}</b><br>{e(o["address"])}{"<br>" + e(o["phone"]) if o.get("phone") else ""}<br><a href="{e(o["source"])}" rel="noopener">{e(L["source"])}</a></li>' for o in cat.get("offices", []))
    free = "".join(f'<li><b>{e(f["name"])}</b>{" · ☎ " + e(f["phone"]) if f.get("phone") else ""}<br><a href="{e(f["url"])}" rel="noopener">{e(f["url"])}</a></li>' for f in FACTS["free_help"][city_key] if cat_key in f["cats"])
    tools = "".join(f'<li><a href="{e(u)}" rel="noopener">{e(L["tools"][k])}</a></li>' for k, u in cat.get("tools", []))
    faq = [(fmt(q, **kw), fmt(a, **kw)) for q, a in L["faq"][cat_key]]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Lawyer Navigator AI", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": kw["city"], "item": BASE + f"{lang}/{city_key}/"},
            {"@type": "ListItem", "position": 3, "name": h1, "item": BASE + path}]}]}
    depth = "../" * 4
    return path, f'''<!DOCTYPE html>
<html lang="{lang}" dir="{"rtl" if lang == "ar" else "ltr"}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{BASE}{path}">
{alts}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>
<style>body{{font:17px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:760px;margin:0 auto;padding:16px;color:#1b1f24;background:#fff}}
h1{{font-size:1.9rem;line-height:1.2;margin:.4em 0}}h2{{font-size:1.3rem;margin:1.6em 0 .4em}}a{{color:#0b57d0}}
.cta{{display:inline-block;background:#c9a24a;color:#1a1408;font-weight:700;padding:14px 20px;border-radius:12px;text-decoration:none;margin:8px 0}}
ul{{padding-left:1.2em}}li{{margin:.5em 0}}.note{{background:#fff7e6;border:1px solid #f0d9a8;border-radius:10px;padding:10px 12px;font-size:.92rem}}
.muted{{color:#5b6470;font-size:.9rem}}nav a{{margin-right:10px}}details{{margin:.6em 0}}summary{{font-weight:600;cursor:pointer}}</style>
</head><body>
<nav class="muted"><a href="{depth}demo/">Lawyer Navigator AI</a> › {e(kw["city"])} › {e(A)}</nav>
<h1>{e(h1)}</h1>
<p>{e(fmt(L["intro"], **kw))}</p>
<p><a class="cta" href="{depth}demo/">{e(L["cta"])}</a></p>
<h2>{e(fmt(L["h_lawyers"], **kw))}</h2>
<p class="note">{e(fmt(L["lawyers_note"], **kw))}</p>
{lawyers}
<p><a href="{e(FACTS["ny_lookup"])}" rel="noopener">{e(L["lookup"])}</a></p>
{f'<h2>{e(fmt(L["h_courts"], **kw))}</h2><ul>{courts}</ul>' if courts else ""}
{f'<h2>{e(fmt(L["h_offices"], **kw))}</h2><ul>{offices}</ul>' if offices else ""}
<h2>{e(fmt(L["h_free"], **kw))}</h2><ul>{free}</ul>
{f'<h2>{e(L["h_tools"])}</h2><ul>{tools}</ul>' if tools else ""}
<h2>{e(L["h_faq"])}</h2>
{"".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)}
<p class="muted">{e(L["disclaimer"])} {e(fmt(L["checked"], date=FACTS["checked"]))}</p>
{f"""<script>(async () => {{
  const ul = document.getElementById("law"); if (!ul) return;
  const q = Object.entries({{ "$select": "registration_number,first_name,middle_name,last_name,company_name,city,status", "$where": ul.dataset.where, "$order": "last_name", "$limit": "25" }}).map(([k, v]) => k + "=" + encodeURIComponent(v)).join("&");
  try {{
    const rows = await (await fetch("{NY_API}?" + q)).json(); ul.textContent = "";
    if (!Array.isArray(rows) || !rows.length) {{ const li = document.createElement("li"); li.textContent = ul.dataset.none; ul.append(li); return; }}
    const tc = s => (s || "").toLowerCase().replace(/(^|[\\s'-])\\p{{L}}/gu, c => c.toUpperCase());
    for (const r of rows) {{ const li = document.createElement("li"), b = document.createElement("b");
      b.textContent = tc([r.first_name, r.middle_name, r.last_name].filter(Boolean).join(" "));
      li.append(b, document.createTextNode([r.company_name && " · " + tc(r.company_name), " · " + tc(r.city), " · " + ul.dataset.reg, " · NY #" + r.registration_number].filter(Boolean).join(""))); ul.append(li); }}
  }} catch {{ ul.textContent = ul.dataset.none; }}
}})();</script>""" if attorneys is None else ""}
</body></html>
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--attorneys", help="JSON export of NY attorney registrations")
    ap.add_argument("--sample", action="store_true")
    args = ap.parse_args()
    attorneys = json.load(open(args.attorneys, encoding="utf-8")) if args.attorneys else None
    jobs = FACTS["sample"] if args.sample or attorneys is None else FACTS["full"]
    written = []
    for job in jobs:
        langs = job["langs"]
        for lang in langs:
            path, doc = page(lang, job["city"], job["area"], job["cat"], langs, attorneys)
            if attorneys is not None and "<ul class=\"law\"></ul>" in doc:
                continue   # no matching lawyers: no page
            os.makedirs(os.path.join(ROOT, path), exist_ok=True)
            open(os.path.join(ROOT, path, "index.html"), "w", encoding="utf-8").write(doc)
            written.append(path)
    sm = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{date.today()}</lastmod></url>" for p in written)
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
    print("\n".join(written))


if __name__ == "__main__":
    main()
