# Immigration news section

Pages: `/<lang>/immigration-news/` for all 14 site languages (e.g. https://smartlawyernavigator.com/ru/immigration-news/).
Built by `news/build_news.py`, run once a day at 6 pm New York time by `.github/workflows/news.yml`.

## Sources: 9 official sources (free, no key)
Code: `news/enrich.py` (fetchers, status, topics, cancellations) called by `news/build_news.py`.
| Source | How |
|---|---|
| USCIS | USCIS "All News" RSS (`uscis.gov/news/rss-feed/59144`, fallback: News Releases feed mirror) + Federal Register documents from USCIS |
| DHS | Federal Register documents from DHS, immigration-related only |
| Federal Register | API `federalregister.gov/api/v1/documents.json`: final rules, proposed rules, notices, presidential documents; plus **public inspection** (`/api/v1/public-inspection-documents/current.json`) with the same agency and immigration filter, taken early (owner's ask 2027-01-02) |
| EOIR (immigration courts) | Federal Register documents from EOIR (EOIR has no news feed) |
| State Department | Visa Bulletin page (current and coming month's bulletin) + Federal Register visa documents, immigration-related only |
| White House | presidential actions feed (`whitehouse.gov/presidential-actions/feed/`) + presidential documents in the Federal Register, immigration-related only (the same order from both is shown once) |
| ICE | Federal Register documents from ICE (arrest and criminal-case press releases are skipped on purpose) |
| CBP | Federal Register documents from CBP, entry/admission-related only (not trade) |
| Congress | GovInfo feeds (`govinfo.gov/rss/plaw.xml`, `bills-enr.xml`, `bills.xml`): new laws, bills passed by both chambers, new bills; immigration-related only |
- Skipped: paperwork/information-collection notices, Privacy Act notices, meetings, criminal-case press releases.
- Only `https://*.gov` links are kept. Every item links to its official original.
- Checked once a day at 6 pm New York time (no more often on purpose).

## Item template and status
Each item on `/<lang>/immigration-news/` has a stable anchor `id="n-" + first 10 hex of sha1(item id)` (`anchor()` in `news/build_news.py`). Opening `/ru/immigration-news/#n-xxxxxxxxxx` scrolls to that item and opens its "Explain with AI" list; the newsletter's "Проверить ещё раз >>" link uses it.
Every item shows: date · source, status badge, title, What changed (official summary), Effective date (or "Public comments accepted until" for proposals, "Signed" for presidential documents), Who it may affect (newsletter topic codes found by keywords), Later document (if cancelled), Official source link. Labels in 14 languages: `news/labels.json` (bundled into `app/news.js` as `NEWS_LABELS`).
- `proposed`: proposed rule, request for comments, bill (incl. passed both chambers, not yet signed).
- `adopted`: final rule, notice, signed presidential action, new law, Visa Bulletin; or a USCIS item whose text names a start date. Turns into `in_effect` once the effective date has come (the app also checks the date on the visitor's side).
- `info`: announcement with no rule status.
- `rescinded` / `paused` / `blocked`: a later official document withdrew/ended, delayed or (court) blocked it; the item then shows a "Later document" link.
  Automatic for Federal Register documents that share a regulation number (RIN) or (with similar titles) a docket.
  By hand: `news/status_marks.json` = `{"<item id>": {"kind": "rescinded|paused|blocked", "url": "https://...gov/...", "title": "...", "date": "YYYY-MM-DD"}}`.
- Items that themselves mention a court order also get a small "Court decision" badge.

## Languages
- Page text (titles, labels, notes) is written in all 14 languages (`news/ui.json`).
- Free version: the news items themselves stay in English, with a note in each language that machine translation is coming.

## Paid translation (prepared, OFF)
`news/translate.py` translates each new item into the 13 other languages with the Claude API and stores it in `news/items.json` (`tr`). Each item is translated once; the page marks it "machine translation" and keeps the link to the English original.

To switch it on (repository Settings > Secrets and variables > Actions):
1. Secret `ANTHROPIC_API_KEY` (from console.anthropic.com; paid usage).
2. Variable `NEWS_TRANSLATE` = `on`.
3. Optional: `NEWS_TRANSLATE_MODEL` (default `claude-opus-5-5`; a cheaper model such as `claude-haiku-5-5` can be set), `NEWS_TRANSLATE_MAX` (items per run, default 10).
To switch it off again, set `NEWS_TRANSLATE` to anything else or delete it.

## Search
A search box on `#news` (app) and on each `/<lang>/immigration-news/` page filters items as the visitor types (all words must match; word endings are loosened by 1 letter for words of 6+ letters, 2 for 8+).
It looks through the English original, the translation in the visitor's language when there is one, the status / source / topic labels in that language,
country names in that language (the browser's own `Intl.DisplayNames`) and a small glossary of common words in 14 languages (`news/gloss.json`:
English pattern -> the visitor's words, e.g. "asylum" -> "убежище"). In the app it searches the full list (`news/items.json`, up to 300), on the static pages the 60 shown.

## "Explain with AI" button
Every item (app `#news` and static pages) has a button that opens a short list of AI assistants (`news/ai.json`). Picking one opens it in a new tab
with "Explain this news to me again in simple words" (visitor's language) + the title, summary and official link.
ChatGPT (`chatgpt.com/?q=`), Claude (`claude.ai/new?q=`), Microsoft Copilot (`copilot.microsoft.com/?q=`) and Perplexity (`perplexity.ai/search/new?q=`) get the question prefilled.
Gemini and Grok have no documented web link that prefills a question, so the question is copied to the clipboard and the site opens; the visitor pastes it.
The box always shows "an AI's answer is not legal advice; the official source counts". Item titles also link to the official source.


## Not yet officially published (public inspection)

Federal Register documents are often readable on public inspection a day or more before their formal publication date.
Since 2027-01-02 the news run takes them early: `enrich.fetch_fr_pi()` reads the public inspection list with the same
agencies (USCIS, EOIR, ICE in full; DHS, CBP, State immigration-related only; presidential documents immigration-related
only). Any Federal Register item whose publication date is later than today gets `"pending": true` in `news/items.json`
and, on the site and in the app, the badge "⏳ Not yet officially published" (`st_pending`, 14 languages) and the line
"Official publication date: <date>" (`f_pub`). The item keeps the id `fr:<document number>`, so when the document is
formally published the Federal Register record (with its abstract, dates and the federalregister.gov/documents link)
replaces the public inspection record: no duplicate. The badge disappears by itself on the publication date.
The newsletter should show the same badge for items with `"pending": true`.
