"""Congressional Help Assistant data (demo/congress.js).

Sources, all official or built from official records:
- ZIP code (ZCTA) -> 119th Congress district: US Census Bureau relationship file
  tab20_cd11920_zcta520_natl.txt (rel2020/cd-sld).
- Current members of Congress, website, phone, office: the public-domain
  congress-legislators dataset (built from House Clerk, Senate and Bioguide records).
- Senators' official contact forms: senate.gov senators_cfm.xml.
"""
import csv, io, json, re, sys, urllib.request, datetime, xml.etree.ElementTree as ET

UA = {"User-Agent": "smartlawyernavigator.com data refresh (GitHub Actions)"}
REL = "https://www2.census.gov/geo/docs/maps-data/data/rel2020/cd-sld/tab20_cd11920_zcta520_natl.txt"
LEG = "https://unitedstates.github.io/congress-legislators/legislators-current.json"
SEN_XML = "https://www.senate.gov/general/contact_information/senators_cfm.xml"

FIPS = {"01":"AL","02":"AK","04":"AZ","05":"AR","06":"CA","08":"CO","09":"CT","10":"DE","11":"DC","12":"FL","13":"GA","15":"HI","16":"ID","17":"IL","18":"IN","19":"IA","20":"KS","21":"KY","22":"LA","23":"ME","24":"MD","25":"MA","26":"MI","27":"MN","28":"MS","29":"MO","30":"MT","31":"NE","32":"NV","33":"NH","34":"NJ","35":"NM","36":"NY","37":"NC","38":"ND","39":"OH","40":"OK","41":"OR","42":"PA","44":"RI","45":"SC","46":"SD","47":"TN","48":"TX","49":"UT","50":"VT","51":"VA","53":"WA","54":"WV","55":"WI","56":"WY","60":"AS","66":"GU","69":"MP","72":"PR","78":"VI"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

def https(u):
    u = (u or "").strip()
    if not u: return ""
    if u.startswith("http://"): u = "https://" + u[7:]
    return u if re.match(r"^https://[a-z0-9.-]+\.(gov|mil)(/|$)", u, re.I) else ""

# 1) ZIP -> districts
raw = get(REL).decode("utf-8-sig")
rows = csv.reader(io.StringIO(raw), delimiter="|")
head = next(rows)
ix = {h: i for i, h in enumerate(head)}
cd = next(h for h in head if h.startswith("GEOID_CD"))
zc = next(h for h in head if h.startswith("GEOID_ZCTA5"))
land = "AREALAND_PART" if "AREALAND_PART" in ix else None
zips = {}
for r in rows:
    if len(r) < len(head): continue
    g, z = r[ix[cd]].strip(), r[ix[zc]].strip()
    if not g or not z or len(g) != 4 or not g[2:].isdigit(): continue
    if land and r[ix[land]].strip() in ("", "0"): continue
    st = FIPS.get(g[:2])
    if not st: continue
    d = int(g[2:])
    if d in (98, 99): d = 0          # delegates and at-large
    zips.setdefault(z, set()).add(f"{st}-{d}")
print("ZCTAs:", len(zips), file=sys.stderr)
if len(zips) < 30000: sys.exit("too few ZIP codes, refusing to write")

# 2) members
leg = json.loads(get(LEG))
reps, sens = {}, {}
for p in leg:
    t = p["terms"][-1]
    name = p["name"].get("official_full") or (p["name"]["first"] + " " + p["name"]["last"])
    party = (t.get("party") or "")[:1]
    rec = [name, party, https(t.get("url")), t.get("phone", ""), t.get("address", ""), https(t.get("contact_form")), p["id"].get("bioguide", "")]
    if t["type"] == "rep":
        reps[f'{t["state"]}-{int(t.get("district") or 0)}'] = rec
    elif t["type"] == "sen":
        sens.setdefault(t["state"], []).append(rec)
print("reps", len(reps), "senators", sum(len(v) for v in sens.values()), file=sys.stderr)
if len(reps) < 400 or sum(len(v) for v in sens.values()) < 95: sys.exit("too few members, refusing to write")

# 3) senators' official contact forms (senate.gov)
try:
    root = ET.fromstring(get(SEN_XML))
    for m in root.iter("member"):
        st = (m.findtext("state") or "").strip()
        last = (m.findtext("last_name") or "").strip().lower()
        form = https(m.findtext("email"))   # senate.gov lists the web contact form here
        site = https(m.findtext("website"))
        for rec in sens.get(st, []):
            if last and last in rec[0].lower():
                if form: rec[5] = form
                if site and not rec[2]: rec[2] = site
except Exception as e:
    print("senate xml skipped:", e, file=sys.stderr)

# compact ZIP table: district -> space separated ZIPs; a ZIP in several districts appears under each
by = {}
for z, ds in zips.items():
    for d in ds: by.setdefault(d, []).append(z)
out = {
    "checked": datetime.date.today().isoformat(),
    "reps": reps, "sens": sens,
    "zips": {d: " ".join(sorted(v)) for d, v in sorted(by.items())},
}
with open("demo/congress.js", "w", encoding="utf-8") as f:
    f.write("/* Congressional Help Assistant data. Built by tools/congress_data.py from the US Census Bureau 119th Congress ZIP relationship file, the congress-legislators dataset and senate.gov. */\n")
    f.write("window.CONGRESS = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
print("wrote demo/congress.js", file=sys.stderr)
