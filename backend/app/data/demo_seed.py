"""Fictional demo attorneys for Washington State.

EVERY record here is invented: names, firms, bar numbers, phones, reviews and
discipline. They exist only to exercise the UI and the scoring logic, are flagged
is_demo=True, and point to example.org. Do not replace them with real people's
data by hand — real data must come through app/sources with provenance.
"""
from __future__ import annotations

TODAY = "2026-12-15"


def _src(aid: str, key: str, name: str, official: bool) -> dict:
    return {"id": f"{aid}-{key}", "name": f"{name} (DEMO)", "url": f"https://example.org/demo/{aid}/{key}",
            "retrieved_at": TODAY, "last_verified_at": TODAY, "official": official}


def _atty(aid, first, last, firm, city, county, zip_code, areas, langs, admitted, status="active",
          reviews=(), discipline=(), pubs=(), cases=(), education=(), phone=True, website=True,
          checked=True, sponsored=False):
    sources = [_src(aid, "bar", "WSBA Legal Directory", True)]
    if checked:
        sources.append(_src(aid, "disc", "WSBA Discipline Notices", True))
    rv = []
    for plat, avg, cnt, last_date, pos, neg in reviews:
        s = _src(aid, plat.lower(), plat, False)
        sources.append(s)
        rv.append({"platform": plat, "average": avg, "count": cnt, "latest_review_date": last_date,
                   "url": s["url"], "positive_themes": list(pos), "negative_themes": list(neg), "source_id": s["id"]})
    ds = [{**d, "source_id": f"{aid}-disc"} for d in discipline]
    pb = []
    for i, (title, kind, date) in enumerate(pubs):
        s = _src(aid, f"pub{i}", "Public web", False)
        sources.append(s)
        pb.append({"title": title, "kind": kind, "date": date, "url": s["url"], "source_id": s["id"]})
    cs = []
    for i, (cap, court, year, role) in enumerate(cases):
        s = _src(aid, f"case{i}", "Washington Courts case search", True)
        sources.append(s)
        cs.append({"caption": cap, "court": court, "year": year, "role": role, "url": s["url"], "source_id": s["id"]})
    return {
        "id": aid, "first_name": first, "last_name": last, "firm": firm,
        "address": f"100 Demo Ave, {city}, WA {zip_code}", "city": city, "county": county, "state": "WA",
        "zip_code": zip_code, "phone": "(555) 010-" + aid[-4:].rjust(4, "0") if phone else None,
        "email": None, "website": f"https://example.org/demo/{aid}" if website else None,
        "bar_number": "DEMO-" + aid[-5:], "admitted_on": admitted, "license_status": status,
        "license_source_id": f"{aid}-bar", "practice_areas": list(areas), "languages": ["English", *langs],
        "education": list(education), "bio": None, "photo_url": None,
        "discipline": ds, "discipline_checked_source_id": f"{aid}-disc" if checked else None,
        "reviews": rv, "publications": pb, "cases": cs, "sources": sources,
        "is_demo": True, "sponsored": sponsored,
    }


