"""Immigration news page for Smart Lawyer Navigator (GitHub Pages). See docs/NEWS.md.

Free version: pulls headlines from official U.S. government sources, keeps them in news/items.json
and writes /<lang>/immigration-news/ for every site language. Each item links to the official
original. Item text stays in English unless translation is switched on (news/translate.py).

Sources (no API key needed): 9 official sources, see news/enrich.py
- USCIS "All News" RSS feed (falls back to the USCIS News Releases feed)
- Federal Register API: USCIS, EOIR, ICE (all), DHS, CBP, State Department (immigration-related only),
  presidential documents (immigration-related only); routine paperwork notices are skipped
- White House presidential actions feed, State Department Visa Bulletin page,
  Congress (GovInfo feeds: new laws, bills passed by both chambers, new bills; immigration-related only)
Each item gets a status (proposed / adopted / in effect / rescinded / paused / blocked), an effective date
when the source gives one, the topics it may affect, and a link to a later document that cancelled it.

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
LB = json.load(open(os.path.join(NEWS, "labels.json"), encoding="utf-8"))   # status / template / new sources, 14 langs
AI = json.load(open(os.path.join(NEWS, "ai.json"), encoding="utf-8"))       # "Explain with AI" list
GLOSS = json.load(open(os.path.join(NEWS, "gloss.json"), encoding="utf-8"))  # search words in each language
NOTE = json.load(open(os.path.join(ROOT, "seo", "site_note.json"), encoding="utf-8"))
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
SKIP_TITLE = re.compile(r"information collection|currently approved collection|collection of information|paperwork reduction|privacy act of 1974|system of records|"
                        r"sunshine act|meeting|indict|guilty|sentenc|convict|\bcharged\b|"
                        r"arrest|extradit|fraud ring|\bvot(er|ing)\b", re.I)

e = lambda s: html.escape(str(s), quote=True)



NATIVE = {"en": "English", "es": "Español", "ru": "Русский", "zh": "中文", "ar": "العربية", "hi": "हिन्दी", "pl": "Polski",
          "tl": "Tagalog", "vi": "Tiếng Việt", "ko": "한국어", "ht": "Kreyòl ayisyen", "uk": "Українська", "pt": "Português", "bn": "বাংলা"}
def langsel(lang):
    """Language switcher: stays on the news page, keeps the #n-... anchor, and remembers the choice for the main site."""
    opts = "".join(f'<option value="{c}"{" selected" if c == lang else ""}>{NATIVE.get(c, c)}</option>' for c in LANGS)
    js = ("try{localStorage.setItem('ln-lang',this.value)}catch(e){};"
          "location.href='/'+this.value+'/immigration-news/'+location.hash")
    return f'<select class="langsel" aria-label="Language" onchange="{js}">{opts}</select>'

def _topic_names():
    """Newsletter topic labels in 14 languages (app/i18n-newsletter.js), reused for "who it may affect"."""
    out = {}
    try:
        src = open(os.path.join(ROOT, "app", "i18n-newsletter.js"), encoding="utf-8").read()
        for m in re.finditer(r'window\.I18N\["(\w+)"\], (\{.*\})\);', src):
            x = json.loads(m.group(2))
            if "nl_topic" in x:
                out[m.group(1)] = x["nl_topic"]
    except Exception as ex:
        print(f"Topic labels not read: {ex}", file=sys.stderr)
    return out


TOPIC_NAMES = _topic_names()


import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "tools"))
import site_disclaimer as _disc   # site-wide disclaimer at the bottom of every page
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import enrich                      # more sources, status, topics, cancellations

def get(url, timeout=60, accept="application/json, application/rss+xml, application/xml, */*"):
    req = urllib.request.Request(url, headers={**UA, "Accept": accept, "Accept-Language": "en-US,en;q=0.9"})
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


