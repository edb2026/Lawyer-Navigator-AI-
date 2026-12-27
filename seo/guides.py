"""Plain-HTML guide pages for the main questions people ask (search engines and AI search read them
without running JavaScript). Built from seo/guide_data.json, which tools/guide_data.js collects from the
checked data and texts the app already uses (demo/*.js), plus the short page texts below.

Pages, for each language in GLANGS:
  /<lang>/free-legal-help/                     free legal aid in every state (FREE_STATES, checked date shown)
  /<lang>/free-immigration-legal-help/         nonprofit and official immigration help
  /<lang>/contact-congress-immigration-case/   asking a member of Congress about a stuck USCIS case
  /<lang>/immigration-lawyers/                 finding and checking an immigration or asylum lawyer
Also writes /llms.txt. Called from seo/build.py build(); can run alone: python seo/guides.py
Every outside fact links to its official source. Not legal advice, and every page says so.
"""
from __future__ import annotations

import html
import json
import os
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEO = os.path.join(ROOT, "seo")
BASE = "https://smartlawyernavigator.com/"
GLANGS = ["en", "es", "ru"]
SLUGS = ["free-immigration-legal-help", "immigration-lawyers", "contact-congress-immigration-case", "free-legal-help"]
e = lambda s: html.escape(str(s), quote=True)

# Official pages read for these guides (Dec 2026)
SRC = {
    "asylum": "https://www.uscis.gov/humanitarian/refugees-and-asylum/asylum/obtaining-asylum-in-the-united-states",
    "who_rep": "https://www.justice.gov/eoir/can-someone-represent-you-eoir",
    "disciplined": "https://www.justice.gov/eoir/list-of-currently-disciplined-practitioners",
    "scams": "https://www.uscis.gov/avoid-scams",
    "find_rep": "https://www.house.gov/representatives/find-your-representative",
    "senators": "https://www.senate.gov/senators/senators-contact.htm",
    "uscis_status": "https://egov.uscis.gov/",
    "court_case": "https://acis.eoir.justice.gov/en/",
    "eoir": "https://www.justice.gov/eoir",
    "fee_uscis": "https://my.uscis.gov/accounts/annual-asylum-fee/start/overview",
    "fee_court": "https://epay.eoir.justice.gov/index",
    "ny_search": "https://iapps.courts.state.ny.us/attorneyservices/search",
}

NOT_ADVICE = {
    "en": "This is not legal advice. We do not give legal advice. Smart Lawyer Navigator is not a law firm and does not recommend lawyers.",
    "es": "Esto no es asesoría legal. No damos asesoría legal. Smart Lawyer Navigator no es un bufete y no recomienda abogados.",
    "ru": "Это не юридическая консультация. Мы не даём юридических консультаций. Smart Lawyer Navigator — не юридическая фирма и не рекомендует адвокатов.",
}

