"""Static SEO landing pages for Smart Lawyer Navigator (GitHub Pages). See docs/SEO.md.

One page per language x metro area x kind of case, e.g. /ru/new-york/brooklyn/immigration-lawyer/
Metros live in seo/metros/<slug>/ (facts.json + strings_<lang>.json). A metro with "data": "ny" lists
lawyers from New York State open data; a metro with "data": null (no open lawyer data in that state yet)
gets guide pages: how to check a license in the official search, courts, ICE office, free help, FAQ.
Plain HTML, so search engines read everything without running JavaScript.

- Lawyers come only from the official NYS Attorney Registrations open data (data.ny.gov, eqw2-r5nb).
  That data has no practice areas, so we match on the firm name and say so on every page.
  We publish name, firm, city, registration number and status only (no street, phone or email).
- Every court / office address comes from an official page, linked on the page (seo/facts.json).
- In a "ny" metro, an area + case type with no matching lawyers gets no page.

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
BASE = "https://smartlawyernavigator.com/"
NY_API = "https://data.ny.gov/resource/eqw2-r5nb.json"
DATASET_PAGE = "https://data.ny.gov/d/eqw2-r5nb"
ACTIVE = ["Currently registered", "Due to reregister within 30 days of birthday"]
LANGS = ["en", "es", "ru", "zh"]
MAX_LIST = 30

METROS = ["new-york", "long-island", "miami", "los-angeles", "seattle"]   # order on the cities page
MD = os.path.join(SEO, "metros")
ALL = {m: (json.load(open(os.path.join(MD, m, "facts.json"), encoding="utf-8")),
           {l: json.load(open(os.path.join(MD, m, f"strings_{l}.json"), encoding="utf-8")) for l in LANGS}) for m in METROS}
FACTS = S = AREAS = CATS = CITY = None


import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "tools"))
import site_disclaimer as _disc   # site-wide disclaimer at the bottom of every page

def use(m):          # point the page helpers at one metro
    global FACTS, S, AREAS, CATS, CITY
    FACTS, S = ALL[m]
    AREAS, CATS, CITY = FACTS["areas"], FACTS["categories"], m

# Cities page /<lang>/ that links every metro
TOP = {
    "en": {"title": "Lawyers by city and type of case", "intro": "Choose your city. Each page shows how to check a lawyer's license, the courts and offices that serve the area, free legal help and answers to common questions."},
    "es": {"title": "Abogados por ciudad y tipo de caso", "intro": "Elija su ciudad. Cada página explica cómo verificar la licencia de un abogado y muestra los tribunales y oficinas de la zona, ayuda legal gratuita y respuestas a preguntas frecuentes."},
    "ru": {"title": "Адвокаты по городам и видам дел", "intro": "Выберите свой город. На каждой странице: как проверить лицензию адвоката, суды и офисы этого района, бесплатная юридическая помощь и ответы на частые вопросы."},
    "zh": {"title": "按城市和案件类型查找律师", "intro": "请选择您所在的城市。每个页面介绍如何核实律师执照，并列出当地法院和办公室、免费法律援助以及常见问题解答。"},
}

e = lambda s: html.escape(str(s), quote=True)
DEMO = json.load(open(os.path.join(SEO, "demo_banner.json"), encoding="utf-8"))   # "Demo version" banner, every page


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
    ny = [ALL[m][0] for m in METROS if ALL[m][0].get("data") == "ny"]
    words = sorted({w for f in ny for c in f["categories"].values() for w in c["firm_words"]})
    counties = sorted({a["county"] for f in ny for a in f["areas"].values()})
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
    if FACTS.get("data") != "ny":
        return []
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
                   for f in FACTS["free_help"] if cat in f["cats"] and area in f.get("areas", AREAS))
    tools = "".join(f'<li><a href="{e(u)}" rel="noopener">{e(L["tools"][k])}</a></li>' for k, u in fc.get("tools", []))
    faq = [(fmt(q, **kw), fmt(a, **kw)) for q, a in C["faq"]]
    related = "".join(f'<li><a href="../{c}/">{e(fmt(S[lang]["cats"][c]["h1"], area=A))}</a></li>' for c in CATS if c != cat and (lang, area, c) in built)
    others = "".join(f'<li><a href="../../{a}/{cat}/">{e(fmt(C["h1"], area=AREAS[a]["name"].get(lang, AREAS[a]["name"]["en"])))}</a></li>' for a in AREAS if a != area and (lang, a, cat) in built)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": h1, "url": BASE + p, "inLanguage": lang, "dateModified": today},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Smart Lawyer Navigator", "item": BASE + "demo/"},
            {"@type": "ListItem", "position": 2, "name": TOP[lang]["title"], "item": BASE + f"{lang}/"},
            {"@type": "ListItem", "position": 3, "name": L["hub_title"], "item": BASE + f"{lang}/{CITY}/"},
            {"@type": "ListItem", "position": 4, "name": h1, "item": BASE + p}]}]}
    return shell(lang, fmt(C["title"], **kw), fmt(C["desc"], **kw), BASE + p, alts, ld, f'''
<nav class="muted"><a href="../../../../demo/">Smart Lawyer Navigator</a> › <a href="../../../">{e(TOP[lang]["title"])}</a> › <a href="../../">{e(L["hub_title"])}</a> › {e(A)}</nav>
<h1>{e(h1)}</h1>
<p>{e(fmt(C["intro"], **kw))}</p>
<p><a class="cta" href="../../../../demo/">{e(L["cta"])}</a></p>
<h2>{e(fmt(C["h_lawyers"], **kw))}</h2>
<p class="note">{e(fmt(C["lawyers_note"], **kw))}</p>
{f'<ul class="law">{lis}</ul><p class="muted">{e(fmt(L["data_note"], date=today))} <a href="{DATASET_PAGE}" rel="noopener">data.ny.gov</a></p>' if lis else ""}
<p><a class="{"" if lis else "cta2"}" href="{e(FACTS["lookup"])}" rel="noopener">{e(L["lookup"])}</a></p>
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
        items = "".join(f'<li><a href="{a}/{c}/">{e(fmt(S[lang]["cats"][c]["h1"], area=A))}</a> {f'<span class="muted">({e(fmt(L["count"], n=counts[(a, c)]))})</span>' if FACTS.get("data") == "ny" else ""}</li>'
                        for c in CATS if (lang, a, c) in built)
        if items:
            blocks += f"<h2>{e(A)}</h2><ul>{items}</ul>"
    p = f"{lang}/{CITY}/"
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}{x}/{CITY}/">\n' for x in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{BASE}en/{CITY}/">'
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": L["hub_title"], "url": BASE + p, "inLanguage": lang, "dateModified": today}
    return shell(lang, L["hub_title"] + " | Smart Lawyer Navigator", L["hub_intro"], BASE + p, alts, ld, f'''
<nav class="muted"><a href="../../demo/">Smart Lawyer Navigator</a> › <a href="../">{e(TOP[lang]["title"])}</a></nav>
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
.cta2{{display:inline-block;border:2px solid #0b57d0;font-weight:700;padding:10px 16px;border-radius:12px;text-decoration:none}}
.demo{{background:#fff4d6;border:1px solid #e3b45b;color:#5a4310;border-radius:10px;padding:8px 12px;margin:0 0 12px;font-size:.9rem}}.demo b{{background:#e3b45b;color:#1a1408;border-radius:6px;padding:1px 8px;margin-right:6px}}
.muted{{color:#5b6470;font-size:.9rem}}details{{margin:.6em 0}}summary{{font-weight:600;cursor:pointer}}</style>
</head><body><div class="demo"><b>{e(DEMO[lang][0])}</b> {e(DEMO[lang][1].split(": ", 1)[-1].split("：", 1)[-1])}</div>{body}
<script src="/stats/count.js" defer></script>
</body></html>
'''



_shell_raw = shell
def shell(*a, **k):
    return _disc.add_to(_shell_raw(*a, **k), a[0] if a else k.get("lang"))

def build_metro(m, rows, today, written, report):
    use(m)
    for lang in LANGS:                     # start clean: pages that lost all lawyers disappear
        shutil.rmtree(os.path.join(ROOT, lang, CITY), ignore_errors=True)
    lists = {(a, c): matches(rows, a, c) for a in AREAS for c in CATS}
    counts = {k: len(v) for k, v in lists.items()}
    guide = FACTS.get("data") != "ny"      # no open lawyer data: every area + case type gets a guide page
    built = {(l, a, c) for l in LANGS for (a, c), v in lists.items() if v or guide}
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
    report[m] = {"pages": len(built), "lawyer_data": not guide,
                 "lawyers_per_page": {f"{a}/{c}": n for (a, c), n in sorted(counts.items())} if not guide else None}


def guides_links(lang):
    import guides
    return guides.links_block(lang)


def top(lang, today):
    T = TOP[lang]
    items = ""
    for m in METROS:
        f, st = ALL[m]
        L = st[lang]["common"]
        areas = ", ".join(a["name"].get(lang, a["name"]["en"]) for a in f["areas"].values())
        items += f'<li><a href="{m}/"><b>{e(L["hub_title"])}</b></a><br><span class="muted">{e(areas)}</span></li>'
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}{x}/">\n' for x in LANGS) + f'<link rel="alternate" hreflang="x-default" href="{BASE}en/">'
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": T["title"], "url": BASE + f"{lang}/", "inLanguage": lang, "dateModified": today}
    L0 = ALL[METROS[0]][1][lang]["common"]
    return shell(lang, T["title"] + " | Smart Lawyer Navigator", T["intro"], BASE + f"{lang}/", alts, ld, f'''
<nav class="muted"><a href="../demo/">Smart Lawyer Navigator</a></nav>
<h1>{e(T["title"])}</h1><p>{e(T["intro"])}</p><p><a class="cta" href="../demo/">{e(L0["cta"])}</a></p>
<ul>{items}</ul>{guides_links(lang)}<p class="muted">{e(L0["disclaimer"])}</p>
<p class="muted">{" · ".join(f'<a href="{BASE}{x}/" hreflang="{x}">{e(ALL[METROS[0]][0]["lang_names"][x])}</a>' for x in LANGS if x != lang)}</p>''')


# Every crawler may read the site. OAI-SearchBot (ChatGPT search), Googlebot and Bingbot are named
# so the rule is explicit. GPTBot (OpenAI model training) is blocked: owner's decision, 2026-12-27.
# Blocking GPTBot does not affect ChatGPT search, which uses OAI-SearchBot.
ROBOTS = f"""User-agent: *
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: Googlebot
Allow: /

