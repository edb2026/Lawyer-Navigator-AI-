"""Check the official business-registration links in tools/biz_links.json (all 50 states + DC).

For every link: HTTP status, final address, page title. On each state's main business page it also lists
links whose text mentions search, filing, annual reports, names or forms, to help keep the list current.
Writes tools/biz_links_report.json. Run by .github/workflows/biz-links.yml (these hosts are not reachable
from the build sandbox)."""
import json, os, re, datetime
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.8"}
KW = re.compile(r"search|file|filing|online|annual|biennial|report|renew|llc|limited liability|corporation|nonprofit|non-profit|"
                r"fictitious|assumed|trade ?name|dba|doing business|register|registration|form|start|partnership|sole", re.I)


def check(url, links=False):
    out = {"url": url}
    try:
        r = requests.get(url, headers=UA, timeout=40, allow_redirects=True)
        out["status"] = r.status_code
        out["final"] = r.url
        txt = r.text or ""
        m = re.search(r"<title[^>]*>(.*?)</title>", txt, re.S | re.I)
        out["title"] = re.sub(r"\s+", " ", m.group(1)).strip()[:140] if m else ""
        out["len"] = len(txt)
        if links:
            seen, found = set(), []
            for href, inner in re.findall(r'<a\b[^>]*?href=["\']([^"\'#][^"\']*)["\'][^>]*>(.*?)</a>', txt, re.S | re.I):
                text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", inner)).strip()
                if not text or not KW.search(text + " " + href):
                    continue
                u = urljoin(r.url, href.strip())
                if u in seen or not u.startswith("http"):
                    continue
                seen.add(u)
                found.append([text[:90], u])
            out["links"] = found[:90]
    except Exception as e:
        out["status"] = 0
        out["error"] = str(e)[:200]
    return out


def main():
    data = json.load(open(os.path.join(ROOT, "tools", "biz_links.json"), encoding="utf-8"))
    jobs = []
    for st, row in sorted(data["states"].items()):
        for i, key in enumerate(["site", "file", "search", "annual", "dba"]):
            u = row[i + 1]
            if u:
                jobs.append((st, key, u, key in ("site", "file", "annual")))
        for key, u in (row[6] if len(row) > 6 else {}).items():
            jobs.append((st, key, u, False))
    for k, u in data.get("extra", {}).items():
        jobs.append(("extra", k, u, False))
    with ThreadPoolExecutor(12) as ex:
        res = list(ex.map(lambda j: check(j[2], j[3]), jobs))
    rep = {"built": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"), "states": {}}
    for (st, key, u, _), r in zip(jobs, res):
        rep["states"].setdefault(st, {})[key] = r
        print(st, key, r.get("status"), r.get("final", "")[:90], flush=True)
    json.dump(rep, open(os.path.join(ROOT, "tools", "biz_links_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