T = {
"en": {
 "home": "Smart Lawyer Navigator", "guides": "Guides", "more": "More guides", "open_app": "Open Smart Lawyer Navigator",
 "updated": "Page updated {d}.", "langs": "Other languages",
 "free-legal-help": ("Free legal help in every US state",
   "Free legal aid websites and programs in all 50 states and DC, nationwide free legal answers and free immigration help, with links to official sources."),
 "free-immigration-legal-help": ("Free immigration legal help in the US",
   "Where immigrants can get free or low-cost legal help: nonprofit directories, the Justice Department's pro bono list for immigration court, state legal aid and official case status sites."),
 "contact-congress-immigration-case": ("Ask your member of Congress about a delayed USCIS case",
   "How to ask your U.S. Representative or Senator for help when a USCIS case (work permit, green card, citizenship) is stuck: who to contact, papers to attach, a sample letter."),
 "immigration-lawyers": ("Immigration and asylum lawyers: how to find and check one",
   "Who can represent you in immigration matters, immigration lawyers in New York from official registry data, free asylum help, the one-year asylum rule and how to check a lawyer."),
 "nat_h": "Free help anywhere in the US", "states_h": "Free legal aid by state", "state_lsc": "Programs funded by the Legal Services Corporation:",
 "aba_no": "ABA Free Legal Answers is not offered in: {s}.", "jump": "Jump to your state:",
 "imm_intro": "Free and low-cost immigration help comes mostly from nonprofit organizations and from lawyers who volunteer (pro bono). These directories list them. Each organization decides which cases it can take, so contact several.",
 "imm_dir_h": "Find free or low-cost immigration help near you", "imm_court_h": "Free lawyers for immigration court",
 "imm_court_p": "The Justice Department keeps a list of organizations and lawyers who offer free help in immigration court, arranged by court.",
 "imm_state_h": "Free legal aid in your state", "imm_state_p": "Each state has a free legal aid website. Many legal aid programs also help with some immigration matters.",
 "imm_scam_h": "Who may help you, and who may not",
 "imm_scam_p": "USCIS says only attorneys and representatives accredited by the Justice Department may give you immigration legal advice or represent you. \u201cNotarios\u201d, notaries public and immigration consultants may not.",
 "imm_scam_link": "USCIS: avoid immigration scams",
 "cg_lead": "If your USCIS case (work permit, green card, citizenship or another form) is taking much longer than it should, your member of Congress can ask the agency about it, for free.",
 "cg_tool": "Find your Representative and Senators by ZIP code and make a letter in your language",
 "cg_find_h": "1. Find who represents you", "cg_house": "Find your Representative (house.gov)", "cg_senate": "Contact your Senators (senate.gov)",
 "cg_papers_h": "2. Papers to attach (copies only, never originals)", "cg_letter_h": "3. Sample letter (send it in English)",
 "cg_rules_h": "4. Before you send",
 "law_intro": "Immigration law is federal. The immigration courts accept a lawyer who is in good standing with the bar of the highest court of any U.S. state, so your immigration lawyer does not have to be licensed in your state.",
 "law_who_h": "Who can represent you", "law_who_p": "In immigration court you can be represented by a lawyer in good standing with a U.S. state bar, or by a representative accredited by the Justice Department who works for a recognized organization.", "law_other": "Guide pages for other cities",
 "law_ny_h": "Immigration lawyers in New York (official registry data)",
 "law_ny_p": "These pages list lawyers registered with New York State whose firm names point to immigration work, with their registration status from the official data. Pages for other cities explain how to check a license there.",
 "law_app": "See immigration lawyers with Google reviews and checked licenses",
 "law_asy_h": "Looking for an asylum lawyer", "law_asy_rule": "USCIS says you must apply for asylum within one year of your last arrival in the United States, unless you can show changed or extraordinary circumstances and that you applied within a reasonable time after them.",
 "law_asy_who": "If you apply on your own (affirmative asylum), a USCIS asylum officer interviews you. If you are in removal proceedings (defensive asylum), an immigration judge decides.",
 "law_asy_free": "For free help with an asylum case, try the Justice Department's pro bono list for your immigration court and the nonprofit directory below.",
 "law_check_h": "Check a lawyer before you pay",
 "law_check_1": "Check the lawyer's license with the state bar where they are licensed. New York: official attorney search.",
 "law_check_2": "Check the Justice Department's list of currently disciplined immigration practitioners.",
 "src": "Source", "sources": "Sources",
 "ny_city": "New York", "li": "Long Island",
},
"es": {
 "home": "Smart Lawyer Navigator", "guides": "Guías", "more": "Más guías", "open_app": "Abrir Smart Lawyer Navigator",
 "updated": "Página actualizada el {d}.", "langs": "Otros idiomas",
 "free-legal-help": ("Ayuda legal gratuita en cada estado de EE. UU.",
   "Sitios y programas de ayuda legal gratuita en los 50 estados y DC, respuestas legales gratis en línea y ayuda gratuita de inmigración, con enlaces a fuentes oficiales."),
 "free-immigration-legal-help": ("Ayuda legal de inmigración gratuita en EE. UU.",
   "Dónde pueden los inmigrantes obtener ayuda legal gratuita o de bajo costo: directorios de organizaciones sin fines de lucro, la lista pro bono del Departamento de Justicia para la corte de inmigración, ayuda legal estatal y sitios oficiales."),
 "contact-congress-immigration-case": ("Pida ayuda a su congresista con un caso de USCIS retrasado",
   "Cómo pedir ayuda a su representante o senador cuando un caso de USCIS (permiso de trabajo, green card, ciudadanía) está detenido: a quién contactar, qué documentos adjuntar y una carta modelo."),
 "immigration-lawyers": ("Abogados de inmigración y asilo: cómo encontrar y verificar uno",
   "Quién puede representarle en asuntos de inmigración, abogados de inmigración en Nueva York según datos oficiales, ayuda gratuita para asilo, la regla de un año y cómo verificar a un abogado."),
 "nat_h": "Ayuda gratuita en todo EE. UU.", "states_h": "Ayuda legal gratuita por estado", "state_lsc": "Programas financiados por la Legal Services Corporation:",
 "aba_no": "ABA Free Legal Answers no se ofrece en: {s}.", "jump": "Vaya a su estado:",
 "imm_intro": "La ayuda de inmigración gratuita o de bajo costo viene sobre todo de organizaciones sin fines de lucro y de abogados voluntarios (pro bono). Estos directorios las reúnen. Cada organización decide qué casos puede aceptar, así que contacte a varias.",
 "imm_dir_h": "Ayuda de inmigración gratuita o de bajo costo cerca de usted", "imm_court_h": "Abogados gratuitos para la corte de inmigración",
 "imm_court_p": "El Departamento de Justicia tiene una lista de organizaciones y abogados que ofrecen ayuda gratuita en la corte de inmigración, ordenada por corte.",
 "imm_state_h": "Ayuda legal gratuita en su estado", "imm_state_p": "Cada estado tiene un sitio de ayuda legal gratuita. Muchos programas de ayuda legal también atienden algunos asuntos de inmigración.",
 "imm_scam_h": "Quién puede ayudarle y quién no",
 "imm_scam_p": "USCIS dice que solo los abogados y los representantes acreditados por el Departamento de Justicia pueden darle asesoría legal de inmigración o representarle. Los \u201cnotarios\u201d, notarios públicos y consultores de inmigración no pueden.",
 "imm_scam_link": "USCIS: evite fraudes de inmigración",
 "cg_lead": "Si su caso de USCIS (permiso de trabajo, green card, ciudadanía u otro formulario) tarda mucho más de lo normal, su congresista puede preguntar a la agencia por él, gratis.",
 "cg_tool": "Encuentre a su representante y senadores por código postal y prepare una carta en su idioma",
 "cg_find_h": "1. Encuentre quién le representa", "cg_house": "Encuentre a su representante (house.gov)", "cg_senate": "Contacte a sus senadores (senate.gov)",
 "cg_papers_h": "2. Documentos para adjuntar (solo copias, nunca originales)", "cg_letter_h": "3. Carta modelo (envíela en inglés)",
 "cg_rules_h": "4. Antes de enviar",
 "law_intro": "La ley de inmigración es federal. Las cortes de inmigración aceptan a un abogado en regla con el colegio de abogados del tribunal más alto de cualquier estado, así que su abogado de inmigración no tiene que tener licencia en su estado.",
 "law_who_h": "Quién puede representarle", "law_who_p": "En la corte de inmigración puede representarle un abogado en regla con el colegio de abogados de un estado, o un representante acreditado por el Departamento de Justicia que trabaja para una organización reconocida.", "law_other": "Páginas guía de otras ciudades",
 "law_ny_h": "Abogados de inmigración en Nueva York (datos oficiales del registro)",
 "law_ny_p": "Estas páginas muestran abogados registrados en el estado de Nueva York cuyos bufetes indican trabajo de inmigración, con su estado de registro según los datos oficiales. Las páginas de otras ciudades explican cómo verificar una licencia allí.",
 "law_app": "Ver abogados de inmigración con reseñas de Google y licencia verificada",
 "law_asy_h": "Si busca un abogado de asilo", "law_asy_rule": "USCIS dice que debe solicitar asilo dentro de un año desde su última llegada a Estados Unidos, salvo que demuestre circunstancias cambiadas o extraordinarias y que presentó la solicitud en un tiempo razonable después de ellas.",
 "law_asy_who": "Si usted lo solicita por su cuenta (asilo afirmativo), un oficial de asilo de USCIS le entrevista. Si está en proceso de deportación (asilo defensivo), decide un juez de inmigración.",
 "law_asy_free": "Para ayuda gratuita con un caso de asilo, pruebe la lista pro bono del Departamento de Justicia para su corte de inmigración y el directorio de organizaciones sin fines de lucro.",
 "law_check_h": "Verifique a un abogado antes de pagar",
 "law_check_1": "Verifique la licencia con el colegio de abogados del estado donde tiene licencia. Nueva York: búsqueda oficial de abogados.",
 "law_check_2": "Revise la lista del Departamento de Justicia de profesionales de inmigración sancionados actualmente.",
 "src": "Fuente", "sources": "Fuentes",
 "ny_city": "Nueva York", "li": "Long Island",
},
"ru": {
 "home": "Smart Lawyer Navigator", "guides": "Справочник", "more": "Другие разделы", "open_app": "Открыть Smart Lawyer Navigator",
 "updated": "Страница обновлена {d}.", "langs": "Другие языки",
 "free-legal-help": ("Бесплатная юридическая помощь в каждом штате США",
   "Сайты и программы бесплатной юридической помощи во всех 50 штатах и округе Колумбия, бесплатные ответы юристов онлайн и бесплатная иммиграционная помощь, со ссылками на официальные источники."),
 "free-immigration-legal-help": ("Бесплатная иммиграционная юридическая помощь в США",
   "Где иммигранту получить бесплатную или недорогую юридическую помощь: каталоги некоммерческих организаций, список бесплатных юристов Минюста для иммиграционного суда, помощь в штате и официальные сайты."),
 "contact-congress-immigration-case": ("Как попросить конгрессмена помочь с задержкой дела в USCIS",
   "Как обратиться к своему члену Палаты представителей или сенатору, если дело в USCIS (разрешение на работу, грин-карта, гражданство) стоит: к кому писать, какие бумаги приложить, образец письма."),
 "immigration-lawyers": ("Иммиграционные адвокаты и адвокаты по убежищу: как найти и проверить",
   "Кто может представлять вас по иммиграционным делам, иммиграционные адвокаты Нью-Йорка по официальным данным, бесплатная помощь по убежищу, правило одного года и как проверить адвоката."),
 "nat_h": "Бесплатная помощь по всей стране", "states_h": "Бесплатная юридическая помощь по штатам", "state_lsc": "Программы, которые финансирует Legal Services Corporation:",
 "aba_no": "ABA Free Legal Answers не работает в штатах: {s}.", "jump": "Перейти к своему штату:",
 "imm_intro": "Бесплатную или недорогую иммиграционную помощь дают в основном некоммерческие организации и юристы-волонтёры (pro bono). Эти каталоги их собирают. Каждая организация сама решает, какие дела берёт, поэтому обращайтесь в несколько.",
 "imm_dir_h": "Бесплатная или недорогая иммиграционная помощь рядом с вами", "imm_court_h": "Бесплатные юристы для иммиграционного суда",
 "imm_court_p": "Министерство юстиции ведёт список организаций и юристов, которые бесплатно помогают в иммиграционном суде. Список разбит по судам.",
 "imm_state_h": "Бесплатная юридическая помощь в вашем штате", "imm_state_p": "В каждом штате есть сайт бесплатной юридической помощи. Многие такие программы помогают и с некоторыми иммиграционными вопросами.",
 "imm_scam_h": "Кто имеет право помогать, а кто нет",
 "imm_scam_p": "USCIS пишет, что давать юридические советы по иммиграции и представлять вас могут только адвокаты и представители, аккредитованные Министерством юстиции. «Нотариусы» (notarios, notary public) и иммиграционные консультанты не могут.",
 "imm_scam_link": "USCIS: как не попасть к мошенникам",
 "cg_lead": "Если ваше дело в USCIS (разрешение на работу, грин-карта, гражданство или другая форма) идёт намного дольше обычного, ваш конгрессмен может бесплатно запросить о нём ведомство.",
 "cg_tool": "Найти своего конгрессмена и сенаторов по ZIP и составить письмо на вашем языке",
 "cg_find_h": "1. Найдите, кто вас представляет", "cg_house": "Найти члена Палаты представителей (house.gov)", "cg_senate": "Связаться с сенаторами (senate.gov)",
 "cg_papers_h": "2. Какие бумаги приложить (только копии, никогда не оригиналы)", "cg_letter_h": "3. Образец письма (отправляйте на английском)",
 "cg_rules_h": "4. Перед отправкой",
 "law_intro": "Иммиграционное право федеральное. Иммиграционные суды принимают адвоката с действующей лицензией коллегии высшего суда любого штата США, поэтому ваш иммиграционный адвокат не обязан иметь лицензию именно в вашем штате.",
 "law_who_h": "Кто может вас представлять", "law_who_p": "В иммиграционном суде вас может представлять адвокат с действующей лицензией одного из штатов или представитель, аккредитованный Министерством юстиции и работающий в признанной организации.", "law_other": "Справочные страницы других городов",
 "law_ny_h": "Иммиграционные адвокаты в Нью-Йорке (официальные данные реестра)",
 "law_ny_p": "На этих страницах адвокаты, зарегистрированные в штате Нью-Йорк, у которых название фирмы указывает на иммиграционные дела, со статусом регистрации из официальных данных. На страницах других городов написано, как проверить лицензию там.",
 "law_app": "Иммиграционные адвокаты с отзывами в Google и проверенной лицензией",
 "law_asy_h": "Если нужен адвокат по убежищу", "law_asy_rule": "USCIS пишет, что подать на убежище нужно в течение одного года после последнего въезда в США, если только вы не докажете изменившиеся или чрезвычайные обстоятельства и то, что подали в разумный срок после них.",
 "law_asy_who": "Если вы подаёте сами (affirmative asylum), с вами проводит интервью офицер USCIS. Если вы в процессе депортации (defensive asylum), решение принимает иммиграционный судья.",
 "law_asy_free": "За бесплатной помощью по делу об убежище обратитесь к списку бесплатных юристов Минюста для вашего иммиграционного суда и к каталогу некоммерческих организаций.",
 "law_check_h": "Проверьте адвоката, прежде чем платить",
 "law_check_1": "Проверьте лицензию в коллегии адвокатов штата, где адвокат получил лицензию. Нью-Йорк: официальный поиск адвокатов.",
 "law_check_2": "Посмотрите список Минюста иммиграционных юристов, к которым сейчас применены дисциплинарные меры.",
 "src": "Источник", "sources": "Источники",
 "ny_city": "Нью-Йорк", "li": "Лонг-Айленд",
},
}


