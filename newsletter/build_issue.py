"""Build email HTML for one newsletter issue (docs/NEWSLETTER.md).

    python newsletter/build_issue.py newsletter/issues/2026-12-24.json

Writes newsletter/out/<date>/<lang>.html for every language in the JSON.
The HTML is pasted into MailerLite's custom HTML editor; {$unsubscribe} is MailerLite's unsubscribe link.
"""
import html, json, os, sys

e = lambda s: html.escape(str(s), quote=True)
BLUE = "#0a5cff"

# Always shown in every issue, at the top and in the footer (owner's rule, 2026-12-24).
LEGAL = {'ru': 'Это не юридическая консультация. Мы не даём юридических консультаций.', 'en': 'This is not legal advice. We do not provide legal consultations.', 'es': 'Esto no es asesoría legal. No ofrecemos consultas legales.', 'zh': '这不是法律意见。我们不提供法律咨询。', 'ar': 'هذه ليست استشارة قانونية. نحن لا نقدّم استشارات قانونية.', 'hi': 'यह कानूनी सलाह नहीं है। हम कानूनी परामर्श नहीं देते।', 'pl': 'To nie jest porada prawna. Nie udzielamy konsultacji prawnych.', 'tl': 'Hindi ito legal na payo. Hindi kami nagbibigay ng legal na konsultasyon.', 'vi': 'Đây không phải là tư vấn pháp lý. Chúng tôi không cung cấp dịch vụ tư vấn pháp lý.', 'ko': '이것은 법률 자문이 아닙니다. 저희는 법률 상담을 제공하지 않습니다.', 'ht': 'Sa a se pa yon konsèy legal. Nou pa bay konsiltasyon legal.', 'uk': 'Це не юридична консультація. Ми не надаємо юридичних консультацій.', 'pt': 'Isto não é aconselhamento jurídico. Não oferecemos consultas jurídicas.', 'bn': 'এটি আইনি পরামর্শ নয়। আমরা আইনি পরামর্শ সেবা দিই না।'}


# Each item may carry "ask": questions the reader can ask a lawyer (questions only, no answers).
ASK_LABEL = {'en': 'Questions you can ask a lawyer about your situation', 'ru': 'Вопросы, которые можно задать адвокату по своей ситуации', 'es': 'Preguntas que puede hacerle a un abogado sobre su situación', 'zh': '可以就您的情况向律师提出的问题', 'ar': 'أسئلة يمكنك طرحها على محامٍ بشأن وضعك', 'hi': 'अपनी स्थिति के बारे में वकील से पूछे जा सकने वाले सवाल', 'pl': 'Pytania, które możesz zadać prawnikowi o swojej sytuacji', 'tl': 'Mga tanong na puwede mong itanong sa abogado tungkol sa iyong sitwasyon', 'vi': 'Những câu hỏi bạn có thể hỏi luật sư về trường hợp của mình', 'ko': '본인 상황에 대해 변호사에게 물어볼 수 있는 질문', 'ht': 'Kesyon ou ka poze yon avoka sou sitiyasyon w', 'uk': 'Питання, які можна поставити адвокату щодо своєї ситуації', 'pt': 'Perguntas que você pode fazer a um advogado sobre a sua situação', 'bn': 'আপনার পরিস্থিতি নিয়ে আইনজীবীকে যে প্রশ্নগুলো করতে পারেন'}
ASK_NOTE = {'ru': 'По каждой новой новости мы пришлём вам пять правильных вопросов, которые стоит задать вашему адвокату, чтобы вы были уверены, что ваша ситуация под контролем.', 'en': "For every new news item, we'll send you five right questions to ask your lawyer, so you can be sure your situation is under control.", 'es': 'Por cada noticia nueva le enviaremos cinco preguntas adecuadas para hacerle a su abogado, para que esté seguro de que su situación está bajo control.', 'zh': '每有一条新消息，我们都会给您发送五个值得问律师的问题，让您确信自己的情况在掌控之中。', 'ar': 'مع كل خبر جديد نرسل لك خمسة أسئلة مناسبة لتطرحها على محاميك، لتطمئن إلى أن وضعك تحت السيطرة.', 'hi': 'हर नई खबर पर हम आपको पाँच सही सवाल भेजेंगे जो आपको अपने वकील से पूछने चाहिए, ताकि आप भरोसा रख सकें कि आपकी स्थिति नियंत्रण में है।', 'pl': 'Przy każdej nowej wiadomości wyślemy Ci pięć trafnych pytań do zadania Twojemu prawnikowi, abyś miał pewność, że Twoja sytuacja jest pod kontrolą.', 'tl': 'Sa bawat bagong balita, padadalhan ka namin ng limang tamang tanong na dapat mong itanong sa iyong abogado, para makasiguro kang kontrolado ang iyong sitwasyon.', 'vi': 'Với mỗi tin mới, chúng tôi sẽ gửi bạn năm câu hỏi đúng để hỏi luật sư của mình, để bạn yên tâm rằng tình huống của mình đang được kiểm soát.', 'ko': '새 소식이 있을 때마다 변호사에게 꼭 물어볼 다섯 가지 질문을 보내 드려, 본인 상황이 잘 관리되고 있다는 확신을 드립니다.', 'ht': 'Pou chak nouvo nouvèl, n ap voye ba ou senk bon kesyon pou w poze avoka w, pou w ka sèten sitiyasyon w anba kontwòl.', 'uk': 'До кожної нової новини ми надішлемо вам п’ять правильних питань, які варто поставити вашому адвокату, щоб ви були впевнені, що ваша ситуація під контролем.', 'pt': 'A cada nova notícia, enviaremos cinco perguntas certas para você fazer ao seu advogado, para ter certeza de que sua situação está sob controle.', 'bn': 'প্রতিটি নতুন খবরের সাথে আমরা আপনাকে পাঁচটি সঠিক প্রশ্ন পাঠাব, যা আপনার আইনজীবীকে করা উচিত, যাতে আপনি নিশ্চিত থাকতে পারেন যে আপনার পরিস্থিতি নিয়ন্ত্রণে আছে।'}


