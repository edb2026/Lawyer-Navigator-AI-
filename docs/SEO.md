# SEO landing pages (static, on GitHub Pages)

Built by `seo/build.py` from `seo/facts.json` (official facts with sources) and `seo/strings.json` (texts per language).
URL pattern: `/<lang>/<city>/<area>/<case>-lawyer/`, e.g. `/ru/new-york/brooklyn/immigration-lawyer/`.

Each page has: keywords in title, H1, first paragraph, H2s and URL; lawyers registered in that area
(official NY open data, matched on firm name — NY data has no practice areas, and the page says so);
immigration courts / ICE office / free legal help with official source links; 4 FAQs; FAQPage +
BreadcrumbList schema (not LegalService: we are not a law firm); hreflang between languages; sitemap.

- GitHub Action `.github/workflows/seo-pages.yml` runs `python seo/build.py --fetch` (on changes in seo/,
  monthly, or by hand), downloads matching registrations from data.ny.gov and commits the pages.
- Locally: `python seo/build.py --data rows.json` with rows saved from the same API.
- Pages with no matching lawyers are not generated. Lists show name, firm, city, registration number
  and status only (decided 2026-12-21: names go into the pages so search engines can read them).
- `seo/last_build.json` has the page count and lawyers per page after each build.

Plan (first wave): NYC — Manhattan, Brooklyn, Queens, Bronx, Staten Island × immigration, ICE detention,
criminal/DUI, car accident, family, landlord-tenant × EN/ES/RU/ZH = up to 120 pages.

Notes
- robots.txt and sitemap.xml only count at the domain root. On a project site
  (edb2026.github.io/Lawyer-Navigator-AI-/) submit sitemap.xml in Google Search Console, or move to a
  custom domain.


## Wave 2 (2026-12-21): more metros
Pages are now built per metro from `seo/metros/<slug>/` (facts.json + strings_<lang>.json):
- **new-york**, **long-island** (Nassau, Suffolk): lawyer lists from NY State open data (same rules as above).
- **miami** (Miami, Fort Lauderdale, West Palm Beach), **los-angeles** (Los Angeles, Long Beach, Van Nuys, Pasadena, Santa Monica), **seattle** (Seattle, Kent, Bellevue, Tacoma, Everett): Florida, California and Washington don't publish lawyer data as open data, so these are guide pages without a lawyer list: how to check a license in the official bar search, courts, ICE office, free help, FAQ. A lawyer list can be added once an official data route exists (see docs/STATES.md).
- `/<lang>/` is a cities page linking every metro. Add a metro: create its folder and add its slug to `METROS` in build.py.
- Known gaps (left out rather than guessed): Suffolk eviction courts (five town District Courts, no street addresses on the court pages); Santa Monica criminal court; no ICE check-in address for LA (ice.gov says field offices are not check-in locations).

## Guides, AI search and Bing (2026-12-26)
- `seo/guides.py` builds plain-HTML guide pages in en/es/ru: `free-legal-help`, `free-immigration-legal-help`,
  `contact-congress-immigration-case`, `immigration-lawyers` (+ `/llms.txt`). Facts and texts come from the app's
  checked data (`demo/free-states.js`, `demo/i18n-congress.js`, `demo/i18n-reviews.js`, ...) via `node tools/guide_data.js`
  -> `seo/guide_data.json`; extra page texts and official source links are in guides.py. Every page says it is not legal advice.
- robots.txt (written by build.py): everyone allowed; OAI-SearchBot (ChatGPT search), ChatGPT-User, Googlebot, Bingbot named.
  GPTBot (OpenAI training) is blocked (owner decision 2026-12-27); it does not affect ChatGPT search.
- Home (`demo/index.html`): Organization + WebSite JSON-LD and static guide links in the footer (the app itself is JavaScript).
- The SEO Action pings IndexNow (Bing, Yandex and others) with every sitemap URL; key file `/<key>.txt` at the root.
  It also prints DNS and what crawlers get for key URLs (Cloudflare proxy would change the IPs and `server` header).
- Owner steps: Google Search Console (Domain property; Cloudflare can verify automatically) and Bing Webmaster Tools
  (Import from Google Search Console). Submit `sitemap.xml`.
