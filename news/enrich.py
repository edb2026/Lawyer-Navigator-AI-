"""More official sources, status, "who it may affect" and cancellations for the immigration news (docs/NEWS.md).

Used by news/build_news.py. Everything here works on plain dicts (items of news/items.json).

The 9 official sources the daily run covers:
  USCIS            - USCIS news RSS + Federal Register documents from USCIS
  DHS              - Federal Register documents from DHS (immigration-related only)
  Federal Register - API (all agencies below)
  EOIR             - Federal Register documents from the immigration courts (EOIR has no news feed)
  State Department - Visa Bulletin page + Federal Register visa documents from the State Department
  White House      - presidential actions feed (immigration-related) + presidential documents in the Federal Register
  ICE              - Federal Register documents from ICE (arrest/criminal press releases are skipped on purpose)
  CBP              - Federal Register documents from CBP (entry/admission-related only, not trade)
  Congress         - GovInfo feeds: new public laws, bills passed by both chambers, new bills (immigration-related only)

Status of an item ("status"):
  proposed  - proposed rule, request for comments, bill
  adopted   - decided (final rule, notice, signed order, new law) but starts later, or start date unknown
  in_effect - its effective date has come
  info      - announcement with no rule status (press release)
  rescinded / paused / blocked - a later official document withdrew, ended, delayed or (court) blocked it;
              "later" then holds that document. Set automatically for Federal Register documents that share a
              regulation number (RIN) or docket, or by hand in news/status_marks.json.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime

FR_API = "https://www.federalregister.gov/api/v1/documents.json"
# Documents on public inspection: filed and readable, but formally published in the Federal Register on a later day.
FR_PI_API = "https://www.federalregister.gov/api/v1/public-inspection-documents/current.json"
FR_FIELDS = ["title", "abstract", "html_url", "publication_date", "type", "document_number", "agencies",
             "effective_on", "comments_close_on", "signing_date", "dates", "regulation_id_numbers", "docket_ids",
             "subtype"]
AGENCY = {  # Federal Register agency slug -> our short code, most specific first
    "u-s-citizenship-and-immigration-services": "uscis",
    "executive-office-for-immigration-review": "eoir",
    "u-s-immigration-and-customs-enforcement": "ice",
    "u-s-customs-and-border-protection": "cbp",
    "state-department": "state",
    "homeland-security-department": "dhs",
}
CORE = ["u-s-citizenship-and-immigration-services", "executive-office-for-immigration-review",
        "u-s-immigration-and-customs-enforcement"]          # everything they publish is immigration
WIDE = ["homeland-security-department", "u-s-customs-and-border-protection", "state-department"]  # filtered by IMM
WH_FEED = "https://www.whitehouse.gov/presidential-actions/feed/"
VB_PAGE = "https://travel.state.gov/content/travel/en/legal/visa-law0/visa-bulletin.html"
# travel.state.gov refuses GitHub's servers (403); USCIS's chart page links each month's bulletin and works there
VB_USCIS = ("https://www.uscis.gov/green-card/green-card-processes-and-procedures/visa-availability-priority-dates/"
            "adjustment-of-status-filing-charts-from-the-visa-bulletin")
GOVINFO = {"plaw": "https://www.govinfo.gov/rss/plaw.xml",
           "bill_enr": "https://www.govinfo.gov/rss/bills-enr.xml",
           "bill": "https://www.govinfo.gov/rss/bills.xml"}
MARKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "status_marks.json")

# Immigration-related text (used for agencies and feeds that publish much else). Agency names are removed first,
# so "Customs and Border Protection" alone does not count.
IMM = re.compile(r"immigra|\baliens?\b|\bvisas?\b|asylum|refugee|naturaliz|citizenship|deport|removal proceeding|"
                 r"expedited removal|\bparole\b|temporary protected status|\bTPS\b|\bDACA\b|deferred action|green card|"
                 r"lawful permanent|nonimmigrant|inadmissib|admission (?:of|to)|border security|southern border|"
                 r"at the border|\bESTA\b|visa waiver|electronic system for travel authorization|"
                 r"entry (?:of (?:aliens|foreign nationals|immigrants|nonimmigrants|certain)|into the United States)|\bE-Verify\b|unaccompanied|H-1B|H-2[AB]|\bI-94\b|"
                 r"travel ban|sanctuar|mass migration|migrants?\b", re.I)
# Congress publishes much more: stricter words, and no simple/concurrent resolutions (they never become law)
CONGRESS_IMM = re.compile(r"Immigration and Nationality Act|immigra|\bvisas?\b|asylum|naturaliz|\baliens?\b|deport|"
                          r"temporary protected status|\bDACA\b|border security|green card|H-1B|refugee (?:admission|status|"
                          r"resettlement|program)|unaccompanied (?:alien|migrant)|E-Verify", re.I)
RESOLUTION = re.compile(r"^\s*(?:H|S)\.\s*(?:Con\.\s*)?Res\.", re.I)
NOT_IMM_TITLE = re.compile(r"^(?:Safety Zone|Security Zone|Drawbridge|Special Local Regulation|Regulated Navigation Area|"
                           r"Anchorage|Navigation and Navigable)|,\s*20\d\d$", re.I)  # Coast Guard rules; observance proclamations
AGENCY_NAMES = re.compile(r"(U\.\s?S\.\s)?Customs and Border Protection|Border Patrol|"
                          r"Immigration and Customs Enforcement|Citizenship and Immigration Services", re.I)

TOPICS = {  # same codes as the newsletter topics (app/app.js NL_TOPICS); labels come from app/i18n-newsletter.js
    "greencard_lottery": r"diversity (?:immigrant )?visa|\bDV-20\d\d|visa lottery|green card lottery",
    "family": r"\bfamil|\bspouse|fianc|\bI-130\b|immediate relative|\bK-1\b",
    "work": r"H-1B|H-2[AB]|\bL-1\b|\bO-1\b|work visa|temporary worker|nonimmigrant worker|employment authorization|"
            r"work permit|\bEAD\b|\bI-765\b|labor certification|\bPERM\b|\bE-Verify\b|employers?\b",
    "eb": r"\bEB-[1-5]\b|employment-based|immigrant investor|\bI-140\b|\bI-526|regional center",
    "students": r"\bF-1\b|\bM-1\b|\bJ-1\b|\bstudents?\b|\bOPT\b|optional practical training|\bSEVIS\b|exchange visitor",
    "visitors": r"\bB-1\b|\bB-2\b|visitor|touris|\bESTA\b|visa waiver|travel ban|port of entry|\bCBP One\b|\bI-94\b|"
                r"entry (?:of (?:aliens|foreign nationals|certain)|into the United States)|visa bond|visa integrity",
    "asylum": r"asylum|refugee|credible fear|withholding of removal|convention against torture|\bI-589\b",
    "tps_parole": r"temporary protected status|\bTPS\b|\bparole\b|\bCHNV\b",
    "daca": r"\bDACA\b|deferred action for childhood",
    "citizenship": r"naturaliz|\bcitizenship\b|\bN-400\b|civics test",
    "visa_bulletin": r"visa bulletin|priority date|final action date",
    "business": r"\bE-1\b|\bE-2\b|treaty investor|treaty trader|entrepreneur",
    "court": r"immigration court|\bEOIR\b|immigration judge|removal proceeding|deport|board of immigration appeals|"
             r"\bBIA\b|removal order|expedited removal",
    "fees_forms": r"\bfees?\b|\bForm [A-Z]-\d|\bForms? I-\d|\bN-\d{3}\b|edition of form|filing (?:location|address)",
}
TOPICS = {k: re.compile(v, re.I) for k, v in TOPICS.items()}

RESCIND = re.compile(r"\b(rescission|rescinding|rescinds?|withdrawal|withdrawing|withdrawn|revocation|revoking|"
                     r"revokes?|repeal|terminat(?:ion|ing|es?)|removal of (?:the )?(?:final |interim )?rule)\b", re.I)
PAUSE = re.compile(r"delay(?:ing|s)? (?:of )?(?:the )?effective date|postpone|\bstay(?:ed|ing)?\b|suspen(?:sion|ds?|ding)|"
                   r"\bpaus(?:e|es|ed|ing)\b", re.I)
COURT = re.compile(r"court order|litigation-related|issued an order|issued a decision|restraining order|\bvacat(?:ur|ed|es|ing)\b|injunction|enjoin|set aside|court decision|court ruling|"
                   r"compliance with (?:a |the )?(?:court|judge)", re.I)
PROPOSED_NOTICE = re.compile(r"request for (?:public )?comments?|comment request|proposed|advance notice", re.I)

MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
MON_ABBR = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "sept": 9,
            "oct": 10, "nov": 11, "dec": 12}
DATE_RX = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]*\.?\s+(\d{1,2}),\s+(\d{4})", re.I)
EFF_RX = re.compile(r"\beffective\b|\btakes? effect\b|\bgo(?:es)? into effect\b|\bbegin(?:s|ning)?\b|\bstarting\b", re.I)
STOP = set("the of and for to a an in on by with from at as or its is be are this that under certain final rule "
           "notice proposed interim designation extension termination rescission withdrawal".split())


def _iso(m):
    k = m.group(1).lower()
    try:
        return date(int(m.group(3)), MON_ABBR["sep" if k.startswith("sep") else k[:3]], int(m.group(2))).isoformat()
    except Exception:
        return None


def eff_from_text(s):
    """First 'Month d, yyyy' date that comes within 80 characters after 'effective' / 'takes effect' in the text."""
    s = s or ""
    for m in EFF_RX.finditer(s):
        d = DATE_RX.search(s, m.end(), m.end() + 80)
        if d:
            return _iso(d)
    return None


def imm(text, title=""):
    if NOT_IMM_TITLE.search(title or ""):
        return False
    return bool(IMM.search(AGENCY_NAMES.sub(" ", text or "")))


def topics(i):
    s = AGENCY_NAMES.sub(" ", f'{i.get("title", "")} {i.get("summary", "")}')
    out = [k for k, rx in TOPICS.items() if rx.search(s)]
    if i.get("source") == "vb":
        out = ["visa_bulletin"] + [k for k in out if k != "visa_bulletin"]
    return out[:4]


# ---------------- fetching ----------------

def fr_docs(get, text, official, agencies=None, types=None, per_page=40, numbers=None):
    """Federal Register documents as our items, with the metadata needed for status and cancellations."""
    if numbers:
        url = f"https://www.federalregister.gov/api/v1/documents/{','.join(numbers)}.json?" + \
            urllib.parse.urlencode([("fields[]", f) for f in FR_FIELDS])
    else:
        q = [("per_page", str(per_page)), ("order", "newest")]
        q += [("conditions[agencies][]", a) for a in agencies or []]
        q += [("conditions[type][]", t) for t in types or []]
        q += [("fields[]", f) for f in FR_FIELDS]
        url = FR_API + "?" + urllib.parse.urlencode(q)
    data = json.loads(get(url))
    kinds = {"Rule": "fr_rule", "Proposed Rule": "fr_prorule", "Notice": "fr_notice", "Presidential Document": "fr_presdocu"}
    out = []
    for r in data.get("results", []):
        kind = kinds.get(r.get("type"))
        if not (kind and official(r.get("html_url")) and r.get("title")):
            continue
        slugs = {a.get("slug") for a in r.get("agencies") or []}
        ags = [code for slug, code in AGENCY.items() if slug in slugs]   # most specific first (dict order)
        out.append({"id": "fr:" + r["document_number"], "source": kind, "title": text(r["title"], 300),
                    "url": r["html_url"], "date": r["publication_date"], "summary": text(r.get("abstract")),
                    "agency": ("wh" if kind == "fr_presdocu" else (ags[0] if ags else "")),
                    "fr": {"eff": r.get("effective_on"), "comments": r.get("comments_close_on"),
                           "signed": r.get("signing_date"), "dates": text(r.get("dates"), 600),
                           "rin": r.get("regulation_id_numbers") or [], "docket": r.get("docket_ids") or [],
                           "subtype": r.get("subtype") or ""}})
    return out


def fetch_fr_all(get, text, official):
    out = []
    jobs = [("core", dict(agencies=CORE, per_page=40)),
            ("wide", dict(agencies=WIDE, per_page=100)),
            ("president", dict(types=["PRESDOCU"], per_page=100))]
    for name, kw in jobs:
        try:
            docs = fr_docs(get, text, official, **kw)
        except Exception as ex:
            print(f"Federal Register ({name}) failed: {ex}", file=sys.stderr)
            continue
        if name != "core":
            docs = [d for d in docs if imm(d["title"] + " " + d["summary"], d["title"])]
        print(f"Federal Register ({name}): {len(docs)} items", file=sys.stderr)
        out += docs
    return out



def fetch_fr_pi(get, text, official):
    """Federal Register documents on public inspection (owner's ask 2027-01-02: take them early). Same agencies and
    immigration filter as the published ones. They carry the same id ("fr:" + document number), so once the document
    is formally published the Federal Register record replaces this one (no duplicate)."""
    out = []
    try:
        data = json.loads(get(FR_PI_API))
    except Exception as ex:
        print(f"Federal Register public inspection failed: {ex}", file=sys.stderr)
        return out
    kinds = {"Rule": "fr_rule", "Proposed Rule": "fr_prorule", "Notice": "fr_notice", "Presidential Document": "fr_presdocu"}
    core, wide = set(CORE), set(WIDE)
    for r in data.get("results", []):
        kind = kinds.get(r.get("type"))
        url = r.get("html_url") or ""
        if not (kind and r.get("title") and r.get("document_number") and official(url)):
            continue
        slugs = {a.get("slug") for a in r.get("agencies") or [] if isinstance(a, dict)}
        title = text(r["title"], 300)
        if kind == "fr_presdocu":
            ok = imm(title, title)
        elif slugs & core:
            ok = True
        elif slugs & wide:
            ok = imm(title, title)
        else:
            ok = False
        if not ok:
            continue
        ags = [code for slug, code in AGENCY.items() if slug in slugs]
        pub = r.get("publication_date") or ""
        out.append({"id": "fr:" + r["document_number"], "source": kind, "title": title, "url": url,
                    "date": pub, "summary": "", "pi": True,
                    "agency": ("wh" if kind == "fr_presdocu" else (ags[0] if ags else "")),
                    "fr": {"eff": None, "comments": None, "signed": None, "dates": "", "rin": [],
                           "docket": r.get("docket_numbers") or [], "subtype": ""}})
    print(f"Federal Register public inspection: {len(out)} items", file=sys.stderr)
    return out

def rss_items(get, url):
    root = ET.fromstring(get(url))
    for it in root.iter("item"):
        yield it


def fetch_wh(get, text, official):
    out = []
    try:
        for it in rss_items(get, WH_FEED):
            link = (it.findtext("link") or "").strip()
            title = text(it.findtext("title"), 300)
            desc = text(it.findtext("description"))
            try:
                d = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).date().isoformat()
            except Exception:
                continue
            if title and official(link) and imm(title + " " + desc, title):
                out.append({"id": link, "source": "wh", "agency": "wh", "title": title, "url": link, "date": d,
                            "summary": desc})
    except Exception as ex:
        print(f"White House feed failed: {ex}", file=sys.stderr)
    print(f"White House: {len(out)} items", file=sys.stderr)
    return out


def _vb_links(page, base):
    """(url, month, year) for each monthly bulletin link: State Department bulletin pages, or USCIS's monthly
    'When to File ... : <Month> <Year>' pages."""
    out = []
    for m in re.finditer(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.I | re.S):
        href, label = m.group(1), re.sub(r"<[^>]+>|\s+", " ", m.group(2)).strip()
        u = re.search(r"visa-bulletin-for-(" + MONTHS + r")-(\d{4})\.html", href, re.I)
        t = re.search(r"(?:visa bulletin for|when to file[^:]*:)\s*(" + MONTHS + r")\s+(\d{4})", label, re.I)
        g = u or t
        if g:
            out.append((urllib.parse.urljoin(base, href), g.group(1).lower(), int(g.group(2)), bool(u)))
    return out


def fetch_vb(get, official, today):
    """Current and coming month's Visa Bulletin, one item each."""
    links = []
    for url in (VB_PAGE, VB_USCIS):
        try:
            links = _vb_links(get(url, accept="text/html,application/xhtml+xml").decode("utf-8", "replace"), url)
        except Exception as ex:
            print(f"Visa Bulletin page failed: {url}: {ex}", file=sys.stderr)
            continue
        if links:
            break
    by_month = {}
    for url, mon, yr, state_page in links:
        if not official(url):
            continue
        start = date(yr, MONTHS.split("|").index(mon) + 1, 1).isoformat()
        if start not in by_month or (state_page and not by_month[start][1]):   # prefer the State Department's own page
            by_month[start] = (url, state_page, mon, yr)
    out = [{"id": "vb:" + start, "source": "vb", "agency": "state", "title": f"Visa Bulletin for {mon.capitalize()} {yr}",
            "url": url, "date": today, "summary": "", "start": start}
           for start, (url, _, mon, yr) in sorted(by_month.items(), reverse=True)[:2]]
    print(f"Visa Bulletin: {len(out)} items {[i['url'] for i in out]}", file=sys.stderr)
    return out


def old_congress(link, today=None):
    """True for a GovInfo bill or law from an earlier Congress (GovInfo feeds also list old documents it adds
    to its archive, e.g. 1995 bills). Keeps the current and the previous Congress."""
    m = re.search(r"(?:BILLS|PLAW)-(\d+)", link or "")
    if not m:
        return False
    y = (today or datetime.now(timezone.utc).date()).year
    return int(m.group(1)) < (y - 1789) // 2  # current Congress is (y-1789)//2+1


def fetch_congress(get, text, official):
    out = []
    for kind, url in GOVINFO.items():
        n = 0
        try:
            for it in rss_items(get, url):
                link = (it.findtext("link") or "").strip().replace("http://", "https://", 1)
                title = text(it.findtext("title"), 300)
                desc = text(it.findtext("description"))
                try:
                    d = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).date().isoformat()
                except Exception:
                    continue
                if title and official(link) and not old_congress(link) and CONGRESS_IMM.search(title + " " + desc) and not RESOLUTION.search(title):
                    out.append({"id": link, "source": kind, "agency": "congress", "title": title, "url": link,
                                "date": d, "summary": desc if desc != title else ""})
                    n += 1
        except Exception as ex:
            print(f"GovInfo {kind} feed failed: {ex}", file=sys.stderr)
        print(f"Congress ({kind}): {n} items", file=sys.stderr)
    return out