import sys as _sys, os as _os
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "tools"))
import site_disclaimer as _disc   # site-wide disclaimer at the bottom of every page

def ext(url, label):
    return f'<a href="{e(url)}" rel="noopener">{e(label)}</a>'


def rel(slug):
    return f"../{slug}/"


def shell(lang, slug, body, today, faq=None):
    title, desc = T[lang][slug]
    url = f"{BASE}{lang}/{slug}/"
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{l}/{slug}/">\n' for l in GLANGS) + \
        f'<link rel="alternate" hreflang="x-default" href="{BASE}en/{slug}/">'
    ld = [{"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": desc, "url": url,
           "inLanguage": lang, "dateModified": today,
           "isPartOf": {"@type": "WebSite", "name": "Smart Lawyer Navigator", "url": BASE},
           "publisher": {"@type": "Organization", "name": "Smart Lawyer Navigator", "url": BASE}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Smart Lawyer Navigator", "item": BASE + "demo/"},
              {"@type": "ListItem", "position": 2, "name": T[lang]["guides"], "item": f"{BASE}{lang}/"},
              {"@type": "ListItem", "position": 3, "name": title, "item": url}]}]
    more = "".join(f'<li><a href="{rel(s)}">{e(T[lang][s][0])}</a></li>' for s in SLUGS if s != slug)
    langs = " · ".join(f'<a href="../../{l}/{slug}/" hreflang="{l}">{n}</a>' for l, n in
                      (("en", "English"), ("es", "Español"), ("ru", "Русский")) if l != lang)
    ldj = json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c")
    return f'''<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} | Smart Lawyer Navigator</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
{alts}
<script type="application/ld+json">{ldj}</script>
<style>body{{font:17px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:760px;margin:0 auto;padding:16px;color:#1b1f24;background:#fff}}
h1{{font-size:1.9rem;line-height:1.2;margin:.4em 0}}h2{{font-size:1.3rem;margin:1.6em 0 .4em}}h3{{font-size:1.08rem;margin:1.2em 0 .2em}}a{{color:#0b57d0}}
.cta{{display:inline-block;background:#c9a24a;color:#1a1408;font-weight:700;padding:14px 20px;border-radius:12px;text-decoration:none;margin:8px 0}}
ul,ol{{padding-left:1.2em}}li{{margin:.4em 0}}.note{{background:#fff7e6;border:1px solid #f0d9a8;border-radius:10px;padding:10px 12px;font-size:.95rem;font-weight:600}}
.muted{{color:#5b6470;font-size:.9rem}}pre{{white-space:pre-wrap;background:#f5f6f8;border-radius:10px;padding:12px;font:15px/1.5 ui-monospace,Menlo,Consolas,monospace}}
.st{{border-top:1px solid #e3e6ea;padding:.2em 0 .6em}}</style>
</head><body>
<nav class="muted"><a href="../../demo/">Smart Lawyer Navigator</a> › <a href="../">{e(T[lang]["guides"])}</a></nav>
<h1>{e(title)}</h1>
<p class="note">{e(NOT_ADVICE[lang])}</p>
{body}
<p><a class="cta" href="../../demo/">{e(T[lang]["open_app"])}</a></p>
<h2>{e(T[lang]["more"])}</h2><ul>{more}</ul>
<p class="muted">{e(T[lang]["updated"].format(d=today))} {e(T[lang]["langs"])}: {langs}</p>
<p class="muted">{e(NOT_ADVICE[lang])}</p>
<script src="/stats/count.js" defer></script>
</body></html>
'''



