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
    if len(act) == 1:
        return act[0], "name"
    toks = set(firm["tokens"]) - {last}
    fits = [r for r in act if toks and all(t in imm_norm(r.get("company_name")) for t in toks)]
    if len(fits) == 1:
        return fits[0], "name+firm"
    same = [r for r in act if firm.get("county") and r.get("county") == firm["county"]]
    if len(same) == 1:
        return same[0], "name+county"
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
    rows = [r for r in rows if ok(r)]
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
