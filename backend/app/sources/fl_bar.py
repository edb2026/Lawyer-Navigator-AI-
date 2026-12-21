"""Florida — membership data from The Florida Bar (public records request).

How the data is obtained:
    The Florida Bar must produce basic member data on a valid public records request
    (Florida Constitution Art. I §24). Request form:
    https://www-media.floridabar.org/uploads/2026/06/Request-for-Florida-Bar-Membership-Data.pdf
    Send to membershipdatarequest@floridabar.org. The file comes back as Excel with:
    bar number, name, address, firm, city, state, zip, phone, fax, email, county code, circuit code.
    A ready-to-send request is in docs/requests/florida_bar_request.md.

What the file gives us:     identity, contact, office location, and (if requested with the
                            "members in good standing" filter) good-standing status.
What it does NOT give us:   practice areas, languages, discipline. The public profile page
                            (official_lookup_url) shows those per lawyer.

Usage:
    python -m app.sources.fl_bar --file FloridaBar.xlsx --received 2027-01-15 --out data/fl.json
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from datetime import date
from typing import Iterable, Optional

PROFILE_URL = "https://www.floridabar.org/directories/find-mbr/profile/?num={num}"
REQUEST_FORM = "https://www-media.floridabar.org/uploads/2026/06/Request-for-Florida-Bar-Membership-Data.pdf"

# Header aliases (lower-case, punctuation stripped) -> canonical field
ALIASES = {
    "bar_number": ["bar number", "bar no", "barnumber", "bar", "member number", "attorney number", "number"],
    "name": ["name", "full name", "member name"],
    "first_name": ["first name", "first", "fname"],
    "middle_name": ["middle name", "middle"],
    "last_name": ["last name", "last", "lname"],
    "suffix": ["suffix"],
    "firm": ["firm", "firm name", "company"],
    "address": ["address", "address 1", "address1", "street", "mailing address"],
    "address2": ["address 2", "address2"],
    "city": ["city"],
    "state": ["state", "st"],
    "zip": ["zip", "zip code", "zipcode", "postal code"],
    "phone": ["phone", "business phone", "telephone", "office phone"],
    "fax": ["fax"],
    "email": ["email", "e-mail", "email address", "business email"],
    "county_code": ["county code", "county"],
    "circuit_code": ["circuit code", "circuit"],
    "status": ["status", "member status", "eligibility"],
}
_CANON = {re.sub(r"[^a-z0-9 ]", "", a): k for k, al in ALIASES.items() for a in al}


def _norm_header(h) -> Optional[str]:
    key = re.sub(r"[^a-z0-9 ]", "", str(h or "").strip().lower())
    key = re.sub(r"\s+", " ", key)
    return _CANON.get(key)


def _split_name(full: str) -> tuple[str, str]:
    full = re.sub(r"\s+", " ", full.strip())
    if "," in full:                       # "LAST, FIRST M"
        last, first = [x.strip() for x in full.split(",", 1)]
        return first.split(" ")[0], last
    parts = full.split(" ")
    return parts[0], parts[-1] if len(parts) > 1 else ""


def _title(s) -> Optional[str]:
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    return s.title() if s.isupper() else s


def read_rows(path: str) -> list[dict]:
    """Read .xlsx or .csv into dicts keyed by canonical field names."""
    if path.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl
        ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        it = ws.iter_rows(values_only=True)
        headers = [_norm_header(h) for h in next(it)]
        raw = [dict(zip(headers, row)) for row in it]
    else:
        with open(path, newline="", encoding="utf-8-sig") as f:
            r = csv.reader(f)
            headers = [_norm_header(h) for h in next(r)]
            raw = [dict(zip(headers, row)) for row in r]
    return [{k: v for k, v in row.items() if k} for row in raw if any(v not in (None, "") for v in row.values())]


def row_to_attorney(r: dict, received: str, good_standing_list: bool = True) -> Optional[dict]:
    num = str(r.get("bar_number") or "").strip().split(".")[0]
    if not num:
        return None
    if r.get("first_name") or r.get("last_name"):
        first, last = _title(r.get("first_name")) or "", _title(r.get("last_name")) or ""
    else:
        first, last = _split_name(str(r.get("name") or ""))
        first, last = _title(first) or "", _title(last) or ""
    if r.get("suffix"):
        last = f"{last} {str(r['suffix']).strip()}"
    aid = f"fl-{num}"
    src_id = f"{aid}-flbar"
    firm = _title(r.get("firm"))
    raw_status = str(r.get("status") or "").strip().lower()
    if raw_status:
        status = "active" if ("good standing" in raw_status or "eligible" in raw_status) and "not" not in raw_status \
            else "unverified"
    else:
        status = "active" if good_standing_list else "unverified"
    street = " ".join(str(x).strip() for x in [r.get("address"), r.get("address2")] if x)
    city = _title(r.get("city")) or ""
    zip5 = str(r.get("zip") or "").strip()[:5] or None
    return {
        "id": aid, "first_name": first, "last_name": last, "firm": firm,
        # Privacy default (same as NY): show street only when listed with a firm.
        "address": ", ".join(x for x in [_title(street), city, r.get("state"), zip5] if x) if (street and firm) else None,
        "city": city, "county": None, "state": "FL", "zip_code": zip5,
        "phone": (str(r.get("phone")).strip() or None) if r.get("phone") else None,
        "email": None,   # the Bar notes contact data is not consent to unsolicited communication
        "website": None, "bar_number": num, "admitted_on": None,
        "license_status": status, "license_source_id": src_id,
        "practice_areas": [], "languages": [], "education": [], "bio": None, "photo_url": None,
        "discipline": [], "discipline_checked_source_id": None,
        "reviews": [], "publications": [], "cases": [],
        "sources": [{
            "id": src_id,
            "name": "The Florida Bar — membership data (public records request)",
            "url": PROFILE_URL.format(num=num),
            "retrieved_at": received, "last_verified_at": received, "official": True,
        }],
        "official_lookup_url": PROFILE_URL.format(num=num),
        "is_demo": False, "sponsored": False,
        "fl_county_code": r.get("county_code"), "fl_circuit_code": r.get("circuit_code"),
    }


def convert(rows: Iterable[dict], received: str, good_standing_list: bool = True) -> tuple[list[dict], dict]:
    out, seen, stats = [], set(), {"read": 0, "imported": 0, "skipped": 0, "duplicates": 0}
    for r in rows:
        stats["read"] += 1
        a = row_to_attorney(r, received, good_standing_list)
        if a is None:
            stats["skipped"] += 1
        elif a["id"] in seen:
            stats["duplicates"] += 1
        else:
            seen.add(a["id"]); out.append(a); stats["imported"] += 1
    return out, stats


def main(argv=None):
    ap = argparse.ArgumentParser(description="Import a Florida Bar membership data file")
    ap.add_argument("--file", required=True, help=".xlsx or .csv received from The Florida Bar")
    ap.add_argument("--received", default=date.today().isoformat(), help="date the file was received (YYYY-MM-DD)")
    ap.add_argument("--not-good-standing-list", action="store_true",
                    help="file was NOT filtered to members in good standing (status becomes 'unverified')")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    records, stats = convert(read_rows(a.file), a.received, not a.not_good_standing_list)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    json.dump(records, open(a.out, "w"), ensure_ascii=False)
    print(json.dumps(stats, indent=2), file=sys.stderr)


if __name__ == "__main__":
    main()