def merge(old, new):
    by = {i["id"]: i for i in old}
    for i in new:
        if SKIP_TITLE.search(i["title"]):
            continue
        if i["id"] in by:
            if i["source"] == "vb":                  # the bulletin page has no date: keep the day we first saw it
                i = {**i, "date": by[i["id"]]["date"]}
            keep_tr = by[i["id"]].get("tr", {})
            by[i["id"]] = {**i, "tr": keep_tr} if i["title"] == by[i["id"]]["title"] else {**i, "tr": {}}
        else:
            by[i["id"]] = {**i, "tr": {}}
    items = [i for i in by.values() if not SKIP_TITLE.search(i["title"])]
    pres = {re.sub(r"\W+", " ", i["title"]).strip().lower() for i in items if i["source"] == "fr_presdocu"}
    items = [i for i in items if not (i["source"] == "wh" and re.sub(r"\W+", " ", i["title"]).strip().lower() in pres)]
    return sorted(items, key=lambda i: (i["date"], i["id"]), reverse=True)[:KEEP]


def src_label(i, T, L):
    s = T.get("src_" + i["source"]) or L.get("src_" + i["source"]) or i["source"]
    ag = i.get("agency")
    if ag and i["source"].startswith("fr_") and i["source"] != "fr_presdocu":
        s += " · " + (L.get("ag_" + ag) or ag.upper())
    return s


def anchor(i):
    """Stable anchor of one item on /<lang>/immigration-news/ ("n-" + 10 hex of sha1 of the item id).
    /ru/immigration-news/#n-xxxxxxxxxx opens the page at that item with its "Explain with AI" list open
    (used by the newsletter's "check again" link)."""
    import hashlib
    return "n-" + hashlib.sha1(i["id"].encode("utf-8")).hexdigest()[:10]


def item_html(i, L, T, topic_names, title, summary, inner_lang, tr):
    """One news item in the common template: status, what changed, effective date, who it may affect, later
    document (if cancelled), official source."""
    st = i.get("status", "info")
    row = lambda k, v, attr="": f'<br><span class="f"><span class="fl">{e(L[k])}:</span> <span{attr}>{v}</span></span>'
    h = (f'<span class="muted">{e(i["date"])} · {e(src_label(i, T, L))}</span> '
         f'<span class="nst">{e(L["st_" + st])}</span>'
         + (f' <span class="nst court">⚖ {e(L["st_court"])}</span>' if i.get("court") and st != "blocked" else "")
         + (f' <span class="nst pend">⏳ {e(L["st_pending"])}</span>' if i.get("pending") else "")
         + f'<br><b{inner_lang}><a class="ntitle" href="{e(i["url"])}" rel="noopener">{e(title)}</a></b>')
    if i.get("pending"):
        h += row("f_pub", f'<b>{e(i["date"])}</b>')
    if summary:
        h += row("f_what", e(summary), inner_lang)
    if i.get("eff"):
        h += row("f_eff", f'<b>{e(i["eff"])}</b>')
    if i.get("comments"):
        h += row("f_comments", f'<b>{e(i["comments"])}</b>')
    if i.get("signed"):
        h += row("f_signed", e(i["signed"]))
    if i.get("topics"):
        h += row("f_who", e(" · ".join(topic_names.get(t, t) for t in i["topics"])))
    if i.get("later"):
        x = i["later"]
        h += (f'<br><span class="later">⚠ {e(L["st_" + x["kind"]])}. {e(L["f_later"])}: '
              f'<a href="{e(x["url"])}" rel="noopener" lang="en">{e(x.get("title") or x["url"])}</a>'
              f'{" (" + e(x["date"]) + ")" if x.get("date") else ""}</span>')
    if tr:
        h += f'<br><span class=muted>{e(T["mt"])}</span>'
    h += f'<br><span class="fl">{e(L["f_src"])}:</span> <a href="{e(i["url"])}" rel="noopener">{e(T["orig"])}</a>'
    q = f'{L["ai_q"]}\n\n{title}' + (f'\n{summary}' if summary else "") + f'\n{L["f_src"]}: {i["url"]}\n\n{L["ai_tail"]}'
    btns = "".join(f'<button type="button" class="aib" data-ai="{k}">{e(x["name"])} {"⧉" if x.get("copy") else "↗"}</button>' for k, x in enumerate(AI))
    head = L["ai_btn"].replace("»", "").strip()   # a plain heading, not a button: the AI list is always shown (owner's ask 2027-01-02)
    h += (f'<div class="aiask" data-q="{e(q)}"><div class="aibox"><span class="aih">🤖 {e(head)}</span><span class="muted">{e(L["ai_hint"])}</span>'
          f'<div class="ailist">{btns}</div><span class="muted aimsg" aria-live="polite"></span><span class="muted">{e(L["ai_note"])}</span></div></div>')
    return h