BEFORE_NOW = {'en': ('Before', 'Now'), 'ru': ('Как было', 'Как стало'), 'es': ('Antes', 'Ahora'), 'zh': ('以前', '现在'), 'ar': ('كيف كان', 'كيف أصبح'), 'hi': ('पहले', 'अब'), 'pl': ('Jak było', 'Jak jest'), 'tl': ('Dati', 'Ngayon'), 'vi': ('Trước đây', 'Bây giờ'), 'ko': ('이전', '현재'), 'ht': ('Anvan', 'Kounye a'), 'uk': ('Як було', 'Як стало'), 'pt': ('Antes', 'Agora'), 'bn': ('আগে', 'এখন')}


def item(it, L, lang="en"):
    """One news item: before / now side by side, who it affects, what to do, the official source, then questions for a lawyer."""
    P = '<p style="margin:10px 0 0;font-size:16px;line-height:1.5;color:#14181f"><strong>{}:</strong> {}</p>'
    body = ""
    if it.get("before") and it.get("now"):
        bl, nl = L.get("before") or BEFORE_NOW.get(lang, BEFORE_NOW["en"])[0], L.get("now") or BEFORE_NOW.get(lang, BEFORE_NOW["en"])[1]
        cell = '<td valign="top" width="50%" style="padding:10px 12px;background:{bg};border-radius:8px;font-size:15px;line-height:1.45;color:#14181f"><p style="margin:0 0 4px;font-size:13px;font-weight:bold;color:{c};text-transform:uppercase">{h}</p>{t}</td>'
        body += ('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:12px 0 0;border-collapse:separate;border-spacing:6px 0"><tr>'
                 + cell.format(bg="#f3f4f6", c="#5a6372", h=e(bl), t=e(it["before"]))
                 + cell.format(bg="#eaf7ee", c="#1a7f37", h=e(nl), t=e(it["now"])) + '</tr></table>')
    else:
        body += P.format(e(L["what"]), e(it["what"]))
    if it.get("who"): body += P.format(e(L["who"]), e(it["who"]))
    if it.get("work"): body += P.format(e(L["work"]), e(it["work"]))
    body += P.format(e(L["todo"]), e(it["todo"]))
    body += (f'<p style="margin:12px 0 0;font-size:15px"><strong>{e(L["src"])}:</strong> '
             f'<a href="{e(it["url"])}" style="color:{BLUE};font-weight:bold">{e(it["src"])}</a></p>')
    if it.get("ask"):
        qs = "".join(f'<li style="margin:4px 0">{e(q)}</li>' for q in it["ask"])
        body += (f'<div style="margin:12px 0 0;padding:10px 14px;background:#f2f6ff;border-left:4px solid {BLUE};border-radius:6px">'
                 f'<p style="margin:0;font-size:15px;color:#14181f"><strong>{e(L.get("ask") or ASK_LABEL.get(lang, ASK_LABEL["en"]))}:</strong></p>'
                 f'<ol style="margin:6px 0 0;padding-left:20px;font-size:15px;line-height:1.45;color:#14181f">{qs}</ol></div>')
    return (f'<tr><td style="padding:20px 24px;border-top:1px solid #dde2ea">'
            f'<h2 style="margin:0;font-size:19px;line-height:1.3;color:#14181f">{e(it["h"])}</h2>{body}</td></tr>')


def build(d, lang):
    x = d[lang]
    news = f"https://smartlawyernavigator.com/demo/#news"
    legal = LEGAL.get(lang, LEGAL["en"])
    foot = f'<p style="margin:6px 0;font-weight:bold">{e(legal)}</p>' + "".join(f'<p style="margin:6px 0">{e(p)}</p>' for p in x["foot"])
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{e(x["subject"])}</title></head>
<body style="margin:0;padding:0;background:#eef1f5;font-family:Arial,Helvetica,sans-serif">
<div style="display:none;max-height:0;overflow:hidden">{e(x["preheader"])}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef1f5"><tr><td align="center" style="padding:16px 8px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:640px;background:#ffffff;border-radius:12px;overflow:hidden">
<tr><td style="background:{BLUE};padding:24px;color:#ffffff"><p style="margin:0 0 6px;font-size:13px;opacity:.9">Smart Lawyer Navigator</p>
<h1 style="margin:0 0 8px;font-size:28px;line-height:1.15">{e(x["title"])}</h1><p style="margin:0;font-size:16px;line-height:1.5">{e(x["intro"])}</p></td></tr>
<tr><td style="padding:16px 24px 0"><div style="padding:12px 14px;border:2px solid #d62828;border-radius:8px;background:#fff4f4;color:#14181f;font-size:16px;line-height:1.4;font-weight:bold">{e(legal)}</div>
<p style="margin:12px 0 0;font-size:15px;line-height:1.45;color:#14181f">{e(ASK_NOTE.get(lang, ASK_NOTE["en"]))}</p></td></tr>
{"".join(item(it, x["labels"], lang) for it in x["items"])}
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