User-agent: Bingbot
Allow: /

User-agent: GPTBot
Disallow: /

Sitemap: {BASE}sitemap.xml
"""


def build(rows):
    today = date.today().isoformat()
    written, report = [], {}
    for m in METROS:
        build_metro(m, rows, today, written, report)
    for lang in LANGS:
        p = f"{lang}/"
        open(os.path.join(ROOT, p, "index.html"), "w", encoding="utf-8").write(top(lang, today))
        written.append(p)
    import guides                                       # plain-HTML guide pages (seo/guides.py)
    guides.build_guides(today, written)
    ui = os.path.join(ROOT, "news", "ui.json")          # news pages are written by news/build_news.py
    if os.path.exists(ui):
        written += [f"{l}/immigration-news/" for l in json.load(open(ui, encoding="utf-8"))]
    written.append("demo/")                             # the main app page
    sm = "".join(f"<url><loc>{BASE}{p}</loc><lastmod>{today}</lastmod></url>" for p in sorted(written))
    open(os.path.join(ROOT, "sitemap.xml"), "w").write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{sm}</urlset>\n')
    open(os.path.join(ROOT, "robots.txt"), "w").write(ROBOTS)
    out = {"built": today, "pages": sum(r["pages"] for r in report.values()), "urls_in_sitemap": len(written), "metros": report}
    open(os.path.join(SEO, "last_build.json"), "w").write(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "metros"} | {m: r["pages"] for m, r in report.items()}, indent=1))


# ---------- lawyer list bundled with the app (demo/ny-lawyers.js) ----------
# Same official data and the same filters as the pages; used by the app's New York search.
# Keep APP_WORDS in step with NY_FIRM_WORDS in demo/app.js.
APP_COUNTIES = ["New York", "Kings", "Queens", "Bronx", "Richmond", "Nassau", "Suffolk", "Westchester"]
APP_WORDS = {"immigration-detention": ["IMMIGRATION", "DEPORTATION"], "workers-comp": ["COMPENSATION", "INJURY"],
             "landlord-tenant": ["LANDLORD", "TENANT"], "dui": ["DUI", "DWI", "CRIMINAL"], "traffic": ["TRAFFIC"],
             "disability": ["DISABILITY", "SOCIAL SECURITY"], "car-accident": ["INJURY", "ACCIDENT"],
             "personal-injury": ["INJURY", "ACCIDENT"], "medical-malpractice": ["MALPRACTICE", "INJURY"],
             "immigration": ["IMMIGRATION", "IMMIGRANT"], "family": ["FAMILY LAW", "DIVORCE", "MATRIMONIAL"],
             "criminal-defense": ["CRIMINAL", "DEFENSE"], "employment": ["EMPLOYMENT", "LABOR"], "bankruptcy": ["BANKRUPTCY"],
             "estate-planning": ["ESTATE", "ELDER", "TRUSTS"], "real-estate": ["REAL ESTATE", "LANDLORD", "TENANT"],
             "business": ["BUSINESS", "CORPORATE"], "civil-litigation": ["LITIGATION", "TRIAL"], "consumer-protection": ["CONSUMER"]}
APP_PER = 40   # per county and kind of case, most years of practice first


def fetch_app():
    words = sorted({w for ws in APP_WORDS.values() for w in ws})
    rows = []
    for county in APP_COUNTIES:
        where = (f"county = '{county}' AND state = 'NY' AND status in({','.join(repr(x) for x in ACTIVE)}) AND ("
                 + " OR ".join(f"upper(company_name) like '%{w}%'" for w in words) + ")")
        offset = 0
        while True:
            q = {"$select": "registration_number,first_name,middle_name,last_name,suffix,company_name,city,county,year_admitted,status",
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


def write_app_list(rows, today):
    extra, rep = imm_verify()
    rep["built"] = today
    open(os.path.join(SEO, "ny_imm_report.json"), "w", encoding="utf-8").write(json.dumps(rep, ensure_ascii=False, indent=1) + "\n")
    print(f"immigration attorneys from firm websites: {rep.get('kept', 0)} kept of {rep.get('checked', 0)} checked")
    prac, prep = imm_verify("ny_prac_candidates.json")
    prep["built"] = today
    prep["by_cat"] = {k: sum(1 for r in prac if k in r.get("cats", [])) for k in sorted({x for r in prac for x in r.get("cats", [])})}
    open(os.path.join(SEO, "ny_prac_report.json"), "w", encoding="utf-8").write(json.dumps(prep, ensure_ascii=False, indent=1) + "\n")
    print(f"other practice areas from firm websites: {prep.get('kept', 0)} kept of {prep.get('checked', 0)} checked")
    keep = {}
    for county in APP_COUNTIES:
        for cat, words in APP_WORDS.items():
            hit = [r for r in rows if r.get("county") == county and r.get("status") in ACTIVE
                   and has_word(r.get("company_name"), words) and for_hire(r.get("company_name"))]
            hit.sort(key=lambda r: (r.get("year_admitted") or "9999", r.get("last_name") or ""))
            for r in hit[:APP_PER]:
                keep[r["registration_number"]] = {k: r.get(k) for k in ["registration_number", "first_name", "middle_name", "last_name", "suffix",
                                                                         "company_name", "city", "county", "year_admitted", "status"] if r.get(k)}
    data = sorted(keep.values(), key=lambda r: r["registration_number"])
    js = ("/* generated by seo/build.py from NYS Attorney Registrations (data.ny.gov, eqw2-r5nb): lawyers whose firm name\n"
          " * matches a kind of case, with active registration; courts, prosecutors, agencies and public defenders left out. */\n"
          f"window.NY_LAWYERS_UPDATED = {json.dumps(today)};\nwindow.NY_LAWYERS = {json.dumps(data, ensure_ascii=False, separators=(',', ':'))};\n"
          "/* immigration attorneys whose firm's own website says they handle immigration cases, each matched to one active\n"
          " * registration in the same official data (seo/ny_imm_candidates.json, report in seo/ny_imm_report.json) */\n"
          f"window.NY_IMM_EXTRA = {json.dumps(extra, ensure_ascii=False, separators=(',', ':'))};\n"
          "/* attorneys in other practice areas (cats) whose firm's own website says they handle those cases, each matched to one\n"
          " * active registration in the same official data (seo/ny_prac_candidates.json, report in seo/ny_prac_report.json) */\n"
          f"window.NY_PRAC_EXTRA = {json.dumps(prac, ensure_ascii=False, separators=(',', ':'))};\n")
    open(os.path.join(ROOT, "demo", "ny-lawyers.js"), "w", encoding="utf-8").write(js)
    print(f"app list: {len(data)} lawyers")


# ---------- immigration attorneys found on firms' own websites (seo/ny_imm_candidates.json) ----------
# The official data has no practice areas. This list holds attorneys whose firm's own website says they handle
# immigration cases (name, firm, the page that says so, and languages only where that site states them).
# Each one is kept only if the official data has exactly one active registration that fits the name
# (and, where several people share the name, the firm). Unmatched names are listed in seo/ny_imm_report.json.
IMM_STOP = {"LAW", "LAWS", "OFFICE", "OFFICES", "OF", "THE", "AND", "PC", "P", "C", "PLLC", "LLP", "LLC", "GROUP", "FIRM",
            "ASSOCIATES", "ASSOCIATE", "ESQ", "INC", "PARTNERS", "LEGAL", "NEW", "YORK", "NYC", "ATTORNEY", "ATTORNEYS", "AT"}


def imm_norm(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).upper()
    return re.sub(r"[^A-Z' -]", " ", s).strip()


def imm_tokens(s):
    return {w for w in re.split(r"[^A-Z]+", imm_norm(s)) if len(w) >= 3 and w not in IMM_STOP}


def imm_query(where):
    q = {"$select": "registration_number,first_name,middle_name,last_name,suffix,company_name,city,county,state,year_admitted,status",
         "$where": where, "$limit": "1000"}
    req = urllib.request.Request(NY_API + "?" + urllib.parse.urlencode(q), headers={"Accept": "application/json", "User-Agent": "LawyerNavigatorAI-SEO-build"})
    tok = os.getenv("NY_SOCRATA_APP_TOKEN")
    if tok:
        req.add_header("X-App-Token", tok)
    for i in range(3):
        try:
            return json.load(urllib.request.urlopen(req, timeout=60))
        except Exception:
            time.sleep(3 * (i + 1))
    return None


def imm_first(s):
    w = imm_norm(s).replace(".", " ").replace("-", " ").split()
    return w[0] if w else ""


def imm_pick(c, named, byfirm_recs=None):
    """named: every registration (any status) with this last name and a first name starting like the candidate's.
    byfirm_recs: every registration with this last name (for a first name written differently, e.g. Mike / Michael).
    Returns (record, how) or (None, reason)."""
    mid = imm_first(c.get("middle"))
    own = set(imm_norm(c.get("last")).replace("-", " ").split())
    firm = imm_tokens(c.get("firm"))
    def fits(r, toks):
        return bool(toks & imm_tokens(r.get("company_name")))
    def ok(r):
        return r.get("status") in ACTIVE and for_hire(r.get("company_name"))
    if named:
        act = [r for r in named if ok(r)]
        if mid and len(act) > 1:
            act = [r for r in act if imm_norm(r.get("middle_name")).startswith(mid[0])] or act
        withown = firm - own   # the surname alone in a company name ("Law Office of David Roman") is not the same firm
        if len(act) == 1 and (len(named) == 1 or fits(act[0], withown)):
            return act[0], "name+firm" if fits(act[0], withown) else "unique name"
        byfirm = [r for r in act if fits(r, withown)]
        if len(byfirm) == 1:
            return byfirm[0], "name+firm"
        if not act:
            return None, "no active registration"
        return None, f"{len(act)} active registrations with this name"
    # first name written differently: only one active registration whose company shares a firm word that is not the surname
    other = firm - own
    if byfirm_recs and other and len(byfirm_recs) < 1000:
        hits = [r for r in byfirm_recs if ok(r) and fits(r, other)]
        if len(hits) == 1:
            return hits[0], "last name+firm"
    return None, "not found"


def imm_verify(name="ny_imm_candidates.json"):
    path = os.path.join(SEO, name)
    if not os.path.exists(path):
        return [], {}
    cands = json.load(open(path, encoding="utf-8"))
    out, seen, report = [], set(), {"checked": 0, "kept": 0, "not_kept": []}
    for c in cands:
        last = imm_norm(c.get("last"))
        if not last:
            continue
        variants = sorted({last, last.replace("-", " "), last.replace(" ", "-"), (c.get("last") or "").upper().strip()} - {""})
        lw = "upper(last_name) in(" + ",".join("'" + v.replace("'", "''") + "'" for v in variants) + ")"
        f0 = imm_first(c.get("first"))
        named = imm_query(lw + f" AND upper(first_name) like '{f0}%'") if f0 else []
        time.sleep(0.3)
        report["checked"] += 1
        if named is None:
            report["not_kept"].append({"name": f"{c.get('first')} {c.get('last')}", "firm": c.get("firm"), "why": "data.ny.gov did not answer"})
            continue
        byfirm = None
        if not named:
            byfirm = imm_query(lw) or []
            time.sleep(0.3)
        r, how = imm_pick(c, named, byfirm)
        if not r:
            report["not_kept"].append({"name": f"{c.get('first')} {c.get('last')}", "firm": c.get("firm"), "why": how})
            continue
        if r["registration_number"] in seen:
            continue
        seen.add(r["registration_number"])
        rec = {k: r.get(k) for k in ["registration_number", "first_name", "middle_name", "last_name", "suffix",
                                      "company_name", "city", "county", "year_admitted", "status"] if r.get(k)}
        rec.update({"src": c.get("url"), "site_firm": c.get("firm"), "match": how})
        if c.get("cats"):
            rec["cats"] = c["cats"]
        if c.get("langs"):
            rec.update({"langs": c["langs"], "langs_src": c.get("langs_url") or c.get("url")})
        out.append(rec)
    report["kept"] = len(out)
    report["by_match"] = {h: sum(1 for r in out if r["match"] == h) for h in sorted({r["match"] for r in out})}
    out.sort(key=lambda r: r["registration_number"])
    return out, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--data")
    args = ap.parse_args()
    rows = fetch() if args.fetch else json.load(open(args.data, encoding="utf-8"))
    build(rows)
    if args.fetch:
        write_app_list(fetch_app(), date.today().isoformat())


if __name__ == "__main__":
    main()
