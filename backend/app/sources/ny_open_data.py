"""New York — NYS Attorney Registrations (official open data).

Source:  https://data.ny.gov/d/eqw2-r5nb  (NYS Unified Court System, Office of Court Administration)
Content: "the information in the NYS Attorney Registration Database that is deemed public
          information pursuant to 22 NYCRR 118". Posted quarterly. ~436k records (Dec 2026).
API:     Socrata SODA — https://data.ny.gov/resource/eqw2-r5nb.json  ($where, $limit, $offset)

What this data gives us:   registration number, name, firm, office address, county, phone,
                           year admitted, law school, registration status.
What it does NOT give us:  practice areas, languages, discipline details, email.
                           Status shows *that* someone is suspended/disbarred, not why.

Usage (on a machine with internet access):
    python -m app.sources.ny_open_data --county Kings --out data/ny_kings.json
    python -m app.sources.ny_open_data --in-state --max 200000 --out data/ny.json
    LN_DATA_FILE=data/ny.json uvicorn app.main:app

Optional: set NY_SOCRATA_APP_TOKEN for higher API rate limits (free, from data.ny.gov).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from typing import Iterable, Iterator, Optional

DATASET_URL = "https://data.ny.gov/resource/eqw2-r5nb.json"
DATASET_PAGE = "https://data.ny.gov/d/eqw2-r5nb"
NY_LOOKUP = "https://iapps.courts.state.ny.us/attorneyservices/search"  # official public lookup

# Registration status -> our LicenseStatus value. None = do not import.
STATUS_MAP: dict[str, Optional[str]] = {
    "Currently registered": "active",
    "Due to reregister within 30 days of birthday": "active",
    "Due to Register": "active",
    "Delinquent": "registration_overdue",
    "Suspended": "suspended",
    "Suspended, currently registered": "suspended",
    "Suspended, delinquent": "suspended",
    "Suspended, due to reregister": "suspended",
    "Disbarred": "disbarred",
    "Resigned from bar - disciplinary reason": "resigned_in_lieu_of_discipline",
    "Resigned": "inactive",
    # Shown publicly only as "inactive": the reason is a health matter and adds nothing for clients.
    "Incapacitated": "inactive",
    "Deceased": None,
}


def _title(s: Optional[str]) -> Optional[str]:
    if not s:
        return None
    s = s.strip()
    return s.title() if s.isupper() else s


def record_to_attorney(r: dict, retrieved_at: Optional[str] = None) -> Optional[dict]:
    """Map one NY open-data row to the app's attorney record (same shape as demo_seed)."""
    status = STATUS_MAP.get((r.get("status") or "").strip(), "unverified")
    if status is None:
        return None
    reg = str(r["registration_number"]).strip()
    aid = f"ny-{reg}"
    today = retrieved_at or date.today().isoformat()
    src_id = f"{aid}-nyoca"
    firm = _title(r.get("company_name"))
    # Privacy default: publish a street address only when it is listed with a firm/office name.
    # Many solo registrations use a home address (e.g. "APT 15J").
    street = r.get("street_1") if firm else None
    city = _title(r.get("city")) or ""
    zip5 = (r.get("zip") or "").strip() or None
    in_ny = (r.get("state") or "").upper() == "NY"
    phone = (r.get("phone_number") or "").strip()
    if not phone or phone.startswith("(000)") or phone == "-":
        phone = None
    name_first = _title(r.get("first_name")) or ""
    name_last = _title(r.get("last_name")) or ""
    if r.get("suffix"):
        name_last = f"{name_last} {r['suffix'].strip().rstrip(',').title()}"
    school = _title(r.get("law_school"))

    return {
        "id": aid,
        "first_name": name_first,
        "last_name": name_last,
        "firm": firm,
        "address": ", ".join(x for x in [_title(street), city, r.get("state"), zip5] if x) if street else None,
        "city": city,
        "county": r.get("county") if in_ny else None,
        "state": "NY",                      # licensing state (office may be elsewhere)
        "zip_code": zip5,
        "phone": phone,
        "email": None,
        "website": None,
        "bar_number": reg,
        "admitted_on": f"{r['year_admitted']}-01-01" if r.get("year_admitted") else None,
        "license_status": status,
        "license_source_id": src_id,
        "practice_areas": [],               # not in the official data — added by attorney claim
        "languages": [],
        "education": [f"Law school: {school}"] if school else [],
        "bio": None,
        "photo_url": None,
        "discipline": [],
        "discipline_checked_source_id": None,   # registration status is not a discipline check
        "reviews": [],
        "publications": [],
        "cases": [],
        "sources": [{
            "id": src_id,
            "name": "NYS Attorney Registrations (NYS Unified Court System, open data)",
            "url": DATASET_PAGE,
            "retrieved_at": today,
            "last_verified_at": today,
            "official": True,
        }],
        "is_demo": False,
        "sponsored": False,
        "office_outside_state": not in_ny,
        "registration_status_raw": r.get("status"),
        "next_registration": r.get("next_registration"),
        "official_lookup_url": NY_LOOKUP,
    }


def fetch(where: Optional[str] = None, page_size: int = 50_000, max_rows: int = 1_000_000,
          token: Optional[str] = None) -> Iterator[dict]:
    """Page through the SODA API. Stable order by registration_number."""
    offset = 0
    token = token or os.getenv("NY_SOCRATA_APP_TOKEN")
    while offset < max_rows:
        q = {"$limit": min(page_size, max_rows - offset), "$offset": offset, "$order": "registration_number"}
        if where:
            q["$where"] = where
        req = urllib.request.Request(DATASET_URL + "?" + urllib.parse.urlencode(q),
                                     headers={"X-App-Token": token} if token else {})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    rows = json.load(resp)
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        if not rows:
            return
        yield from rows
        offset += len(rows)
        if len(rows) < q["$limit"]:
            return


def convert(rows: Iterable[dict], retrieved_at: Optional[str] = None) -> tuple[list[dict], dict]:
    out, stats = [], {"read": 0, "imported": 0, "skipped_deceased": 0, "by_status": {}}
    for r in rows:
        stats["read"] += 1
        a = record_to_attorney(r, retrieved_at)
        if a is None:
            stats["skipped_deceased"] += 1
            continue
        out.append(a)
        stats["imported"] += 1
        stats["by_status"][a["license_status"]] = stats["by_status"].get(a["license_status"], 0) + 1
    return out, stats


def main(argv=None):
    ap = argparse.ArgumentParser(description="Import NYS Attorney Registrations open data")
    ap.add_argument("--county", help="NY county of office, e.g. Kings, 'New York', Queens")
    ap.add_argument("--in-state", action="store_true", help="only attorneys with an office in NY")
    ap.add_argument("--where", help="raw SoQL $where clause")
    ap.add_argument("--max", type=int, default=1_000_000)
    ap.add_argument("--from-file", help="convert a previously downloaded JSON array instead of fetching")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    if a.from_file:
        rows = json.load(open(a.from_file))
    else:
        clauses = ["status != 'Deceased'"]
        if a.county:
            clauses.append(f"county = '{a.county}'")
        if a.in_state:
            clauses.append("state = 'NY'")
        if a.where:
            clauses.append(f"({a.where})")
        rows = fetch(" AND ".join(clauses), max_rows=a.max)
    records, stats = convert(rows)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(records, open(a.out, "w"), ensure_ascii=False)
    print(json.dumps(stats, indent=2), file=sys.stderr)


if __name__ == "__main__":
    main()