def backfill_fr(items, get, text, official):
    """Federal Register items saved before this metadata existed: fetch it once, 20 at a time."""
    need = [i["id"][3:] for i in items if i["id"].startswith("fr:") and "fr" not in i]
    got = {}
    for k in range(0, len(need), 20):
        try:
            for d in fr_docs(get, text, official, numbers=need[k:k + 20]):
                got[d["id"]] = d
        except Exception as ex:
            print(f"Federal Register backfill failed: {ex}", file=sys.stderr)
            break
    for i in items:
        if i["id"] in got:
            i["fr"] = got[i["id"]]["fr"]
            i["agency"] = got[i["id"]]["agency"]
    if need:
        print(f"Federal Register backfill: {len(got)} of {len(need)}", file=sys.stderr)


# ---------------- status, topics, cancellations ----------------

def _words(t):
    return {w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in STOP and len(w) > 2}


def own_status(i, today):
    src, fr = i["source"], i.get("fr") or {}
    if src.startswith("fr_"):     # Federal Register: only the document's own dates (its abstract may name older dates)
        eff = fr.get("eff") or eff_from_text(fr.get("dates"))
    elif src == "vb":
        eff = i.get("start")
    else:
        eff = eff_from_text(i.get("summary"))
    if src == "fr_prorule" or src == "bill" or src == "bill_enr":
        st = "proposed"
    elif src == "fr_notice" and PROPOSED_NOTICE.search(i["title"]):
        st = "proposed"
    elif src == "uscis" and re.search(r"\bpropos", i["title"], re.I):
        st = "proposed"
    elif src in ("fr_rule", "fr_notice", "fr_presdocu", "wh", "plaw", "vb"):
        st = "adopted"
    else:  # USCIS press items: a status only when the text names a start date
        st = "adopted" if eff else "info"
    if st == "adopted" and eff and eff <= today:
        st = "in_effect"
    i["status"] = st
    i["eff"] = eff if st != "proposed" else None
    i["comments"] = fr.get("comments") if st == "proposed" and fr.get("comments") else None
    i["signed"] = fr.get("signed") if src == "fr_presdocu" else None
    i["court"] = bool(COURT.search(i["title"] + " " + (i.get("summary") or "")))


