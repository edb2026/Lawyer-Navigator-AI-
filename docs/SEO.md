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
