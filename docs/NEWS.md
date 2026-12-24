# Immigration news section

Pages: `/<lang>/immigration-news/` for all 14 site languages (e.g. https://smartlawyernavigator.com/ru/immigration-news/).
Built by `news/build_news.py`, run once a day at 6 pm New York time by `.github/workflows/news.yml`.

## Sources (official, free, no key)
- USCIS "All News" RSS (`uscis.gov/news/rss-feed/59144`), falling back to the USCIS News Releases feed mirror.
- Federal Register API: documents from USCIS, EOIR (immigration courts) and ICE: final rules, proposed rules, notices, presidential documents.
- Skipped: paperwork/information-collection notices, Privacy Act notices, meetings, and criminal-case press releases (indictments, guilty pleas, sentences).
- Only `https://*.gov` links are kept. Every item links to its official original.
- EOIR has no news feed; EOIR rules arrive through the Federal Register.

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
