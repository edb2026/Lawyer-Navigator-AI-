"""Build email HTML for one newsletter issue (docs/NEWSLETTER.md).

    python newsletter/build_issue.py newsletter/issues/2026-12-24.json

Writes newsletter/out/<date>/<lang>.html for every language in the JSON.
The HTML is pasted into MailerLite's custom HTML editor; {$unsubscribe} is MailerLite's unsubscribe link.
"""
import html, json, os, sys

e = lambda s: html.escape(str(s), quote=True)
BLUE = "#0a5cff"


def item(it, L):
    rows = [(L["what"], it["what"])]
    if it.get("who"): rows.append((L["who"], it["who"]))
    if it.get("work"): rows.append((L["work"], it["work"]))
    rows.append((L["todo"], it["todo"]))
    body = "".join(f'<p style="margin:10px 0 0;font-size:16px;line-height:1.5;color:#14181f"><strong>{e(k)}:</strong> {e(v)}</p>' for k, v in rows)
    return (f'<tr><td style="padding:20px 24px;border-top:1px solid #dde2ea">'
            f'<h2 style="margin:0;font-size:19px;line-height:1.3;color:#14181f">{e(it["h"])}</h2>{body}'
            f'<p style="margin:12px 0 0;font-size:15px"><strong>{e(L["src"])}:</strong> '
            f'<a href="{e(it["url"])}" style="color:{BLUE};font-weight:bold">{e(it["src"])}</a></p></td></tr>')


def build(d, lang):
    x = d[lang]
    news = f"https://smartlawyernavigator.com/demo/#news"
    foot = "".join(f'<p style="margin:6px 0">{e(p)}</p>' for p in x["foot"])
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{e(x["subject"])}</title></head>
<body style="margin:0;padding:0;background:#eef1f5;font-family:Arial,Helvetica,sans-serif">
<div style="display:none;max-height:0;overflow:hidden">{e(x["preheader"])}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef1f5"><tr><td align="center" style="padding:16px 8px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:640px;background:#ffffff;border-radius:12px;overflow:hidden">
<tr><td style="background:{BLUE};padding:24px;color:#ffffff"><p style="margin:0 0 6px;font-size:13px;opacity:.9">Smart Lawyer Navigator</p>
<h1 style="margin:0 0 8px;font-size:28px;line-height:1.15">{e(x["title"])}</h1><p style="margin:0;font-size:16px;line-height:1.5">{e(x["intro"])}</p></td></tr>
{"".join(item(it, x["labels"]) for it in x["items"])}
<tr><td style="padding:18px 24px;background:#f6f8fb;color:#5a6372;font-size:13px;line-height:1.5;border-top:1px solid #dde2ea">{foot}
<p style="margin:10px 0 0"><a href="{news}" style="color:#5a6372">{e(x["site"])}</a> · <a href="{{$unsubscribe}}" style="color:#5a6372">{e(x["unsub"])}</a></p></td></tr>
</table></td></tr></table></body></html>
"""


if __name__ == "__main__":
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", d["date"])
    os.makedirs(out, exist_ok=True)
    for lang in [k for k in d if k != "date"]:
        open(os.path.join(out, lang + ".html"), "w", encoding="utf-8").write(build(d, lang))
        print("wrote", os.path.join(out, lang + ".html"))
