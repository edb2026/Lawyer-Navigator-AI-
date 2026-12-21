# Data sources: what we may use, and how

Every connector in `backend/app/sources/connectors.py` is **off** until its access basis is confirmed.
Legal review is required before turning any of them on.

| Source | Type | Access basis | What we may store | Status in MVP |
|---|---|---|---|---|
| **NY — NYS Attorney Registrations** (data.ny.gov/d/eqw2-r5nb) | Official open data (NYS Unified Court System) | Published for public use on the NY open data portal; refreshed quarterly; NY's open data terms do not prohibit commercial use | Registration no., name, firm, office address, county, phone, year admitted, law school, registration status. **No** practice areas, languages or discipline details | **Importer ready:** `app/sources/ny_open_data.py` (436k records, Dec 2026) |
| **FL — The Florida Bar membership data** | Official, by public records request | Florida Bar must produce member data on request; fee and conditions to confirm (see `docs/requests/florida_bar_request.md`) | Bar no., name, firm, address, phone, county/circuit code. Emails are **not** kept | **Importer ready:** `app/sources/fl_bar.py`; request to be sent |
| WSBA Legal Directory | Official | Public lookup. Bulk or automated access only by agreement with WSBA (data licence or public records request). Do not scrape. | License status, admission date, bar number, practice areas, languages, public discipline | Connector stub; demo data |
| WSBA discipline notices | Official | Same as above. WSBA notes its online discipline search does not cover everything (e.g. pre-1984 records). | Notices + decision links | Demo data |
| Washington courts (JIS / portals) | Official | Public indexes; bulk data via the AOC data dissemination process | Case caption, court, year, attorney role | Demo data |
| PACER | Official (federal) | Paid per page; CourtListener/RECAP as a free partial alternative | Docket metadata | Not built |
| Google Places API | Third party | API key + Google Maps Platform terms | **place_id only.** Rating/count/reviews fetched live, shown with attribution, never stored or merged into our own aggregate. API returns at most 5 reviews. | Live-lookup class, disabled |
| Yelp Fusion | Third party | API key + Yelp display/caching terms | business id | Not built |
| Avvo, Martindale-Hubbell, Lawyers.com | Third party | No public API — needs a commercial data agreement | Per agreement | Not built |
| Attorney / firm websites | Primary | Robots.txt + terms; prefer the attorney submitting data via a claim-your-profile flow | Bio, education, languages with source URL | Not built |

## Rules for every record
1. Each fact references a `source` row with `retrieved_at` and `last_verified_at`.
2. License status is refreshed at least weekly; profiles older than 14 days show as stale in the admin panel.
3. Discipline is stored as `confirmed_sanction`, `pending_proceeding` or `complaint`. Complaints are never shown as violations.
4. If a source cannot be reached, the status becomes `unverified`, never a guess.

## NY specifics
- Status values are mapped in `STATUS_MAP`: "Currently registered" → active; "Delinquent" → registration overdue (flagged);
  any "Suspended…" → suspended; "Disbarred"; "Resigned from bar - disciplinary reason"; "Incapacitated" is shown only as
  "inactive"; deceased attorneys are not imported.
- A suspension in this data does not say *why*. We show the status and link to the official NY Courts Attorney Search;
  discipline details come from the Appellate Division grievance committees / published decisions (not yet imported).
- Street addresses are shown only when listed together with a firm name (many solo registrations are home addresses).
- Official per-person lookup: https://iapps.courts.state.ny.us/attorneyservices/search

## FL specifics
- Ask for "members in good standing" → status shown as active with the date the file was received.
- Per-person official profile (shows practice areas, languages, discipline): https://www.floridabar.org/directories/find-mbr/profile/?num=BAR_NUMBER

## Free legal help (legal aid) — demo/free.js
Verified 2026-12-20 against official or authoritative listings, recorded per entry (`src`):
- WA: Washington State Office of Civil Legal Aid "Find Legal Help" page and Washington Courts self-help page.
- NY: organizations' own websites (intake numbers), NYC Office of Civil Justice provider list (Oct 2024), LawHelpNY directory.
- FL: The Florida Bar Foundation legal aid programs list (statewide hotlines + programs). FFLA notes it does not rate programs.
Re-verify phone numbers at least quarterly. Entries without a phone link to an official directory instead.