def cancellations(items):
    """Mark earlier Federal Register items that a later one withdrew, ended, delayed or (court) blocked."""
    fr = [i for i in items if i.get("fr")]
    for x in fr:
        t = x["title"]
        kind = ("blocked" if COURT.search(t) else "paused" if PAUSE.search(t) else "rescinded" if RESCIND.search(t) else None)
        if not kind:
            continue
        rins, dockets = set(x["fr"].get("rin") or []), set(x["fr"].get("docket") or [])
        for y in fr:
            if y is x or y["date"] > x["date"] or (y["date"] == x["date"] and y["id"] >= x["id"]):
                continue
            if y.get("later"):
                continue
            yr, yd = set(y["fr"].get("rin") or []), set(y["fr"].get("docket") or [])
            same_rin = rins & yr
            wx, wy = _words(t), _words(y["title"])
            same_docket = dockets & yd and wx and wy and len(wx & wy) / len(wx | wy) >= 0.3
            if same_rin or same_docket:
                y["later"] = {"kind": kind, "id": x["id"], "url": x["url"], "title": x["title"], "date": x["date"]}


def apply_marks(items):
    """Hand-made marks: news/status_marks.json = {"<item id>": {"kind": "rescinded|paused|blocked",
    "url": "<official .gov link>", "title": "...", "date": "YYYY-MM-DD"}}."""
    if not os.path.exists(MARKS):
        return
    marks = json.load(open(MARKS, encoding="utf-8"))
    for i in items:
        m = marks.get(i["id"])
        if m and m.get("kind") in ("rescinded", "paused", "blocked") and str(m.get("url", "")).startswith("https://"):
            i["later"] = {k: m.get(k) for k in ("kind", "url", "title", "date")}


