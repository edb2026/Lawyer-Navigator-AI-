# SEO landing pages (static, on GitHub Pages)

Built by `seo/build.py` from `seo/facts.json` (official facts with sources) and `seo/strings.json` (texts per language).
URL pattern: `/<lang>/<city>/<area>/<case>-lawyer/`, e.g. `/ru/new-york/brooklyn/immigration-lawyer/`.

Each page has: keywords in title, H1, first paragraph, H2s and URL; lawyers registered in that area
(official NY open data, matched on firm name — NY data has no practice areas, and the page says so);
immigration courts / ICE office / free legal help with official source links; 4 FAQs; FAQPage +
BreadcrumbList schema (not LegalService: we are not a law firm); hreflang between languages; sitemap.

- `python seo/build.py --sample` — sample pages, lawyer list loads live in the browser from data.ny.gov.
- `python seo/build.py --attorneys data/ny.json` — full build with a static lawyer list (export from
  `backend/app/sources/ny_open_data.py`). Pages with no matching lawyers are not generated.

Plan (first wave): NYC — Manhattan, Brooklyn, Queens, Bronx, Staten Island × immigration, ICE detention,
criminal/DUI, car accident, family, landlord-tenant × EN/ES/RU/ZH = up to 120 pages.

Notes
- robots.txt and sitemap.xml only count at the domain root. On a project site
  (edb2026.github.io/Lawyer-Navigator-AI-/) submit sitemap.xml in Google Search Console, or move to a
  custom domain.
- A static lawyer list publishes real names from public NY data in this repository; the demo so far
  kept real records out of the repo. Decide before the full build.
