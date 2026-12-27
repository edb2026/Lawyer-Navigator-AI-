"""Immigration news page for Smart Lawyer Navigator (GitHub Pages). See docs/NEWS.md.

Free version: pulls headlines from official U.S. government sources, keeps them in news/items.json
and writes /<lang>/immigration-news/ for every site language. Each item links to the official
original. Item text stays in English unless translation is switched on (news/translate.py).

Sources (no API key needed):
- USCIS "All News" RSS feed (falls back to the USCIS News Releases feed)
- Federal Register API: documents from USCIS, the immigration courts (EOIR) and ICE
  (rules, proposed rules, notices; routine paperwork notices are skipped)

Usage:
    python news/build_news.py            # fetch, merge, (translate if enabled), write pages
    python news/build_news.py --no-fetch # rewrite pages from news/items.json only
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEWS = os.path.join(ROOT, "news")
BASE = "https://smartlawyernavigator.com/"
UI = json.load(open(os.path.join(NEWS, "ui.json"), encoding="utf-8"))
DEMO = json.load(open(os.path.join(ROOT, "seo", "demo_banner.json"), encoding="utf-8"))
LANGS = list(UI)                       # en first, then the other 13 site languages
SEO_LANGS = {"en", "es", "ru", "zh"}   # languages that have city pages
ITEMS = os.path.join(NEWS, "items.json")
KEEP = 300                             # items kept in items.json
SHOW = 60                              # items shown on the page
UA = {"User-Agent": "LawyerNavigatorAI-news/1.0 (+https://smartlawyernavigator.com/)"}

USCIS_FEEDS = ["https://www.uscis.gov/news/rss-feed/59144",        # All News
               "https://feeds.feedburner.com/uscis/nBZe"]          # News Releases (mirror)
FR_API = "https://www.federalregister.gov/api/v1/documents.json"
FR_AGENCIES = ["u-s-citizenship-and-immigration-services", "executive-office-for-immigration-review",
               "u-s-immigration-and-customs-enforcement"]
FR_TYPES = {"Rule": "fr_rule", "Proposed Rule": "fr_prorule", "Notice": "fr_notice", "Presidential Document": "fr_presdocu"}

# Routine items that say nothing new to people with an immigration case
SKIP_TITLE = re.compile(r"information collection|paperwork reduction|privacy act of 1974|system of records|"
                        r"sunshine act|meeting|indict|guilty|sentenc|convict|\bcharged\b|"
                        r"arrest|extradit|fraud ring|\bvot(er|ing)\b", re.I)

e = lambda s: html.escape(str(s), quote=True)


import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "tools"))
import site_disclaimer as _disc   # site-wide disclaimer at the bottom of every page

def get(url, timeout=60):
    req = urllib.request.Request(url, headers={**UA, "Accept": "application/json, application/rss+xml, application/xml, */*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def text(s, n=320):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


def official(url):
    host = urllib.parse.urlparse(url or "").hostname or ""
    return url.startswith("https://") and (host.endswith(".gov") or host == "uscis.gov")


def fetch_uscis():
    for feed in USCIS_FEEDS:
        try:
            root = ET.fromstring(get(feed))
        except Exception as ex:                      # site down or blocks the runner: try the next feed
            print(f"USCIS feed failed: {feed}: {ex}", file=sys.stderr)
            continue
        out = []
        for it in root.iter("item"):
            link = (it.findtext("link") or "").strip().replace("http://", "https://", 1)
            title = text(it.findtext("title"), 300)
            try:
                d = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).date().isoformat()
            except Exception:
                continue
            if title and official(link):
                out.append({"id": link, "source": "uscis", "title": title, "url": link, "date": d,
                            "summary": text(it.findtext("description"))})
        if out:
            return out
    return []


def fetch_fr():
    q = [("per_page", "40"), ("order", "newest")] + [("conditions[agencies][]", a) for a in FR_AGENCIES]
    q += [("fields[]", f) for f in ["title", "abstract", "html_url", "publication_date", "type", "document_number"]]
    try:
        data = json.loads(get(FR_API + "?" + urllib.parse.urlencode(q)))
    except Exception as ex:
        print(f"Federal Register failed: {ex}", file=sys.stderr)
        return []
    out = []
    for r in data.get("results", []):
        kind = FR_TYPES.get(r.get("type"))
        if kind and official(r.get("html_url")) and r.get("title"):
            out.append({"id": "fr:" + r["document_number"], "source": kind, "title": text(r["title"], 300),
                        "url": r["html_url"], "date": r["publication_date"], "summary": text(r.get("abstract"))})
    return out


def merge(old, new):
    by = {i["id"]: i for i in old}
    for i in new:
        if SKIP_TITLE.search(i["title"]):
            continue
        if i["id"] in by:
            keep_tr = by[i["id"]].get("tr", {})
            by[i["id"]] = {**i, "tr": keep_tr} if i["title"] == by[i["id"]]["title"] else {**i, "tr": {}}
        else:
            by[i["id"]] = {**i, "tr": {}}
    items = [i for i in by.values() if not SKIP_TITLE.search(i["title"])]
    return sorted(items, key=lambda i: (i["date"], i["id"]), reverse=True)[:KEEP]


def page(lang, items, today):
    T = UI[lang]
    lis = ""
    for i in items[:SHOW]:
        tr = (i.get("tr") or {}).get(lang) if lang != "en" else None
        title, summary = (tr["title"], tr.get("summary", "")) if tr else (i["title"], i.get("summary", ""))
        inner_lang = "" if tr or lang == "en" else ' lang="en" dir="ltr"'
        lis += (f'<li{inner_lang}><span class="muted">{e(i["date"])} · {e(T["src_" + i["source"]])}</span><br>'
                f'<b>{e(title)}</b>{"<br>" + e(summary) if summary else ""}'
                f'{"<br><span class=muted>" + e(T["mt"]) + "</span>" if tr else ""}'
                f'<br><a href="{e(i["url"])}" rel="noopener">{e(T["orig"])}</a></li>')
    p = f"{lang}/immigration-news/"
    alts = "".join(f'<link rel="alternate" hreflang="{x}" href="{BASE}{x}/immigration-news/">\n' for x in LANGS)
    alts += f'<link rel="alternate" hreflang="x-default" href="{BASE}en/immigration-news/">'
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": T["title"], "url": BASE + p,
          "inLanguage": lang, "dateModified": today}
    cities = f' · <a href="../">{e(T["cities"])}</a>' if lang in SEO_LANGS else ""
    others = " · ".join(f'<a href="{BASE}{x}/immigration-news/" hreflang="{x}">{e(UI[x]["name"])}</a>' for x in LANGS if x != lang)
    note = f'<p class="note">{e(T["en_only"])}</p>' if T["en_only"] and not all((i.get("tr") or {}).get(lang) for i in items[:SHOW]) else ""
    return f'''<!DOCTYPE html>
<html lang="{lang}" dir="{T["dir"]}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(T["title"])} | Smart Lawyer Navigator</title>
<meta name="description" content="{e(T["intro"])}">
<link rel="canonical" href="{BASE}{p}">
{alts}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>
<style>:root{{color-scheme:dark}}body{{font:17px/1.55 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:760px;margin:0 auto;padding:16px;color:#ece7da;
background:radial-gradient(1100px 560px at 50% -200px,rgba(201,162,74,.13),transparent 70%),#0b0d12}}
h1{{font-family:"Cormorant Garamond",Georgia,serif;font-size:2.1rem;line-height:1.15;margin:.4em 0;color:#f4ecd6}}a{{color:#e6c87a}}
.top{{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:6px 0 14px;border-bottom:1px solid #2a2f3c;margin-bottom:10px}}
.logo{{font-family:"Cormorant Garamond",Georgia,serif;font-size:1.25rem;font-weight:700;color:#f4ecd6;text-decoration:none}}
.cta{{display:inline-block;background:linear-gradient(135deg,#f0d68f,#c9a24a 45%,#8a6b2a);color:#1a1408;font-weight:700;padding:14px 20px;border-radius:12px;text-decoration:none;margin:8px 0}}
ul{{list-style:none;padding:0}}li{{background:#151922;border:1px solid #2a2f3c;border-left:3px solid #c9a24a;border-radius:12px;padding:12px 16px;margin:12px 0}}
li b{{color:#f4ecd6}}.note{{background:rgba(227,180,91,.1);border:1px solid rgba(227,180,91,.35);color:#e3b45b;border-radius:10px;padding:10px 12px;font-size:.92rem}}
.muted{{color:#a39d8c;font-size:.9rem}}.demo{{background:rgba(227,180,91,.12);border:1px solid rgba(227,180,91,.45);color:#e3b45b;border-radius:10px;padding:8px 12px;margin:0 0 10px;font-size:.88rem}}
.demo b{{background:#e3b45b;color:#1a1408;border-radius:6px;padding:1px 8px;margin-right:6px}}</style>
</head><body>
<div class="demo"><b>{e(DEMO[lang][0])}</b> {e(DEMO[lang][1].split(": ", 1)[-1].split("：", 1)[-1])}</div>
<div class="top"><a class="logo" href="../../demo/">⚖ Smart Lawyer Navigator</a><span class="muted"><a href="../../demo/#news">{e(T["title"])}</a>{cities}</span></div>
<h1>{e(T["title"])}</h1>
<p>{e(T["intro"])}</p>
<p><a class="cta" href="../../demo/">{e(T["cta"])}</a></p>
{note}
<p class="muted">{e(T["updated"].replace("{date}", today))}</p>
{f"<ul>{lis}</ul>" if lis else f"<p>{e(T['empty'])}</p>"}
<p class="muted">{e(T["disclaimer"])}</p>
<p class="muted">{others}</p>
<script src="/stats/count.js" defer></script>
</body></html>
'''



_page_raw = page
def page(*a, **k):
    return _disc.add_to(_page_raw(*a, **k), a[0] if a else k.get("lang"))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true")
    args = ap.parse_args()
    old = json.load(open(ITEMS, encoding="utf-8")) if os.path.exists(ITEMS) else []
    items = merge(old, [] if args.no_fetch else fetch_uscis() + fetch_fr())
    if not args.no_fetch and not items:
        print("No items fetched and none saved; keeping pages as they are.", file=sys.stderr)
    sys.path.insert(0, NEWS)
    import translate                                   # does nothing unless switched on
    translate.run(items[:SHOW], [l for l in LANGS if l != "en"])
    json.dump(items, open(ITEMS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    today = datetime.now(timezone.utc).date().isoformat()
    # the same list, bundled with the site's app (Smart Lawyer Navigator demo, section "News")
    js = ("/* generated by news/build_news.py: immigration news from official sources */\n"
          f"window.NEWS_UPDATED = {json.dumps(today)};\nwindow.NEWS_ITEMS = {json.dumps(items[:SHOW], ensure_ascii=False)};\n")
    open(os.path.join(ROOT, "demo", "news.js"), "w", encoding="utf-8").write(js)
    for lang in LANGS:
        d = os.path.join(ROOT, lang, "immigration-news")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(lang, items, today))
    print(json.dumps({"items": len(items), "newest": items[0]["date"] if items else None,
                      "translated": sum(1 for i in items if i.get("tr"))}))


if __name__ == "__main__":
    main()