_shell_raw = shell
def shell(*a, **k):
    return _disc.add_to(_shell_raw(*a, **k), a[0] if a else k.get("lang"))

def st_name(D, code, lang):
    for s in D["states"]:
        if s["code"] == code:
            return s["name"].get(lang) or s["name"]["en"]
    return code


def page_free(D, lang, today):
    X, L, F = T[lang], D["text"][lang], D["free_links"]
    codes = sorted(D["free_states"], key=lambda c: st_name(D, c, lang))
    no_aba = ", ".join(st_name(D, c, lang) for c in sorted(D["aba_no"], key=lambda c: st_name(D, c, lang)))
    sub = " ".join(x for x in L["free_sub"].replace(". ", ".\n").split("\n") if "{date}" not in x)
    b = f'<p>{e(sub)}</p><p>{e(L["fs_income"])}</p>'
    b += f'<h2>{e(X["nat_h"])}</h2><ul>'
    b += f'<li>{ext(F["aba"], L["fs_aba"])}. {e(L["fs_aba_sub"])} {e(X["aba_no"].format(s=no_aba))}</li>'
    b += f'<li>{ext(F["lsc"], L["fs_lsc_find"])} (Legal Services Corporation)</li>'
    b += f'<li>{ext(F["imm"], L["fs_imm"])}</li><li>{ext(F["eoir"], L["det_probono"])}</li></ul>'
    b += f'<p class="muted">{e(X["jump"])} ' + " · ".join(f'<a href="#{c}">{e(st_name(D, c, lang))}</a>' for c in codes) + "</p>"
    b += f'<h2>{e(X["states_h"])}</h2>'
    for c in codes:
        s = D["free_states"][c]
        b += f'<div class="st" id="{c}"><h3>{e(st_name(D, c, lang))}</h3><p>{ext(s["url"], s["name"])} · {e(s["by"])}'
        if s.get("phone"):
            b += f' · <a href="tel:{e(s["phone"].replace("-", ""))}">{e(s["phone"])}</a>'
        b += "</p>"
        if s.get("lsc"):
            b += f'<p class="muted">{e(X["state_lsc"])} {e("; ".join(s["lsc"]))}</p>'
        b += "</div>"
    b += f'<p class="muted">{e(L["free_note"])}</p><p class="muted">{e(L["fs_injury"])}</p><p class="muted">{e(L["free_criminal"])}</p>'
    b += f'<p class="muted">{e(L["fs_src"].format(date=D["free_checked"]))} {ext(F["lscList"], "lsc.gov/lsc-programs")}</p>'
    return b


