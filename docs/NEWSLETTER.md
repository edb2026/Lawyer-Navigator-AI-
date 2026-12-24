# Immigration newsletter (sent the day news comes out)

A free email for site visitors, sent on the day a change is published (no news, no email): what changed on official U.S. government immigration sites and what to do.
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

## Sources the daily run checks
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
Each issue is written in English from the sources, then in each language that has subscribers.
Translations are machine-made; the official English original is the one that counts.

## Sign-up form
- `#news` page of the site, box "Immigration news by email, the day it comes out": our language picker (14 site languages) + MailerLite's own embedded form.
- Code: `NEWSLETTER`, `nlBox`, `nlMount`, `nlSync` in demo/app.js; labels in demo/i18n-newsletter.js.
- MailerLite account 2883411, embedded form `c8QHsG` (group "Lawyer navigator", fields Email and language, reCAPTCHA on).
  The page loads MailerLite's universal.js; the form renders inside the box; the picked language is copied into the form's
  hidden `language` field. No secret key on the page.
- On smartlawyernavigator.com the MailerLite form loads. Inside the Claude app (which blocks outside scripts) a preview shows and nothing is sent.

## Topics
Subscribers tick any topics; codes go comma-separated into the MailerLite text field `topics` ("all" when none is ticked).
greencard_lottery (Green Card lottery, DV), family, work (work visas), eb (employment green cards EB-1 to EB-5), students (F-1, OPT),
visitors (tourist/visitor visas, entry), asylum, tps_parole, daca, citizenship (N-400), visa_bulletin, business (E-1/E-2, entrepreneurs),
court (immigration court and deportation), fees_forms (USCIS fees and forms). Labels in 14 languages: demo/i18n-newsletter.js.
The embedded MailerLite form has no topics field of its own, so the page adds a hidden `fields[topics]` input to it.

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

## Issues on the free MailerLite plan
The free plan has no RSS campaigns and its API can't send, so each issue is sent by the owner in MailerLite.
1. An issue is written in newsletter/issues/<date>.json (one block per language that has subscribers), following the rules above.
2. `python newsletter/build_issue.py newsletter/issues/<date>.json` writes newsletter/out/<date>/<lang>.html (not committed).
   The HTML has MailerLite's `{$unsubscribe}` link.
3. In MailerLite: Campaigns > Create campaign > Regular; sender news@smartlawyernavigator.com; recipients = the segment
   for that language (group "Lawyer navigator" and field language = code); content = Custom HTML, paste; send a test to yourself first.
A daily routine that writes the issue (only on days with news) is set up only after the owner says yes. Automatic sending (RSS campaigns or API) needs the paid Comfort plan.

## Legal line (required)

Every issue, the sign-up box and the home-page news block say, in the reader's language: "This is not legal advice. We do not provide legal consultations." (ru: «Это не юридическая консультация. Мы не даём юридических консультаций.»), bold in a red-bordered box The issue builder (newsletter/build_issue.py, LEGAL) adds it at the top and in the footer of every email; the site uses the key nl_legal.

## Questions for a lawyer (each item)

Each news item in an issue carries `ask`: about five questions the reader can ask a lawyer about their own situation. Questions only, never answers or advice. The builder shows them under the item and adds the line "For each news item we add a list of questions you can ask a lawyer" at the top. The sign-up box says the same (key nl_ask).

## Item layout

Each item: title; "Before" and "Now" side by side (fields `before`, `now`, every fact from the official source); who it affects; work permit (if any); what to do; the official source link; then `ask`, about five questions for a lawyer. Labels exist in all 14 languages (BEFORE_NOW, ASK_LABEL in build_issue.py).

## Welcome digest (news from the past 3 months)

New subscribers get, right after joining the group "Lawyer navigator", every official change of the past 3 months on the topics they ticked (same item layout as a daily issue).

- Content: `newsletter/digest/<date>.json`; each item has `topics` (`*` = every topic). Build with `python newsletter/build_digest.py newsletter/digest/<date>.json` → `newsletter/out/digest-<date>/<topic>.<lang>.html` and `all.<lang>.html`.
- MailerLite: one draft automation per topic (trigger: joins group; condition: field `topics` contains the code; then field `language` is `ru` → Russian email, else English), plus "all topics" (topics is `all` or empty). Automations stay OFF until the owner checks the test sent to news@.
- Topics with no official news in the window (as of 2026-12-24: greencard_lottery, work, students, visitors, daca) get no email.
- Refresh: add new items, drop items older than 3 months, rebuild, then paste each HTML into its automation email (automation must be turned off while editing).
