# Weekly immigration newsletter

A free weekly email for site visitors: what changed on official U.S. government immigration sites and what to do.
It is our own newsletter, not an official government one, and never called "official".

## Rules for every issue
- Only official sources (`.gov`). Every item links to its official original.
- Each item: what changed, who it affects, work permit (when relevant), what to do, source link.
- Calm, neutral, plain words. No hype, no alarm, no downplaying, no guesses about what may happen next.
  The owner's reason: bloggers exaggerate or play down immigration news with emotion; we give the link and a plain explanation.
- Dates, numbers and form names exactly as the source states them. If something can't be checked, leave it out or say so.
- Left out: press releases about criminal cases, arrests and enforcement statistics (they don't change the rules for applicants),
  paperwork notices and meetings (same filter as news/build_news.py).
- Footer: not official, not legal advice, the official text counts, one-click unsubscribe.

## Sources the weekly run checks
| Source | Where | How |
|---|---|---|
| USCIS news and alerts | `https://www.uscis.gov/news/rss-feed/59144` | RSS (already read by news/build_news.py) |
| Federal Register: USCIS, EOIR (immigration courts), ICE rules and notices (TPS, parole, fees) | `https://www.federalregister.gov/api/v1/documents.json` | API (already read by news/build_news.py) |
| State Department Visa Bulletin | `https://travel.state.gov/content/travel/en/legal/visa-law0/visa-bulletin.html` | page; new bulletin mid-month |
| EOIR (immigration courts) | `https://www.justice.gov/eoir` | page; EOIR rules also arrive through the Federal Register |

uscis.gov refuses requests from Claude's cloud computer; the GitHub Action (news.yml) can read the USCIS feed.

## Languages
The subscriber picks the language of the emails in the sign-up form (the 14 site languages).
The choice is stored in the MailerLite field `language` (and, if set, a group per language: `NEWSLETTER.groups` in demo/app.js).
Each week the issue is written in English from the sources, then in each language that has subscribers.
Translations are machine-made; the official English original is the one that counts.

## Sign-up form
- `#news` page of the site, box "Weekly immigration news by email": our language picker (14 site languages) + MailerLite's own embedded form.
- Code: `NEWSLETTER`, `nlBox`, `nlMount`, `nlSync` in demo/app.js; labels in demo/i18n-newsletter.js.
- MailerLite account 2883411, embedded form `c8QHsG` (group "Lawyer navigator", fields Email and language, reCAPTCHA on).
  The page loads MailerLite's universal.js; the form renders inside the box; the picked language is copied into the form's
  hidden `language` field. No secret key on the page.
- On smartlawyernavigator.com the MailerLite form loads. Inside the Claude app (which blocks outside scripts) a preview shows and nothing is sent.

## Turning it on (owner)
One MailerLite account serves both of the owner's sites (free plan: 250 subscribers in total, 2,500 emails a month, 3 forms;
the free plan's API can't send campaigns). Lawyer Navigator has its own group, form and sender, separate from Seattle Furniture Hub.
1. Subscribers > Fields: add a text field named `language`.
2. Subscribers > Groups: add a group `Lawyer Navigator`.
3. Forms > Embedded forms: new form for group `Lawyer Navigator` with fields Email and `language`, double opt-in on.
   Send its embed code (nothing secret): the account id and form id from it go into `NEWSLETTER` in demo/app.js.
4. Domains: add smartlawyernavigator.com, put the DNS records MailerLite shows into Cloudflare DNS, press Verify.
   Sender: news@smartlawyernavigator.com (Cloudflare Email Routing forwards it to the owner's inbox, so the confirmation email arrives).
No API key is needed for the sign-up form.

## Weekly run (to be set up later, only after the owner says yes)
Once a week: read the sources above for the last 7 days, drop the excluded kinds, write the issue in the format above,
make one version per subscriber language, and prepare one MailerLite campaign per language.
On the free plan the owner presses Send in MailerLite; automatic sending needs a paid plan and an API key stored as a GitHub secret.