def page(lang, items, today):
    T = UI[lang]
    lis = ""
    L = LB[lang]
    topic_names = TOPIC_NAMES.get(lang) or TOPIC_NAMES.get("en", {})
    for i in items[:SHOW]:
        tr = (i.get("tr") or {}).get(lang) if lang != "en" else None
        title, summary = (tr["title"], tr.get("summary", "")) if tr else (i["title"], i.get("summary", ""))
        inner_lang = "" if tr or lang == "en" else ' lang="en" dir="ltr"'
        txt = i["title"] + " " + (i.get("summary") or "")
        kw = " ".join(GLOSS["words"].get(lang, {}).get(k, "") for k, rx in GLOSS["rx"].items() if re.search(rx, txt, re.I))
        lis += f'<li id="{anchor(i)}" class="st-{e(i.get("status", "info"))}" data-k="{e(kw.strip())}">' + item_html(i, L, T, topic_names, title, summary, inner_lang, tr) + '</li>'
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
<meta name="description" content="{e(LB[lang]["intro"])}">
<link rel="canonical" href="{BASE}{p}">
{alts}
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")}</script>
<style>:root{{color-scheme:dark}}body{{font:17px/1.55 Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:760px;margin:0 auto;padding:16px;color:#ece7da;
background:radial-gradient(1100px 560px at 50% -200px,rgba(201,162,74,.13),transparent 70%),#0b0d12}}
h1{{font-family:"Cormorant Garamond",Georgia,serif;font-size:2.1rem;line-height:1.15;margin:.4em 0;color:#f4ecd6}}a{{color:#e6c87a}}
.top{{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:6px 0 14px;border-bottom:1px solid #2a2f3c;margin-bottom:10px}}
.langsel{{min-height:40px;padding:6px 8px;border:1px solid #c9a24a;border-radius:8px;background:#151922;color:#ece7da;font-size:16px;max-width:150px;flex-shrink:0}}.toplinks{{margin:0 0 6px}}
.logo{{font-family:"Cormorant Garamond",Georgia,serif;font-size:1.25rem;font-weight:700;color:#f4ecd6;text-decoration:none}}
.cta{{display:inline-block;background:linear-gradient(135deg,#f0d68f,#c9a24a 45%,#8a6b2a);color:#1a1408;font-weight:700;padding:14px 20px;border-radius:12px;text-decoration:none;margin:8px 0}}
ul{{list-style:none;padding:0}}li{{background:#151922;border:1px solid #2a2f3c;border-left:3px solid #c9a24a;border-radius:12px;padding:12px 16px;margin:12px 0}}
li b{{color:#f4ecd6}}.note{{background:rgba(227,180,91,.1);border:1px solid rgba(227,180,91,.35);color:#e3b45b;border-radius:10px;padding:10px 12px;font-size:.92rem}}
.muted{{color:#a39d8c;font-size:.9rem}}.fl{{color:#a39d8c}}.f{{display:inline-block;margin-top:4px}}
.nst{{display:inline-block;font-size:.78rem;font-weight:700;padding:1px 8px;border-radius:999px;background:#2a2f3c;color:#ece7da;vertical-align:1px}}
.st-proposed .nst{{background:#3b3420;color:#f0d68f}}.st-adopted .nst{{background:#1e3350;color:#9cc6ff}}.st-in_effect .nst{{background:#1c3b28;color:#8fe0a8}}
.st-rescinded .nst,.st-paused .nst,.st-blocked .nst{{background:#4a1f1f;color:#ffb4a8}}.nst.court{{background:#2a2f3c!important;color:#e6c87a!important}}.nst.pend{{background:#3a2a10!important;color:#ffcf70!important}}
.ntitle{{color:#f4ecd6}}.aiask{{margin-top:8px}}.aih{{font-weight:700;color:#f4ecd6;font-size:1rem}}
.aibox{{margin-top:8px;padding:10px 12px;border:1px solid #2a2f3c;border-radius:10px;display:flex;flex-direction:column;gap:6px;font-size:.92rem}}
.ailist{{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}}.aib{{display:block;text-align:center;padding:10px;border-radius:10px;border:1px solid #c9a24a;background:#151922;color:#e6c87a;font-weight:600;font:inherit;text-decoration:none;cursor:pointer;min-height:44px}}
#q{{width:100%;box-sizing:border-box;min-height:50px;padding:12px 14px;border:1px solid #c9a24a;border-radius:12px;background:#151922;color:#ece7da;font-size:16px;margin:6px 0}}li[hidden]{{display:none}}li:target{{border-color:#c9a24a;box-shadow:0 0 0 2px rgba(201,162,74,.45)}}li{{scroll-margin-top:12px}}
.later{{display:inline-block;margin-top:6px;color:#ffb4a8}}.legend{{font-size:.9rem;color:#a39d8c;border-left:3px solid #2a2f3c;padding-left:10px}}.sitenote{{background:rgba(227,180,91,.12);border:1px solid rgba(227,180,91,.45);color:#e3b45b;border-radius:10px;padding:8px 12px;margin:0 0 10px;font-size:.88rem}}</style>
</head><body>
<div class="sitenote">{e(NOTE[lang])}</div>
<div class="top"><a class="logo" href="../../">⚖ Smart Lawyer Navigator</a>{langsel(lang)}</div>
<p class="muted toplinks"><a href="../../#news">{e(T["title"])}</a>{cities}</p>
<h1>{e(T["title"])}</h1>
<p>{e(LB[lang]["intro"])}</p>
<p class="legend">{e(LB[lang]["legend"])}</p>
<p><a class="cta" href="../../#find-immigration/{lang}">{e(T["cta"])}</a></p>
{note}
<p class="muted">{e(T["updated"].replace("{date}", today))}</p>
<input id="q" type="search" autocomplete="off" placeholder="{e(LB[lang]["search_ph"])}" aria-label="{e(LB[lang]["search_ph"])}">
<p class="muted" id="qn" aria-live="polite"></p>
{f"<ul id='list'>{lis}</ul>" if lis else f"<p>{e(T['empty'])}</p>"}
<script>(function(){{var q=document.getElementById("q"),n=document.getElementById("qn"),L=document.querySelectorAll("#list>li");
var norm=function(x){{return (x||"").toLowerCase().normalize("NFKD").replace(/[\\u0300-\\u036f]/g,"").replace(/ё/g,"е")}};
var C=[];try{{var en=new Intl.DisplayNames(["en"],{{type:"region"}}),lo=new Intl.DisplayNames([document.documentElement.lang],{{type:"region"}}),A="ABCDEFGHIJKLMNOPQRSTUVWXYZ";
for(var a=0;a<26;a++)for(var b=0;b<26;b++){{var c=A[a]+A[b],m;try{{m=en.of(c)}}catch(x){{continue}}if(m&&m!==c&&!/unknown/i.test(m))C.push([m.replace(/\\s*\\(.*\\)$/,"").replace(/ - .*$/,""),lo.of(c)])}}}}catch(x){{}}
var H=[].map.call(L,function(li){{var t=li.textContent,dd=li.querySelector(".aiask");if(dd)t=t.replace(dd.textContent," ");var x=C.filter(function(p){{return t.indexOf(p[0])>=0}}).map(function(p){{return p[1]}}).join(" ");return norm(t+" "+(li.getAttribute("data-k")||"")+" "+x)}});
var has=function(h,w){{return h.indexOf(w)>=0||(w.length>=6&&h.indexOf(w.slice(0,-1))>=0)||(w.length>=8&&h.indexOf(w.slice(0,-2))>=0)}};
var AI={json.dumps(AI, ensure_ascii=False)};
document.addEventListener("click",function(ev){{var b=ev.target.closest&&ev.target.closest(".aib");if(!b)return;
var a=AI[+b.getAttribute("data-ai")],d=b.closest(".aiask"),qq=d.getAttribute("data-q"),m=d.querySelector(".aimsg");
if(!a.copy){{window.open(a.url.replace("{{q}}",encodeURIComponent(qq)),"_blank","noopener");return}}
var go=function(){{m.textContent={json.dumps(LB[lang]["ai_copied"])};window.open(a.url,"_blank","noopener")}};
try{{navigator.clipboard.writeText(qq).then(go,go)}}catch(x){{go()}}}});
q&&q.addEventListener("input",function(){{var w=norm(q.value).split(/\\s+/).filter(Boolean),c=0;
L.forEach(function(li,k){{var ok=w.every(function(x){{return has(H[k],x)}});li.hidden=!ok;if(ok)c++}});
n.textContent=w.length?(c?{json.dumps(LB[lang]["search_count"])}.replace("{{n}}",c):{json.dumps(LB[lang]["search_none"])}):""}});
var go2=function(){{var h=location.hash.slice(1);if(!/^n-[0-9a-f]{{10}}$/.test(h))return;var li=document.getElementById(h);if(!li)return;li.hidden=false;
var d=li.querySelector(".aiask");if(d)d.open=true;(d||li).scrollIntoView({{block:"center"}})}};go2();window.addEventListener("hashchange",go2)}})();</script>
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
    today = datetime.now(timezone.utc).date().isoformat()
    new = [] if args.no_fetch else (fetch_uscis() + enrich.fetch_fr_pi(get, text, official) + enrich.fetch_fr_all(get, text, official) + enrich.fetch_wh(get, text, official)
                                    + enrich.fetch_vb(get, official, today) + enrich.fetch_congress(get, text, official))
    items = merge(old, new)
    items = [i for i in items if not enrich.old_congress(i.get("id", ""))]
    if not args.no_fetch:
        enrich.backfill_fr(items, get, text, official)
    enrich.enrich(items, today)
    if not args.no_fetch and not items:
        print("No items fetched and none saved; keeping pages as they are.", file=sys.stderr)
    sys.path.insert(0, NEWS)
    import translate                                   # does nothing unless switched on
    translate.run(items[:SHOW], [l for l in LANGS if l != "en"])
    for i in items:
        i["anchor"] = anchor(i)   # ready-made #anchor for newsletter links: /<lang>/immigration-news/#<anchor>
    json.dump(items, open(ITEMS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # the same list, bundled with the site's app (Smart Lawyer Navigator, section "News")
    js = ("/* generated by news/build_news.py: immigration news from official sources */\n"
          f"window.NEWS_UPDATED = {json.dumps(today)};\nwindow.NEWS_LABELS = {json.dumps(LB, ensure_ascii=False)};\n"
          f"window.NEWS_AI = {json.dumps(AI, ensure_ascii=False)};\n"
          f"window.NEWS_GLOSS = {json.dumps({k: GLOSS[k] for k in ("rx", "words")}, ensure_ascii=False)};\n"
          f"window.NEWS_ITEMS = {json.dumps(items[:SHOW], ensure_ascii=False)};\n")
    open(os.path.join(ROOT, "app", "news.js"), "w", encoding="utf-8").write(js)
    for lang in LANGS:
        d = os.path.join(ROOT, lang, "immigration-news")
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "index.html"), "w", encoding="utf-8").write(page(lang, items, today))
    print(json.dumps({"items": len(items), "newest": items[0]["date"] if items else None,
                      "translated": sum(1 for i in items if i.get("tr"))}))


if __name__ == "__main__":
    main()
