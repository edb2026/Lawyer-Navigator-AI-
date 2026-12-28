"""Build demo/biz-reg.js (Business Registration – All 50 States page) from tools/biz_links.json and tools/biz_reg_i18n.json.
Only official state and federal government links. Check them with .github/workflows/biz-links.yml."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKED = sys.argv[1] if len(sys.argv) > 1 else "2026-12-28"
LOCAL_DBA = ["CA", "TX", "NY", "IL", "GA", "MA", "CT", "NV", "MI", "NJ"]   # sole proprietor DBA usually with county/city/town clerk
TAX_REPORT = ["TX", "AL", "AR", "DE", "SC"]                              # yearly report goes with a state franchise/privilege tax
STATE_LICENSE = {"WA": "https://dor.wa.gov/open-business/apply-business-license"}   # state business license after forming (shown as its own row)
NO_REPORT = ["OH"]                                                       # no yearly report for most for-profit businesses
data = json.load(open(os.path.join(ROOT, "tools", "biz_links.json"), encoding="utf-8"))
T = json.load(open(os.path.join(ROOT, "tools", "biz_reg_i18n.json"), encoding="utf-8"))
st = {}
for code, row in data["states"].items():
    agency, site, file, search, annual, dba = row[:6]
    ex = row[6] if len(row) > 6 else {}
    o = {"a": agency, "site": site, "file": file, "search": search, "annual": annual}
    for k in ("llc", "corp", "np", "name"):
        if ex.get(k): o[k] = ex[k]
    if dba: o["dba"] = dba
    if code in LOCAL_DBA: o["loc"] = 1
    if code in TAX_REPORT: o["tax"] = 1
    if code in NO_REPORT: o["noar"] = 1
    if code in STATE_LICENSE: o["lic"] = STATE_LICENSE[code]
    st[code] = o
x = data["extra"]
fed = {"ein": x["irs_ein"], "lic": x["sba_licenses"], "sba": x["sba_register"], "church": x["irs_churches"], "np": x["irs_charities"]}
out = ["/* Business Registration – All 50 States + DC. Built by tools/biz_reg_build.py from tools/biz_links.json. Official government links only. */",
       "window.BIZ_REG = " + json.dumps({"checked": CHECKED, "fed": fed, "states": st}, ensure_ascii=False, separators=(",", ":")) + ";",
       "window.BIZ_I18N = " + json.dumps(T, ensure_ascii=False, separators=(",", ":")) + ";",
       "if (window.I18N) for (const l in window.BIZ_I18N) if (window.I18N[l]) Object.assign(window.I18N[l], window.BIZ_I18N[l]);"]
open(os.path.join(ROOT, "demo", "biz-reg.js"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("states", len(st))