def page_imm(D, lang, today):
    X, L, F = T[lang], D["text"][lang], D["free_links"]
    b = f'<p>{e(X["imm_intro"])}</p>'
    b += f'<h2>{e(X["imm_dir_h"])}</h2><p>{ext(F["imm"], L["fs_imm"])} (ImmigrationLawHelp.org)</p>'
    b += f'<h2>{e(X["imm_court_h"])}</h2><p>{e(X["imm_court_p"])} {ext(F["eoir"], L["det_probono"])}</p>'
    b += f'<h2>{e(X["imm_state_h"])}</h2><p>{e(X["imm_state_p"])} <a href="{rel("free-legal-help")}">{e(T[lang]["free-legal-help"][0])}</a></p>'
    b += f'<h2>{e(X["imm_scam_h"])}</h2><p>{e(X["imm_scam_p"])} {ext(SRC["scams"], X["imm_scam_link"])}</p>'
    b += f'<h2>{e(L["imm_title"])}</h2><ul><li>{ext(SRC["uscis_status"], L["imm_uscis"])}</li><li>{ext(SRC["court_case"], L["imm_court_case"])}</li>'
    b += f'<li>{ext(SRC["eoir"], L["imm_court_site"])}</li></ul><p class="muted">{e(L["imm_note"])}</p>'
    b += f'<h2>{e(T[lang]["contact-congress-immigration-case"][0])}</h2><p>{e(X["cg_lead"])} <a href="{rel("contact-congress-immigration-case")}">{e(T[lang]["contact-congress-immigration-case"][0])}</a></p>'
    b += f'<p class="muted">{e(L["free_note"])}</p>'
    return b


