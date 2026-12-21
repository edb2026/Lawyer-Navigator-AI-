"""Importers for New York (open data) and Florida (Bar records request).

Fixtures are FICTIONAL people in the exact column layout of the real sources.
Real records are never committed to this repository.
"""
import os

os.environ["LN_DISABLE_LLM"] = "1"

from app.core import matching, reports, scoring, triage  # noqa: E402
from app.data.repository import Repository  # noqa: E402
from app.sources import fl_bar, ny_open_data  # noqa: E402

NY_ROWS = [  # same field names as https://data.ny.gov/resource/eqw2-r5nb.json
    {"registration_number": "9000001", "first_name": "ALINA", "middle_name": "R.", "last_name": "TESTOVA",
     "company_name": "TESTOVA INJURY LAW PLLC", "street_1": "26 COURT ST STE 100", "city": "BROOKLYN",
     "state": "NY", "zip": "11242", "country": "UNITED STATES OF AMERICA", "county": "Kings",
     "phone_number": "(555) 010-1001", "year_admitted": "2011", "judicial_department_of_admission": "2",
     "law_school": "Brooklyn Law School", "status": "Currently registered", "next_registration": "Apr 2028"},
    {"registration_number": "9000002", "first_name": "BORIS", "last_name": "EXAMPLOV",
     "street_1": "450 SAMPLE AVE APT 15J", "city": "BROOKLYN", "state": "NY", "zip": "11249",
     "county": "Kings", "phone_number": "(000) 000-0000", "year_admitted": "1990",
     "judicial_department_of_admission": "1", "law_school": "NEW YORK UNIVERSITY",
     "status": "Suspended, currently registered", "next_registration": "Sep 2027"},
    {"registration_number": "9000003", "first_name": "CARLA", "last_name": "MUESTRA", "suffix": "JR.",
     "company_name": "MUESTRA LAW", "street_1": "1 MAIN ST", "city": "NEWARK", "state": "NJ", "zip": "07102",
     "year_admitted": "2005", "judicial_department_of_admission": "1", "status": "Delinquent"},
    {"registration_number": "9000004", "first_name": "DAN", "last_name": "GONE", "year_admitted": "1950",
     "judicial_department_of_admission": "3", "status": "Deceased"},
    {"registration_number": "9000005", "first_name": "EVA", "last_name": "PRIVATA", "city": "ALBANY",
     "state": "NY", "county": "Albany", "year_admitted": "1999", "judicial_department_of_admission": "3",
     "status": "Incapacitated"},
]


def ny_records():
    recs, stats = ny_open_data.convert(NY_ROWS, retrieved_at="2026-12-20")
    return recs, stats


def test_ny_status_mapping_and_skips():
    recs, stats = ny_records()
    assert stats == {"read": 5, "imported": 4, "skipped_deceased": 1,
                     "by_status": {"active": 1, "suspended": 1, "registration_overdue": 1, "inactive": 1}}
    by = {r["bar_number"]: r for r in recs}
    assert by["9000005"]["license_status"] == "inactive"          # health reason not exposed


def test_ny_privacy_and_cleanup():
    by = {r["bar_number"]: r for r in ny_records()[0]}
    assert by["9000001"]["address"].startswith("26 Court St")      # office with firm name -> shown
    assert by["9000002"]["address"] is None                         # no firm, apartment -> hidden
    assert by["9000002"]["phone"] is None                           # placeholder phone dropped
    assert by["9000003"]["last_name"] == "Muestra Jr."
    assert by["9000003"]["office_outside_state"] is True             # licensed in NY, office in NJ
    assert by["9000001"]["sources"][0]["official"] is True
    assert by["9000001"]["discipline_checked_source_id"] is None    # registration != discipline check


def test_ny_records_load_and_search():
    repo = Repository(ny_records()[0])
    a = repo.get("ny-9000001")
    assert a.official_lookup_url and a.extra["registration_status_raw"] == "Currently registered"
    # No practice areas in official NY data -> a practice-area search finds nobody (honest empty result)
    assert matching.search(repo.all(), matching.SearchParams(state="NY", specialization="car-accident")) == []
    res = matching.search(repo.all(), matching.SearchParams(state="NY", city="Brooklyn"))
    ids = [m.attorney.id for m in res]
    assert ids[0] == "ny-9000001" and "ny-9000002" not in ids       # suspended hidden by default
    overdue = next(m for m in res if m.attorney.id == "ny-9000003")
    assert any("overdue" in f for f in overdue.flags)
    rep = reports.build_report(a)
    assert any("Discipline record checked" in s.text for s in rep.sections["Information Gaps"])


def test_triage_understands_new_york_and_florida():
    for text, state, city in [("I was in a car accident in Brooklyn", "NY", "Brooklyn"),
                              ("divorce lawyer in Miami please", "FL", "Miami"),
                              ("Я попал в аварию в Нью-Йорке", "NY", "New York")]:
        s = triage.TriageSession(id="x")
        triage.process(s, text)
        assert (s.state, s.city) == (state, city), text
    assert triage.county_for("NY", "Brooklyn") == "Kings"


def _fl_file(tmp_path):
    import openpyxl
    wb = openpyxl.Workbook(); ws = wb.active
    ws.append(["Bar Number", "Name", "Firm", "Address", "City", "State", "Zip", "Phone", "Fax", "Email",
               "County Code", "Circuit Code"])
    ws.append([9100001, "SAMPLE, MARIA ELENA", "SAMPLE & PARTNERS P.A.", "100 BISCAYNE BLVD STE 5", "MIAMI", "FL",
               "33132-1234", "(555) 010-2001", None, "maria@example.org", "23", "11"])
    ws.append([9100002, "JOHN Q DEMO", None, "77 OCEAN DR APT 9", "TAMPA", "FL", "33602", None, None, None, "29", "13"])
    ws.append([9100001, "SAMPLE, MARIA ELENA", "dup", "", "MIAMI", "FL", "33132", "", "", "", "", ""])
    ws.append([None, None, None, None, None, None, None, None, None, None, None, None])
    p = tmp_path / "fl.xlsx"; wb.save(p)
    return str(p)


def test_florida_excel_import(tmp_path):
    recs, stats = fl_bar.convert(fl_bar.read_rows(_fl_file(tmp_path)), received="2027-01-15")
    assert stats == {"read": 3, "imported": 2, "skipped": 0, "duplicates": 1}
    by = {r["bar_number"]: r for r in recs}
    m = by["9100001"]
    assert (m["first_name"], m["last_name"], m["firm"]) == ("Maria", "Sample", "Sample & Partners P.A.")
    assert m["license_status"] == "active" and m["zip_code"] == "33132"
    assert m["email"] is None                                      # not republished
    assert m["official_lookup_url"].endswith("?num=9100001")
    assert by["9100002"]["address"] is None                        # no firm -> street hidden
    repo = Repository(recs)
    res = matching.search(repo.all(), matching.SearchParams(state="FL", city="Miami"))
    assert res[0].attorney.id == "fl-9100001"
