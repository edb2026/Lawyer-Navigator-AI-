"""Lawyers people actually find on Google, checked against the NYS attorney registry.

Input  seo/ny_google_firms.json: law offices from Google Maps-style local listings (name, rating, review count,
       address, phone, website, practice areas), with the attorney names found for each office.
Output demo/ny-google.js (window.NY_GOOGLE) and seo/ny_google_report.json.
An office is kept only when at least one attorney there has an active, for-hire NY registration:
  1) by the attorney's own name (one active registration that fits: unique name, same county or firm word), or
  2) by the firm's own name words in the registry's company name (same county), up to 4 attorneys.
Run by .github/workflows/google-verify.yml (data.ny.gov is not reachable from the build sandbox)."""
import json, os, re, sys, time, datetime
sys.path.insert(0, os.path.dirname(__file__))
from build import imm_query, imm_norm, imm_first, for_hire, ACTIVE

SEO = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SEO)
FIELDS = ["registration_number", "first_name", "middle_name", "last_name", "suffix", "company_name", "city", "county", "year_admitted", "status"]


def q(where):
    r = imm_query(where)
    time.sleep(0.25)
    return r


def esc(s):
    return s.replace("'", "''")


def ok(r):
    return r.get("status") in ACTIVE and for_hire(r.get("company_name")) and (r.get("state") in (None, "", "NY"))


GENERIC = set("""LAW LAWS LAWYER LAWYERS FIRM FIRMS OFFICE OFFICES THE OF AND PC P C PLLC LLP LLC ESQ ESQUIRE ATTORNEY ATTORNEYS AT GROUP ASSOCIATES ASSOCIATE PARTNERS INJURY PERSONAL ACCIDENT ACCIDENTS IMMIGRATION CRIMINAL DEFENSE DIVORCE FAMILY NEW YORK NYC BROOKLYN QUEENS BRONX MANHATTAN STATEN ISLAND LONG REAL ESTATE ELDER EMPLOYMENT DISABILITY SOCIAL SECURITY BANKRUPTCY TRAFFIC TICKET TICKETS DWI DUI WORKERS COMPENSATION LANDLORD TENANT BUSINESS LITIGATION TRIAL CENTER SERVICES LEGAL CAR TRUCK MEDICAL MALPRACTICE PLANNING WILLS TRUSTS PROBATE CONSUMER EMPLOYEE EMPLOYEES LABOR AND FOR IN NY CITY INC CORP CO ABOGADO ABOGADOS DE Y E A OFFICE FLUSHING JAMAICA WHITE PLAINS BUFFALO ROCHESTER ALBANY SYRACUSE GARDEN HEMPSTEAD MINEOLA COUNTY WESTCHESTER NASSAU SUFFOLK UPSTATE MIDTOWN DOWNTOWN LAWFIRM CLOSINGS CLOSING FORECLOSURE EVICTION EVICTIONS LEGALLY TEAM SOLUTIONS ADVOCATES COUNSEL COUNSELORS HELP MR MRS MS COUNSELOR COUNSELORS C O LTD THEE""".split())


def words(s):
    return {w for w in re.split(r"[^A-Z]+", imm_norm(s)) if len(w) >= 3}


def firm_words(firm):
    from urllib.parse import urlparse
    host = (urlparse(firm.get("web") or "").hostname or "").replace("www.", "")
    return words(firm["name"]) | words(host.split(".")[0] if host else "") | {w for n in firm.get("names", []) for w in words(n)}


def fits(company, firm, r=None):
    """Every distinctive word of the registry's company name appears in the office's Google name, web address or attorney
    names (the attorney's own names don't count against it; the registry cuts company names at 30 characters)."""
    own = words(" ".join((r or {}).get(k) or "" for k in ("first_name", "middle_name", "last_name")))
    cw = words(company) - GENERIC - own
    if not cw:
        return None   # company name says nothing either way
    fw = firm_words(firm) | own
    return all(w in fw or any(len(w) >= 4 and x.startswith(w) for x in fw) for w in cw)

CACHE = {}


def split(name):
    w = imm_norm(name).replace(".", " ").split()
    return [x for x in w if x not in ("JR", "SR", "II", "III", "ESQ")]