def letter(D):
    L = D["text"]["en"]
    ag = L["cg_agency"]["uscis"]
    parts = [L["cg_t_dear"], L["cg_t_open"].replace("{agency}", ag), L["cg_t_nums"], L["cg_issue"]["uscis"],
             L["cg_desc_blank"], L["cg_t_ask"].replace("{agency}", ag), L["cg_t_thanks"], L["cg_t_sign"]]
    return "\n\n".join(parts)


def page_cg(D, lang, today):
    X, L = T[lang], D["text"][lang]
    b = f'<p>{e(X["cg_lead"])}</p><p>{e(L["cg_intro"])}</p>'
    b += f'<p><a href="../../demo/#congress">{e(X["cg_tool"])}</a></p>'
    b += f'<h2>{e(X["cg_find_h"])}</h2><ul><li>{ext(SRC["find_rep"], X["cg_house"])}</li><li>{ext(SRC["senators"], X["cg_senate"])}</li></ul>'
    b += f'<p>{e(L["cg_form_tip"])}</p><p>{e(L["cg_one"])}</p>'
    b += f'<h2>{e(X["cg_papers_h"])}</h2><ul>' + "".join(f"<li>{e(x)}</li>" for x in L["cg_docs"]["common"]) + "</ul>"
    for k in ["ead", "gc", "n400", "uscis", "visa"]:
        b += f'<h3>{e(L["cg_types"][k])}</h3><ul>' + "".join(f"<li>{e(x)}</li>" for x in L["cg_docs"][k]) + "</ul>"
    b += f'<h2>{e(X["cg_letter_h"])}</h2><pre>{e(letter(D))}</pre>'
    b += f'<h2>{e(X["cg_rules_h"])}</h2><ol>' + "".join(f"<li>{e(x)}</li>" for x in L["cg_rules"]) + "</ol>"
    b += f'<h2>{e(L["imm_title"])}</h2><p>{ext(SRC["uscis_status"], L["imm_uscis"])}</p><p class="muted">{e(L["imm_note"])}</p>'
    b += f'<p class="muted">{e(L["cg_src"].replace("{date}", D["congress_checked"] or ""))}</p>'
    return b


