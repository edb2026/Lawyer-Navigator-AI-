# Expansion: populous states, big cities, and how to get attorney data

Researched 2026-12-20. "Data access" is what the official licensing body itself offers.
Not legal advice — confirm terms with each body (and a lawyer) before importing anything.

**Tiers**
- **A — open data:** bulk download allowed now.
- **B — public records:** the body must release member data on request (records law). Ask for format, fee and reuse terms.
- **C — restricted lists:** lists sold for mailings / one-time use / approval required. Use per-lawyer lookup + attorney self-registration, and ask for permission.
- **? — unclear:** official lookup exists; no documented bulk route found. Ask.

| # | State | Big cities | Official lookup (per lawyer) | Bulk data route | Tier |
|---|---|---|---|---|---|
| 1 | California | Los Angeles, San Diego, San Jose, San Francisco, Sacramento, Fresno, Oakland, Long Beach | apps.calbar.ca.gov/attorney/LicenseeSearch/QuickSearch — profile shows status, address, languages, self-reported practice areas, license & discipline history | Licensee record is "presumptively public … may be subject to disclosure under the California Public Records Act" (State Bar Rule 2.2). No bulk export on the site. Request via PRA@calbar.ca.gov | B |
| 2 | Texas | Houston, San Antonio, Dallas, Austin, Fort Worth, El Paso, Arlington | texasbar.com Find a Lawyer (profiles required by Gov't Code §81.115) | Texas Public Information Act: the Bar must disclose member info on request; "may be obtained by commercial vendors". Plus a **daily Excel list of attorneys ineligible to practice** | B (+daily list) |
| 3 | Florida | Jacksonville, Miami, Tampa, Orlando, St. Petersburg, Fort Lauderdale | floridabar.org/directories/find-mbr/profile/?num=… (practice areas, languages, discipline) | Public records request → Excel (form ready: docs/requests/florida_bar_request.md) | B — **importer built** |
| 4 | New York | NYC (5 boroughs), Buffalo, Rochester, Yonkers, Syracuse, Albany | iapps.courts.state.ny.us/attorneyservices/search | **data.ny.gov open dataset, 436k records, quarterly** | **A — live in demo** |
| 5 | Pennsylvania | Philadelphia, Pittsburgh, Allentown, Erie, Reading | padisciplinaryboard.org/for-the-public/find-attorney (status, contact, public discipline, malpractice insurance) | "Requests for data for large groups of attorneys … reviewed on a case-by-case basis" (Public Data Request Form) | B/C |
| 6 | Illinois | Chicago, Aurora, Naperville, Joliet, Rockford, Springfield | iardc.org Lawyer Search (registration, public discipline, malpractice insurance) | No public API or documented bulk feed found — ask ARDC | ? |
| 7 | Ohio | Columbus, Cleveland, Cincinnati, Toledo, Akron, Dayton | supremecourt.ohio.gov/AttorneySearch (registration + discipline) | Registration records are public under Sup.R. 44–47 (Gov.Bar R. VI-16) → public records request to the Supreme Court | B |
| 8 | Georgia | Atlanta, Augusta, Columbus, Savannah, Macon | gabar.org Member Directory (contact, status, public discipline) | Mailing lists for a fee; purpose + sample mailing required; "one-time use only"; may need Executive Committee approval | C |
| 9 | North Carolina | Charlotte, Raleigh, Greensboro, Durham, Winston-Salem | portal.ncbar.gov/Verification/search.aspx (links to final discipline orders) | Subject to NC Public Records Law; **member list sold as Excel with names, addresses, emails, bar IDs, statuses** (confirm reuse terms) | B |
| 10 | Michigan | Detroit, Grand Rapids, Warren, Lansing, Ann Arbor | dir.michbar.org | Mailing list only under a signed agreement for approved purposes; mail samples pre-approved | C |
| 11 | New Jersey | Newark, Jersey City, Paterson, Elizabeth, Trenton | njcourts.gov Statewide Attorney Index | **Judiciary sells the CAMS attorney data report** ("Data Reports for Sale"; Court Rule 1:38, not OPRA) | B |
| 12 | Virginia | Virginia Beach, Chesapeake, Norfolk, Richmond, Arlington | vsb.org Virginia Lawyer Directory (+ disciplined attorneys search) | Membership list by statute (§54.1-3918) only for nonprofit legal orgs running CLE | C |
| 13 | Washington | Seattle, Spokane, Tacoma, Vancouver, Bellevue | WSBA Legal Directory | Lists one-time use, destroy after; commercial use needs approval | C |
| 14 | Arizona | Phoenix, Tucson, Mesa, Chandler, Scottsdale | azbar.org/search-for-a-legal-professional | Public records policy approved by AZ Supreme Court; request form asks about commercial purpose | B/C |
| 15 | Massachusetts | Boston, Worcester, Springfield, Cambridge, Lowell | Board of Bar Overseers attorney lookup | No bulk route found — ask BBO | ? |
| 16 | Tennessee | Nashville, Memphis, Knoxville, Chattanooga | tbpr.org/find-a-lawyer (public discipline only; browsable A–Z directory) | No bulk route documented — ask BPR | ? |

## In the demo now (2026-12-21)
All 16 states and their big cities are in the demo (`demo/states.js`; page `#states`, "16 states" in the menu).
- **New York:** official open data, live (unchanged). **Washington:** fictional demo records (unchanged).
- **Other 14 states:** the chat recognises the state and its big cities (English and Russian names) and, instead of a
  lawyer list, shows the state's **official attorney registry** link. The "Check a lawyer" box has a state picker;
  for California the name is passed into the State Bar's own search (`QuickSearch?FreeText=`).
- Nothing is copied from any bar directory. Bulk data still needs the routes in the table above.
- Location step (2026-12-21): the visitor picks any of the 50 states + DC (search box + full alphabetical list), then types a city or ZIP (popular cities are only hints). States outside the 16 get an honest "no data yet" note and free legal aid links (LSC, LawHelp.org).

### Texas daily ineligible list
Linked, not imported. The list (PDF by county/name, Excel by name) is updated daily for judges' docket review.
texasbar.com Terms of Use: "Except for a single copy made for personal use only, you may not copy, reproduce,
modify, republish … without prior written permission" and no "commercial purposes". So importing it into our
database needs the State Bar of Texas's written permission (or the data via a Public Information Act request).

## Recommended order
1. **Now:** New York (done), Florida (send request).
2. **Next requests (B tier, biggest markets):** Texas, California, North Carolina, New Jersey, Ohio. Same letter template as Florida: ask for fields, format, fee, **reuse terms for a public verification directory**, and update frequency.
3. **C / ? tier:** launch with per-lawyer link-out to the official lookup + attorney self-registration; ask for permission in parallel.

## What not to do
Third-party scrapers of bar directories exist (e.g. on Apify). Copying a bar's directory against its terms
is the opposite of our trust promise — use official routes only.

## Sources
- California State Bar Rules, Title 2, Rule 2.2; revow.org register review (no bulk export)
- State Bar of Texas privacy statement and Public Information page; Ineligible Attorney List page
- Disciplinary Board of the Supreme Court of PA — Look Up an Attorney; Public Data Request Form
- Supreme Court of Ohio — attorney registration FAQs; Gov.Bar R. VI-16
- State Bar of Georgia — Mailing Lists page
- North Carolina State Bar — Public Records Request page; Member Mailing List Request Form
- State Bar of Michigan — Mailing list agreement
- New Jersey Courts — Data Reports for Sale (CAMS)
- Code of Virginia §54.1-3918; VA FOIA Council opinion AO-07-03
- State Bar of Arizona — Public Records page and request form
- Tennessee Board of Professional Responsibility — Online Attorney Directory
- NY: data.ny.gov dataset eqw2-r5nb; FL: Florida Bar membership data request form; WA: WSBA member data policy
