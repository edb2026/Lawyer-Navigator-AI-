"""Static SEO landing pages for Lawyer Navigator AI (GitHub Pages). See docs/SEO.md.

One page per  language x NYC borough x kind of case, e.g. /ru/new-york/brooklyn/immigration-lawyer/
Plain HTML, so search engines read everything without running JavaScript.

- Lawyers come only from the official NYS Attorney Registrations open data (data.ny.gov, eqw2-r5nb).
  That data has no practice areas, so we match on the firm name and say so on every page.
  We publish name, firm, city, registration number and status only (no street, phone or email).
- Every court / office address comes from an official page, linked on the page (seo/facts.json).
- A borough + case type with no matching lawyers gets no page.

Usage:
    python seo/build.py --fetch            # download from data.ny.gov, then build (GitHub Action)
    python seo/build.py --data FILE.json   # build from a saved download
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import time
import urllib.parse
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEO = os.path.join(ROOT, "seo")
BASE = "https://edb2026.github.io/Lawyer-Navigator-AI-/"
NY_API = "https://data.ny.gov/resource/eqw2-r5nb.json"
DATASET_PAGE = "https://data.ny.gov/d/eqw2-r5nb"
ACTIVE = ["Currently registered", "Due to reregister within 30 days of birthday"]
LANGS = ["en", "es", "ru", "zh"]
MAX_LIST = 30

FACTS = json.load(open(os.path.join(SEO, "facts.json"), encoding="utf-8"))
S = {l: json.load(open(os.path.join(SEO, f"strings_{l}.json"), encoding="utf-8")) for l in LANGS}
CITY = "new-york"
AREAS = FACTS["areas"]
CATS = FACTS["categories"]

e = lambda s: html.escape(str(s), quote=True)


def fmt(s, **kw):
    for k, v in kw.items():
        s = s.replace("{" + k + "}", str(v))
    return s


def title_case(s):
    out, up = [], True
    for ch in (s or "").lower():
        out.append(ch.upper() if up and ch.isalpha() else ch)
        up = not ch.isalpha() and ch not in "'"
    return "".join(out)


# ---------- data ----------
def fetch():
    words = sorted({w for c in CATS.values() for w in c["firm_words"]})
    counties = sorted({a["county"] for a in AREAS.values()})
    rows = []
    for county in counties:
        where = (f"county = '{county}' AND state = 'NY' AND status in({','.join(repr(s) for s in ACTIVE)}) AND ("
                 + " OR ".join(f"upper(company_name) like '%{w}%'" for w in words) + ")")
        offset = 0
        while True:
            q = {"$select": "registration_number,first_name,middle_name,last_name,suffix,company_name,city,county,status",
                 "$where": where, "$order": "registration_number", "$limit": "5000", "$offset": str(offset)}
            req = urllib.request.Request(NY_API + "?" + urllib.parse.urlencode(q), headers={"Accept": "application/json", "User-Agent": "LawyerNavigatorAI-SEO-build"})
            tok = os.getenv("NY_SOCRATA_APP_TOKEN")
            if tok:
                req.add_header("X-App-Token", tok)
            batch = json.load(urllib.request.urlopen(req, timeout=120))
            rows += batch
            if len(batch) < 5000:
                break
            offset += 5000
            time.sleep(1)
    return rows


# Employers whose lawyers don't take private clients: courts, prosecutors, government agencies
# (e.g. ICE's own attorneys, immigration judges) and public defender offices.
NOT_FOR_HIRE = ["COURT", "JUDICIARY", "DISTRICT ATTORNEY", "ATTORNEY GENERAL", "PROSECUT", "CORPORATION COUNSEL",
                "DEPARTMENT", "DEPT ", "DEPT.", "OFFICE OF THE", "UNITED STATES", "U.S. ", "U S ", "USA ", "FEDERAL",
                "CUSTOMS ENFORCEMENT", "EXECUTIVE OFFICE FOR IMMIGRATION", "CITIZENSHIP AND IMMIGRATION SERVICES",
                "HOMELAND SECURITY", "STATE OF NEW YORK", "NEW YORK STATE", "NYS ", "CITY OF NEW YORK", "NYC ",
                "COUNTY OF", "POLICE", "BOARD OF", "COMMISSION", "AUTHORITY", "ADMINISTRATION", "AGENCY",
                "LEGAL AID", "PUBLIC DEFENDER", "DEFENDER SERVICE", "DEFENDERS SERVICE", "BRONX DEFENDERS", "NEIGHBORHOOD DEFENDER", "DEFENDERS ASSOCIATION", "DOJ", "IMMIGRATION REVIEW", "HCR", "PROTECTION UNIT", "HOMES AND COMMUNITY RENEWAL", "ASSIGNED COUNSEL", "UNIVERSITY", "SCHOOL OF LAW", "LAW SCHOOL", "BAR ASSOCIATION", "MAYOR", "COLLEGE", "CUNY", "INDEMNI", "COMPENSATION FUND", "CENTER FOR SOCIAL", "BLACK ALLIANCE", "IMMIGRATION COALITION"]


def for_hire(firm):
    f = (firm or "").upper()
    return not any(x in f for x in NOT_FOR_HIRE)


def has_word(firm, words):   # whole words only: "DWI" must not match "GOODWIN" or "WORLDWIDE"
    f = (firm or "").upper()
    return any(re.search(r"(?<![A-Z])" + re.escape(w) + r"(?![A-Z])", f) for w in words)


def matches(rows, area, cat):
    words = CATS[cat]["firm_words"]
    out = {r["registration_number"]: r for r in rows
           if r.get("county") == AREAS[area]["county"] and r.get("status") in ACTIVE
           and has_word(r.get("company_name"), words) and for_hire(r.get("company_name"))}
    return sorted(out.values(), key=lambda r: ((r.get("last_name") or ""), (r.get("first_name") or "")))


# ---------- pages ----------
def path(lang, area, cat):
    return f"{lang}/{CITY}/{area}/{cat}/"


def langs_line(lang, href):
    return " · ".join(f'<a href="{href(x)}" hreflang="{x}">{e(FACTS["lang_names"][x])}</a>' for x in LANGS if x != lang)


def page(lang, area, cat, lawyers, built, today):
    L, C = S[lang]["common"], S[lang]["cats"][cat]
    A = AREAS[area]["name"].get(lang, AREAS[area]["name"]["en"])
    name = C["name"]
    kw = dict(area=A, cat=name, Cat=name[:1].upper() + name[1:])
    p = path(lang, area, cat)
    h1 = fmt(C["h1"], **kw)
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}{path(x, area, cat)}">\n' for x in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE}{path("en", area, cat)}">'
    fc = CATS[cat]
    lis = "".join(
        f'<li><b>{e(title_case(" ".join(x for x in [r.get("first_name"), r.get("middle_name"), r.get("last_name")] if x)) + (" " + r["suffix"].strip() if r.get("suffix") else ""))}</b>'
        f'{" · " + e(title_case(r["company_name"])) if r.get("company_name") else ""}{" · " + e(title_case(r["city"])) if r.get("city") else ""}'
        f' · {e(L["registered"])} · NY #{e(r["registration_number"])}</li>' for r in lawyers[:MAX_LIST])
    court = FACTS["courts"].get(fc.get("court") or "", {})
    courts = fc.get("courts_all") or ([court[area]] if area in court else [])
    li_place = lambda c: f'<li><b>{e(c["name"])}</b><br>{e(c["address"])}{"<br>" + e(c["phone"]) if c.get("phone") else ""}<br><a href="{e(c["source"])}" rel="noopener">{e(L["source"])}</a></li>'
    offices = fc.get("offices", [])
    free = "".join(f'<li><b>{e(f["name"])}</b>{" · ☎ " + e(f["phone"]) if f.get("phone") else ""}<br><a href="{e(f["url"])}" rel="noopener">{e(f["url"])}</a></li>'
                   for f in FACTS["free_help"] if cat in f["cats"])
    tools = "".join(f'<li><a href="{e(u)}" rel="noopener">{e(L["tools"][k])}</a></li>' for k, u in fc.get("tools", []))
    faq = [(fmt(q, **kw), fmt(a, **kw)) for q, a in C["faq"]]
    related = "".join(f'<li><a href="../{c}/">{e(fmt(S[lang]["cats"][c]["h1"], area=A))}</a></li>' for c in CATS if c != cat and (lang, area, c) in built)
    others = "".join(f'<li><a href="../../{a}/{cat}/">{e(fmt(C["h1"], area=AREAS[a]["name"].get(lang, AREAS[a]["name"]["en"])))}</a></li>' for a in AREAS if a != area and (lang, a, cat) in built)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": h1, "url": BASE + p, "inLanguage": lang, "dateModified": today},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Lawyer Navigator AI", "item": BASE + "demo/"},
            {"@type": "ListItem", "position": 2, "name": L["hub_title"], "item": BASE + f"{lang}/{CITY}/"},
            {"@type": "ListItem", "position": 3, "name": h1, "item": BASE + p}]}]}
    return shell(lang, fmt(C["title"], **kw), fmt(C["desc"], **kw), BASE + p, alts, ld, f'''
<nav class="muted"><a href="../../../../demo/">Lawyer Navigator AI</a> › <a href="../../">{e(L["hub_title"])}</a> › {e(A)}</nav>
<h1>{e(h1)}</h1>
<p>{e(fmt(C["intro"], **kw))}</p>
<p><a class="cta" href="../../../../demo/">{e(L["cta"])}</a></p>
<h2>{e(fmt(C["h_lawyers"], **kw))}</h2>
<p class="note">{e(fmt(C["lawyers_note"], **kw))}</p>
<ul class="law">{lis}</ul>
<p class="muted">{e(fmt(L["data_note"], date=today))} <a href="{DATASET_PAGE}" rel="noopener">data.ny.gov</a></p>
<p><a href="{e(FACTS["ny_lookup"])}" rel="noopener">{e(L["lookup"])}</a></p>
{f'<h2>{e(fmt(C["h_courts"], **kw))}</h2><ul>{"".join(li_place(c) for c in courts)}</ul>' if courts and C["h_courts"] else ""}
{f'<h2>{e(fmt(C["h_offices"], **kw))}</h2><ul>{"".join(li_place(o) for o in offices)}</ul>' if offices and C["h_offices"] else ""}
<h2>{e(fmt(C["h_free"], **kw))}</h2><ul>{free}</ul>
{f'<h2>{e(L["h_tools"])}</h2><ul>{tools}</ul>' if tools else ""}
<h2>{e(L["h_faq"])}</h2>
{"".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in faq)}
{f'<h2>{e(fmt(L["h_related"], **kw))}</h2><ul>{related}</ul>' if related else ""}
{f'<h2>{e(fmt(L["h_other_areas"], **kw))}</h2><ul>{others}</ul>' if others else ""}
<p class="muted">{e(L["disclaimer"])} {e(fmt(L["checked"], date=FACTS["checked"]))}</p>
<p class="muted">{langs_line(lang, lambda x: BASE + path(x, area, cat))}</p>''')


def hub(lang, built, counts, today):
    L = S[lang]["common"]
    blocks = ""
    for a, ad in AREAS.items():
        A = ad["name"].get(lang, ad["name"]["en"])
        items = "".join(f'<li><a href="{a}/{c}/">{e(fmt(S[lang]["cats"][c]["h1"], area=A))}</a> <span class="muted">({e(fmt(L["count"], n=counts[(a, c)]))})</span></li>'
                        for c in CATS if (lang, a, c) in built)
        if items:
            blocks += f"<h2>{e(A)}</h2><ul>{items}</ul>"
    p = f"{lang}/{CITY}/"
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}{x}/{CITY}/">\n' for x in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{BASE}en/{CITY}/">'
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": L["hub_title"], "url": BASE + p, "inLanguage": lang, "dateModified": today}
    return shell(lang, L["hub_title"] + " | Lawyer Navigator AI", L["hub_intro"], BASE + p, alts, ld, f'''
<nav class="muted"><a href="../../demo/">Lawyer Navigator AI</a></nav>
<h1>{e(L["hub_title"])}</h1><p>{e(L["hub_intro"])}</p><p><a class="cta" href="../../demo/">{e(L["cta"])}</a></p>
{blocks}<p class="muted">{e(L["disclaimer"])}</p>
<p class="muted">{langs_line(lang, lambda x: f"{BASE}{x}/{CITY}/")}</p>''')


def shell(lang, title, desc, canonical, alts, ld, body):
    return f'''<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canonical}">
{alts}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>
<style>body{{font:17px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:760px;margin:0 auto;padding:16px;color:#1b1f24;background:#fff}}
h1{{font-size:1.9rem;line-height:1.2;margin:.4em 0}}h2{{font-size:1.3rem;margin:1.6em 0 .4em}}a{{color:#0b57d0}}
.cta{{display:inline-block;background:#c9a24a;color:#1a1408;font-weight:700;padding:14px 20px;border-radius:12px;text-decoration:none;margin:8px 0}}
ul{{padding-left:1.2em}}li{{margin:.5em 0}}.note{{background:#fff7e6;border:1px solid #f0d9a8;border-radius:10px;padding:10px 12px;font-size:.92rem}}
.muted{{color:#5b6470;font-size:.9rem}}details{{margin:.6em 0}}summary{{font-weight:600;cursor:pointer}}</style>
</head><body>{body}
</body></html>
'''


def build(rows):
    today = date.today().isoformat()
    for lang in LANGS:                     # start clean: pages that lost all lawyers disappear
        shutil.rmtree(os.path.join(ROOT, lang, CITY), ignore_errors=True)
    lists = {(a, c): matches(rows, a, c) for a in AREAS for c in CATS}
    counts = {k: len(v) for k, v in lists.items()}
    built = {(l, a, c) for l in LANGS for (a, c), v in lists.items() if v}
    written = []
    for (lang, a, c) in sorted(built):
        p = path(lang, a, c)
        os.makedirs(os.path.join(ROOT, p), exist_ok=True)
        open(os.path.join(ROOT, p, "index.html"), "w", encoding="utf-8").write(page(lang, a, c, lists[(a, c)], built, today))
        written.append(p)
    for lang in LANGS:
        p = f"{lang}/{CITY}/"
        os.makedirs(os.path.join(ROOT, p), exist_ok=True)
        open(os.path.join(ROOT, p, "index.html"), "w", encoding="utf-8").write(hub(lang, built, counts, today))
        written.append(p)
    sm = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{today}</lastmod></url>" for p in sorted(written))
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    open(os.path.join(ROOT, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n")
    report = {"built": today, "pages": len(written) - len(LANGS), "hubs": len(LANGS),
              "lawyers_per_page": {f"{a}/{c}": n for (a, c), n in sorted(counts.items())}}
    open(os.path.join(SEO, "last_build.json"), "w").write(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--data")
    args = ap.parse_args()
    rows = fetch() if args.fetch else json.load(open(args.data, encoding="utf-8"))
    build(rows)


if __name__ == "__main__":
    main()