def relevant(i):
    """Items from sources that publish much else must still pass today's filters (filters get stricter over time)."""
    if i["source"] in ("bill", "bill_enr", "plaw"):
        return bool(CONGRESS_IMM.search(i["title"] + " " + (i.get("summary") or ""))) and not RESOLUTION.search(i["title"])
    if i.get("agency") in ("dhs", "cbp", "state", "wh") or i["source"] in ("wh", "fr_presdocu"):
        return i["source"] == "vb" or imm(i["title"] + " " + (i.get("summary") or ""), i["title"])
    return True


# GovInfo feed descriptions are sometimes just its file-list boilerplate ("Content Files PDF XML TEXT Metadata ..."): not a summary.
GOVINFO_BOILER = re.compile(r"^\s*Content Files\b|Metadata download|Descriptive Metadata", re.I)


def enrich(items, today):
    items[:] = [i for i in items if relevant(i)]
    for i in items:
        if i.get("summary") and GOVINFO_BOILER.search(i["summary"]):
            i["summary"] = ""
        # Federal Register: not formally published yet (public inspection, or an issue dated later than today)
        i["pending"] = bool(i["source"].startswith("fr_") and i.get("date", "") > today)
        i.pop("later", None)
        own_status(i, today)
        i["topics"] = topics(i)
    cancellations(items)
    apply_marks(items)
    for i in items:
        if i.get("later"):
            i["status"] = i["later"]["kind"]