DEMO_ATTORNEYS = [
    _atty("demo-00001", "Maren", "Holloway", "Holloway Injury Law (Demo)", "Seattle", "King", "98101",
          ["car-accident", "personal-injury"], ["Spanish"], "2009-05-12",
          reviews=[("Google", 4.8, 142, "2026-11-30", ["responsive", "explains clearly"], ["slow to return calls at times"]),
                   ("Avvo", 4.9, 37, "2026-10-02", ["knowledgeable"], [])],
          pubs=[("Pedestrian safety panel", "talk", "2025-04-10"), ("WSBA Section member", "membership", None)],
          cases=[("Doe v. Example Transit", "King County Superior Court", 2024, "counsel for plaintiff")],
          education=["J.D., Demo School of Law"]),
    _atty("demo-00002", "Tomasz", "Wierzbicki", "Cascade Trial Group (Demo)", "Bellevue", "King", "98004",
          ["car-accident", "personal-injury", "civil-litigation"], ["Polish", "Russian"], "2016-11-01",
          reviews=[("Google", 4.6, 58, "2026-12-01", ["kept me informed"], ["high fees"])],
          education=["J.D., Demo University"]),
    _atty("demo-00003", "Priya", "Raman", None, "Tacoma", "Pierce", "98402",
          ["personal-injury", "medical-malpractice"], [], "2002-06-20",
          reviews=[("Google", 4.2, 9, "2026-08-14", ["thorough"], ["hard to reach"])],
          discipline=[{"kind": "confirmed_sanction", "date": "2019-03-08",
                       "summary": "Fictional example: failure to communicate with a client about case status.",
                       "sanction": "Reprimand"}],
          education=["J.D., Demo State University"]),
    _atty("demo-00004", "Luis", "Navarro-Pike", "Navarro Immigration (Demo)", "Seattle", "King", "98104",
          ["immigration"], ["Spanish", "Portuguese"], "2012-09-14",
          reviews=[("Google", 4.9, 211, "2026-12-10", ["compassionate", "fast"], []),
                   ("Yelp", 4.5, 40, "2026-09-03", ["organized"], ["long wait for appointments"])],
          pubs=[("Asylum process explainer interview", "interview", "2024-02-01")]),
    _atty("demo-00005", "Olena", "Kravets", "Kravets Law (Demo)", "Spokane", "Spokane", "99201",
          ["immigration", "family"], ["Ukrainian", "Russian"], "2018-04-30",
          reviews=[("Google", 5.0, 6, "2026-07-22", ["speaks my language"], [])]),
    _atty("demo-00006", "Gideon", "Marsh", "Marsh Defense (Demo)", "Seattle", "King", "98121",
          ["criminal-defense"], [], "1998-10-10",
          reviews=[("Avvo", 4.4, 25, "2026-06-30", ["aggressive in court"], ["expensive"])],
          cases=[("State v. Example", "King County Superior Court", 2025, "counsel for defendant"),
                 ("State v. Sample", "Seattle Municipal Court", 2023, "counsel for defendant")]),
    _atty("demo-00007", "Hannah", "Okafor", "Okafor Family Law (Demo)", "Everett", "Snohomish", "98201",
          ["family"], [], "2014-01-15",
          reviews=[("Google", 4.7, 64, "2026-11-11", ["calm", "practical"], [])],
          discipline=[{"kind": "complaint", "date": "2023-05-02",
                       "summary": "Fictional example: complaint filed, dismissed with no finding of misconduct.",
                       "sanction": None}]),
    _atty("demo-00008", "Dmitri", "Sokolov", None, "Seattle", "King", "98109",
          ["car-accident", "personal-injury"], ["Russian"], "2011-02-02", status="suspended",
          discipline=[{"kind": "confirmed_sanction", "date": "2025-10-01",
                       "summary": "Fictional example: trust account violations.", "sanction": "Suspension, 18 months"}],
          reviews=[("Google", 3.1, 33, "2025-09-30", [], ["missed deadlines"])]),
    _atty("demo-00009", "Rebecca", "Lindqvist", "Sound Business Counsel (Demo)", "Seattle", "King", "98101",
          ["business", "real-estate"], [], "2007-07-07", reviews=[], website=False,
          pubs=[("Small business lease checklist", "article", "2025-08-19")]),
    _atty("demo-00010", "Anh", "Tran", "Tran & Associates (Demo)", "Kent", "King", "98032",
          ["car-accident", "personal-injury", "employment"], ["Vietnamese"], "2020-08-01",
          reviews=[("Google", 4.9, 4, "2026-12-05", ["friendly"], [])], checked=False, sponsored=True),
    _atty("demo-00011", "Samuel", "Achterberg", "Achterberg Bankruptcy (Demo)", "Olympia", "Thurston", "98501",
          ["bankruptcy", "consumer-protection"], [], "2005-03-03", status="restricted",
          discipline=[{"kind": "pending_proceeding", "date": "2026-09-15",
                       "summary": "Fictional example: public hearing scheduled; no decision yet.", "sanction": None}],
          reviews=[("Google", 4.3, 19, "2026-10-10", ["affordable"], ["paperwork errors"])]),
    _atty("demo-00012", "Grace", "Whitfield", "Whitfield Estate Planning (Demo)", "Vancouver", "Clark", "98660",
          ["estate-planning"], ["Korean"], "2010-12-12",
          reviews=[("Google", 4.8, 51, "2026-11-01", ["patient"], [])]),
]