def prefetch(firms):
    """One registry request per 15 names instead of one per name."""
    pairs = sorted({(w[0], w[-1]) for f in firms for n in f.get("names", [])[:4] for w in [split(n)] if len(w) >= 2})
    for i in range(0, len(pairs), 15):
        part = pairs[i:i + 15]
        where = " OR ".join(f"(upper(last_name)='{esc(l)}' AND upper(first_name) like '{esc(fi)}%')" for fi, l in part)
        rows = q(where)
        if rows is None:
            continue
        for fi, l in part:
            CACHE[(fi, l)] = [r for r in rows if imm_norm(r.get("last_name")) == l and imm_norm(r.get("first_name")).startswith(fi)]


def by_name(name, firm):
    w = split(name)
    if len(w) < 2:
        return None, "short name"
    first, last = w[0], w[-1]
    named = CACHE.get((first, last))
    if named is None:
        named = q(f"upper(last_name)='{esc(last)}' AND upper(first_name) like '{esc(first)}%'")
    if named is None:
        return None, "registry did not answer"
    act = [r for r in named if ok(r)]
    if len(w) == 3 and len(act) > 1:   # middle initial
        act = [r for r in act if imm_norm(r.get("middle_name")).startswith(w[1][0])] or act
    if not act:
        return None, "no active registration"
    good = [r for r in act if fits(r.get("company_name"), firm, r)]
    if len(good) == 1:
        return good[0], "name+firm"
    same = [r for r in act if firm.get("county") and r.get("county") == firm["county"] and fits(r.get("company_name"), firm, r) is not False]
    if len(same) == 1:
        return same[0], "name+county"
    if len(act) == 1:   # the only active attorney in NY with this name: the registry's company is often out of date
        return act[0], "name" if fits(act[0].get("company_name"), firm, act[0]) is None else "unique name, other firm in registry"
    return None, f"{len(act)} active with this name"


def by_firm(firm):
    toks = firm["tokens"]
    if not toks or not firm.get("county"):
        return []
    if len(toks) == 1:
        where = f"upper(company_name) like '{esc(toks[0])}%'"
    else:
        where = " AND ".join(f"upper(company_name) like '%{esc(t)}%'" for t in toks)
    rows = q(where + f" AND county='{esc(firm['county'])}'") or []
    rows = [r for r in rows if ok(r) and fits(r.get("company_name"), firm, r) is not False]
    if len(rows) > 25:   # a word that many unrelated firms share: not good enough
        return []
    rows.sort(key=lambda r: (r.get("year_admitted") or "9999", r.get("last_name") or ""))
    return rows[:4]


def main():
    firms = json.load(open(os.path.join(SEO, "ny_google_firms.json"), encoding="utf-8"))
    out, report = [], {"checked": len(firms), "kept": 0, "dropped": [], "by_how": {}}
    prefetch(firms)
    for f in firms:
        att, seen, why = [], set(), []
        for n in f.get("names", [])[:4]:
            r, how = by_name(n, f)
            if r and r["registration_number"] not in seen:
                seen.add(r["registration_number"]); att.append({**{k: r.get(k) for k in FIELDS if r.get(k)}, "how": how})
            elif not r:
                why.append(f"{n}: {how}")
        if not att:
            for r in by_firm(f):
                if r["registration_number"] not in seen:
                    seen.add(r["registration_number"]); att.append({**{k: r.get(k) for k in FIELDS if r.get(k)}, "how": "firm"})
        if not att:
            report["dropped"].append({"id": f["id"], "name": f["name"], "why": why or ["no attorney found in the registry"]})
            continue
        for a in att:
            report["by_how"][a["how"]] = report["by_how"].get(a["how"], 0) + 1
        out.append({k: f.get(k) for k in ["id", "name", "cats", "rating", "reviews", "addr", "phone", "web", "pid", "county", "langs"] if f.get(k)} | {"atty": att})
    report["kept"] = len(out)
    report["built"] = datetime.date.today().isoformat()
    report["by_cat"] = {}
    for f in out:
        for c in f.get("cats", []):
            report["by_cat"][c] = report["by_cat"].get(c, 0) + 1
    json.dump(report, open(os.path.join(SEO, "ny_google_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    js = ("/* generated by seo/google_verify.py: law offices people find on Google (rating, reviews, address, phone, website),\n"
          " * kept only when an attorney there has an active NY registration (data.ny.gov, eqw2-r5nb). */\n"
          f"window.NY_GOOGLE_UPDATED = {json.dumps(report['built'])};\n"
          f"window.NY_GOOGLE = {json.dumps(out, ensure_ascii=False, separators=(',', ':'))};\n")
    open(os.path.join(ROOT, "demo", "ny-google.js"), "w", encoding="utf-8").write(js)
    print("kept", len(out), "of", len(firms), report["by_how"])


if __name__ == "__main__":
    main()
