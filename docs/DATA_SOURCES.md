# Data sources: what we may use, and how

Every connector in `backend/app/sources/connectors.py` is **off** until its access basis is confirmed.
Legal review is required before turning any of them on.

| Source | Type | Access basis | What we may store | Status in MVP |
|---|---|---|---|---|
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