def imm_pages(lang):
    """Existing city pages for immigration lawyers, from seo/metros (only folders that exist)."""
    out = []
    for m in ["new-york", "long-island", "miami", "los-angeles", "seattle"]:
        fp = os.path.join(SEO, "metros", m, "facts.json")
        if not os.path.exists(fp):
            continue
        f = json.load(open(fp, encoding="utf-8"))
        for a, v in f["areas"].items():
            if os.path.isdir(os.path.join(ROOT, lang, m, a, "immigration-lawyer")):
                st = {"new-york": "NY", "long-island": "NY", "miami": "FL", "los-angeles": "CA", "seattle": "WA"}[m]
                out.append((m, f.get("data") == "ny", f"../{m}/{a}/immigration-lawyer/", f'{v["name"].get(lang) or v["name"]["en"]}, {st}'))
    return out


def page_law(D, lang, today):
    X, L, F = T[lang], D["text"][lang], D["free_links"]
    pages = imm_pages(lang)
    b = f'<p>{e(X["law_intro"])} <span class="muted">{X["src"]}: {ext(SRC["who_rep"], "justice.gov/eoir")}</span></p>'
    b += f'<h2>{e(X["law_who_h"])}</h2><p>{e(X["law_who_p"])}</p>'
    b += f'<h2>{e(X["law_ny_h"])}</h2><p>{e(X["law_ny_p"])}</p><ul>'
    b += "".join(f'<li><a href="{h}">{e(n)}</a></li>' for m, ny, h, n in pages if ny) + "</ul>"
    other = [(h, n) for m, ny, h, n in pages if not ny]
    if other:
        b += f'<h3>{e(X["law_other"])}</h3><ul>' + "".join(f'<li><a href="{h}">{e(n)}</a></li>' for h, n in other) + "</ul>"
    b += f'<p><a href="../../demo/">{e(X["law_app"])}</a></p>'
    b += f'<h2>{e(X["law_asy_h"])}</h2><p>{e(X["law_asy_rule"])} <span class="muted">{X["src"]}: {ext(SRC["asylum"], "uscis.gov")}</span></p>'
    b += f'<p>{e(X["law_asy_who"])}</p><p>{e(X["law_asy_free"])}</p>'
    b += f'<ul><li>{ext(F["eoir"], L["det_probono"])}</li><li>{ext(F["imm"], L["fs_imm"])}</li></ul>'
    b += f'<p class="muted">{e(L["imm_fee_note"])}</p><ul><li>{ext(SRC["fee_uscis"], L["imm_fee_uscis"])}</li><li>{ext(SRC["fee_court"], L["imm_fee_court"])}</li></ul>'
    b += f'<h2>{e(X["law_check_h"])}</h2><ul><li>{e(X["law_check_1"])} {ext(SRC["ny_search"], "iapps.courts.state.ny.us")}</li>'
    b += f'<li>{e(X["law_check_2"])} {ext(SRC["disciplined"], "justice.gov/eoir")}</li>'
    b += f'<li>{e(X["imm_scam_p"])} {ext(SRC["scams"], X["imm_scam_link"])}</li></ul>'
    return b


