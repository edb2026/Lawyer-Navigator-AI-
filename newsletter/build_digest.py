"""Build the welcome digest: all news of the past 3 months, one email per topic and language.

    python newsletter/build_digest.py newsletter/digest/2026-12-24.json

Writes newsletter/out/digest-<to>/<topic>.<lang>.html and all.<lang>.html.
Each item lists its topics; "*" means every topic. A topic with no items gets no email.
Same layout as a daily issue (build_issue.py): before/now, who, what to do, source, questions for a lawyer,
the legal line in a red box at the top and in the footer.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_issue

TOPIC_NAMES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "demo", "i18n-newsletter.js")


def topic_names():
    s = open(TOPIC_NAMES, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'window\.I18N\["(\w+)"\], (\{.*\})\);', s):
        x = json.loads(m.group(2))
        if "nl_topic" in x:
            out[m.group(1)] = x["nl_topic"]
    return out


def issue(d, lang, items, topic_label):
    x = d[lang]
    all_ = topic_label is None
    return {"subject": x["subject_all"] if all_ else x["subject"].format(topic=topic_label),
            "preheader": x["intro"], "title": x["title_all"] if all_ else x["title"].format(topic=topic_label),
            "intro": x["intro"], "labels": x["labels"], "foot": x["foot"], "unsub": x["unsub"], "site": x["site"],
            "items": [dict(it[lang], url=it["url"]) for it in items]}


def main(path):
    d = json.load(open(path, encoding="utf-8"))
    names = topic_names()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "digest-" + d["period"]["to"])
    os.makedirs(out, exist_ok=True)
    topics = sorted({t for it in d["items"] for t in it["topics"] if t != "*"})
    made = []
    for lang in [k for k in ("ru", "en") if k in d]:
        jobs = [("all", d["items"], None)] + [(t, [it for it in d["items"] if t in it["topics"] or "*" in it["topics"]], names[lang][t]) for t in topics]
        for key, items, label in jobs:
            x = issue(d, lang, items, label)
            html = build_issue.build({lang: x}, lang)
            f = os.path.join(out, f"{key}.{lang}.html")
            open(f, "w", encoding="utf-8").write(html)
            made.append((key, lang, len(items), x["subject"]))
    for m in made:
        print(*m, sep=" | ")


if __name__ == "__main__":
    main(sys.argv[1])
