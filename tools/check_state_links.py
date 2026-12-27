"""Check the official links in tools/state_links.json (and the 16 states' lookups in demo/states.js).

For every link: HTTP status, final address, page title. For every phone: is the same number printed on that page?
Writes tools/state_links_report.json. Run by .github/workflows/state-links.yml (most of these hosts are not
reachable from the build sandbox)."""
import json, os, re, sys, datetime
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (compatible; SmartLawyerNavigator-linkcheck/1.0; +https://smartlawyernavigator.com/)",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.8"}


def phone_re(p):
    d = re.sub(r"\D", "", p)[-10:]
    return re.compile(r"\D{0,3}".join(d[:3]) + r"\D{0,3}" + r"\D{0,3}".join(d[3:6]) + r"\D{0,3}" + r"\D{0,3}".join(d[6:]))


def check(url, phone):
    out = {"url": url}
    try:
        r = requests.get(url, headers=UA, timeout=30, allow_redirects=True)
        out["status"] = r.status_code
        out["final"] = r.url
        txt = r.text or ""
        m = re.search(r"<title[^>]*>(.*?)</title>", txt, re.S | re.I)
        out["title"] = re.sub(r"\s+", " ", m.group(1)).strip()[:120] if m else ""
        if phone:
            d = re.sub(r"\D", "", phone)[-10:]
            flat = re.sub(r"\D", "", txt)
            out["phone_found"] = bool(phone_re(phone).search(txt)) or d in flat
    except Exception as e:
        out["status"] = 0
        out["error"] = str(e)[:200]
    return out


def main():
    data = json.load(open(os.path.join(ROOT, "tools", "state_links.json"), encoding="utf-8"))
    rep = {"built": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "lic": {}, "lrs": {}, "old": {}}
    for st, (name, url, phone) in sorted(data["lic"].items()):
        rep["lic"][st] = check(url, phone)
        print("lic", st, rep["lic"][st].get("status"), rep["lic"][st].get("phone_found", ""), flush=True)
    for st, lst in sorted(data["lrs"].items()):
        rep["lrs"][st] = [check(u, p) for (n, u, p) in lst]
        print("lrs", st, [(x.get("status"), x.get("phone_found", "")) for x in rep["lrs"][st]], flush=True)
    s = open(os.path.join(ROOT, "demo", "states.js"), encoding="utf-8").read()
    for code, url in re.findall(r'code: "([A-Z]{2})".*?lookup: "([^"]+)"', s, re.S):
        rep["old"][code] = check(url, None)
        print("old", code, rep["old"][code].get("status"), flush=True)
    json.dump(rep, open(os.path.join(ROOT, "tools", "state_links_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