BUILD = {"free-legal-help": page_free, "free-immigration-legal-help": page_imm,
         "contact-congress-immigration-case": page_cg, "immigration-lawyers": page_law}


def links_block(lang):
    """List of guide links for the /<lang>/ cities page (empty for languages without guides)."""
    if lang not in GLANGS:
        return ""
    return f'<h2>{e(T[lang]["guides"])}</h2><ul>' + "".join(
        f'<li><a href="{s}/"><b>{e(T[lang][s][0])}</b></a><br><span class="muted">{e(T[lang][s][1])}</span></li>' for s in SLUGS) + "</ul>"


def llms_txt(today):
    lines = ["# Smart Lawyer Navigator", "",
             "> Free US guide for immigrants and anyone who needs a lawyer: find and check a lawyer (license status from official state registries), "
             "free legal aid in every state, free immigration help, help from your member of Congress with a stuck USCIS case, and plain-language immigration news. "
             "Not a law firm; does not give legal advice. Languages: English, Spanish, Russian, Chinese and 10 more in the app.", "",
             "## Guides"]
    for s in SLUGS:
        lines.append(f"- [{T['en'][s][0]}]({BASE}en/{s}/): {T['en'][s][1]}")
    lines += ["", "## Lawyers by city", f"- [Lawyers by city and type of case]({BASE}en/): New York (official registry data), Long Island, Miami, Los Angeles, Seattle",
              "", "## News", f"- [Immigration news]({BASE}en/immigration-news/): official changes with links to the source", "",
              "## App", f"- [Smart Lawyer Navigator]({BASE}demo/): interactive app in 14 languages", "", f"Updated {today}.", ""]
    return "\n".join(lines)


def build_guides(today=None, written=None):
    today = today or date.today().isoformat()
    D = json.load(open(os.path.join(SEO, "guide_data.json"), encoding="utf-8"))
    out = []
    for lang in GLANGS:
        for s in SLUGS:
            p = f"{lang}/{s}/"
            os.makedirs(os.path.join(ROOT, p), exist_ok=True)
            open(os.path.join(ROOT, p, "index.html"), "w", encoding="utf-8").write(shell(lang, s, BUILD[s](D, lang, today), today))
            out.append(p)
    open(os.path.join(ROOT, "llms.txt"), "w", encoding="utf-8").write(llms_txt(today))
    if written is not None:
        written += out
    return out


if __name__ == "__main__":
    print(len(build_guides()), "guide pages")
