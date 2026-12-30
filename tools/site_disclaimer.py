"""Site-wide disclaimer shown at the very bottom of every page (owner's English text, 2026-12-27).

Used by the app (app/i18n-delay.js keys gd_t/gd_1/gd_2), seo/build.py, seo/guides.py and news/build_news.py.
"""
import html

DISC = {
"en": ("Disclaimer",
 "Our platform provides direct links to official government websites and publicly available resources for informational purposes and user convenience. All government services and personal accounts are accessed directly through the respective official government websites.",
 "Smart Lawyer Navigator is an independent, privately operated website. It is not a government website and is not affiliated with, associated with, endorsed by, or sponsored by any U.S. government agency."),
"ru": ("Дисклеймер",
 "Наша платформа даёт прямые ссылки на официальные государственные сайты и общедоступные ресурсы в информационных целях и для удобства пользователей. Все государственные услуги и личные аккаунты открываются напрямую на соответствующих официальных государственных сайтах.",
 "Smart Lawyer Navigator — независимый частный сайт. Это не государственный сайт, и он не связан ни с одним государственным органом США, не одобрен и не спонсируется им."),
"es": ("Aviso legal",
 "Nuestra plataforma ofrece enlaces directos a sitios web oficiales del gobierno y a recursos públicos con fines informativos y para comodidad del usuario. Todos los servicios del gobierno y las cuentas personales se usan directamente en los sitios web oficiales del gobierno correspondientes.",
 "Smart Lawyer Navigator es un sitio web independiente y de operación privada. No es un sitio web del gobierno y no está afiliado, asociado, respaldado ni patrocinado por ninguna agencia del gobierno de EE. UU."),
"zh": ("免责声明",
 "我们的平台提供指向政府官方网站和公开资源的直接链接，仅供参考并方便用户使用。所有政府服务和个人账户均直接通过相应的政府官方网站访问。",
 "Smart Lawyer Navigator 是一个独立的私营网站。它不是政府网站，与任何美国政府机构均无隶属或关联关系，也未获得其认可或赞助。"),
"ar": ("إخلاء مسؤولية",
 "توفّر منصتنا روابط مباشرة إلى المواقع الحكومية الرسمية والموارد المتاحة للعامة لأغراض إعلامية ولتسهيل الأمر على المستخدمين. يتم الوصول إلى جميع الخدمات الحكومية والحسابات الشخصية مباشرة عبر المواقع الحكومية الرسمية المعنية.",
 "Smart Lawyer Navigator موقع مستقل يُدار بشكل خاص. وهو ليس موقعًا حكوميًا، ولا يتبع أي جهة حكومية أمريكية ولا يرتبط بها، ولا تعتمده أو ترعاه أي جهة منها."),
"hi": ("अस्वीकरण",
 "हमारा प्लेटफ़ॉर्म जानकारी के लिए और उपयोगकर्ताओं की सुविधा के लिए आधिकारिक सरकारी वेबसाइटों और सार्वजनिक संसाधनों के सीधे लिंक देता है। सभी सरकारी सेवाएँ और निजी खाते सीधे संबंधित आधिकारिक सरकारी वेबसाइटों पर ही खोले जाते हैं।",
 "Smart Lawyer Navigator एक स्वतंत्र, निजी रूप से चलाई जाने वाली वेबसाइट है। यह सरकारी वेबसाइट नहीं है और किसी भी अमेरिकी सरकारी एजेंसी से संबद्ध, जुड़ी हुई, उसके द्वारा समर्थित या प्रायोजित नहीं है।"),
"pl": ("Zastrzeżenie",
 "Nasza platforma podaje bezpośrednie linki do oficjalnych stron rządowych i publicznie dostępnych zasobów w celach informacyjnych i dla wygody użytkowników. Wszystkie usługi rządowe i konta osobiste otwiera się bezpośrednio na odpowiednich oficjalnych stronach rządowych.",
 "Smart Lawyer Navigator to niezależna, prywatnie prowadzona strona. Nie jest stroną rządową i nie jest powiązana z żadną agencją rządu USA, nie jest przez nią popierana ani sponsorowana."),
"tl": ("Paalala",
 "Nagbibigay ang aming plataporma ng direktang link sa mga opisyal na website ng gobyerno at sa mga pampublikong mapagkukunan para sa impormasyon at kaginhawaan ng mga user. Lahat ng serbisyo ng gobyerno at personal na account ay direktang binubuksan sa kani-kanilang opisyal na website ng gobyerno.",
 "Ang Smart Lawyer Navigator ay isang independiyente at pribadong pinapatakbong website. Hindi ito website ng gobyerno at hindi ito kaanib, kaugnay, inendorso o inisponsoran ng anumang ahensya ng gobyerno ng U.S."),
"vi": ("Tuyên bố miễn trừ",
 "Nền tảng của chúng tôi cung cấp đường dẫn trực tiếp tới các trang web chính thức của chính phủ và các nguồn thông tin công khai, nhằm mục đích cung cấp thông tin và giúp người dùng thuận tiện. Mọi dịch vụ của chính phủ và tài khoản cá nhân đều được truy cập trực tiếp trên trang web chính thức tương ứng của chính phủ.",
 "Smart Lawyer Navigator là một trang web độc lập do tư nhân điều hành. Đây không phải là trang web của chính phủ và không trực thuộc, liên kết, được bảo trợ hay tài trợ bởi bất kỳ cơ quan nào của chính phủ Hoa Kỳ."),
"ko": ("면책 고지",
 "저희 플랫폼은 정보 제공과 사용자 편의를 위해 공식 정부 웹사이트와 공개 자료로 바로 가는 링크를 제공합니다. 모든 정부 서비스와 개인 계정은 해당 공식 정부 웹사이트에서 직접 이용합니다.",
 "Smart Lawyer Navigator는 민간이 운영하는 독립 웹사이트입니다. 정부 웹사이트가 아니며, 어떤 미국 정부 기관과도 제휴·연관되어 있지 않고 승인이나 후원을 받지 않습니다."),
"ht": ("Avètisman",
 "Platfòm nou an bay lyen dirèk sou sit ofisyèl gouvènman an ak resous piblik yo pou enfòmasyon epi pou fasilite moun k ap itilize l yo. Tout sèvis gouvènman ak kont pèsonèl yo louvri dirèkteman sou sit ofisyèl gouvènman ki konsène yo.",
 "Smart Lawyer Navigator se yon sit endepandan, se prive ki jere l. Se pa yon sit gouvènman, e li pa afilye, pa asosye, pa apwouve ni pa patwone pa okenn ajans gouvènman ameriken."),
"uk": ("Застереження",
 "Наша платформа дає прямі посилання на офіційні державні сайти та загальнодоступні ресурси з інформаційною метою і для зручності користувачів. Усі державні послуги та особисті акаунти відкриваються безпосередньо на відповідних офіційних державних сайтах.",
 "Smart Lawyer Navigator — незалежний приватний сайт. Це не державний сайт, і він не пов’язаний з жодним державним органом США, не схвалений і не спонсорований ним."),
"pt": ("Aviso legal",
 "Nossa plataforma oferece links diretos para sites oficiais do governo e recursos públicos, para fins informativos e para a conveniência do usuário. Todos os serviços do governo e contas pessoais são acessados diretamente nos respectivos sites oficiais do governo.",
 "O Smart Lawyer Navigator é um site independente, operado de forma privada. Não é um site do governo e não é afiliado, associado, endossado nem patrocinado por nenhuma agência do governo dos EUA."),
"bn": ("দায়মুক্তি",
 "আমাদের প্ল্যাটফর্ম তথ্যের জন্য এবং ব্যবহারকারীদের সুবিধার জন্য সরকারি অফিসিয়াল ওয়েবসাইট ও সর্বসাধারণের জন্য উন্মুক্ত উৎসের সরাসরি লিংক দেয়। সব সরকারি সেবা ও ব্যক্তিগত অ্যাকাউন্ট সংশ্লিষ্ট সরকারি অফিসিয়াল ওয়েবসাইটেই সরাসরি খোলা হয়।",
 "Smart Lawyer Navigator একটি স্বাধীন, বেসরকারিভাবে পরিচালিত ওয়েবসাইট। এটি কোনো সরকারি ওয়েবসাইট নয় এবং কোনো মার্কিন সরকারি সংস্থার সঙ্গে যুক্ত, সংশ্লিষ্ট, অনুমোদিত বা পৃষ্ঠপোষকতাপ্রাপ্ত নয়।"),
}
MARK = 'id="site-disclaimer"'

def disc_html(lang):
    t, a, b = DISC.get(lang, DISC["en"])
    return (f'<div {MARK} style="margin:28px 0 0;padding-top:14px;border-top:1px solid #ddd;color:#5b6470;font-size:.85rem">'
            f'<p><b>{html.escape(t)}</b></p><p>{html.escape(a)}</p><p>{html.escape(b)}</p></div>\n')

def add_to(page_html, lang):
    """Insert the disclaimer right before the stats script (end of the page); idempotent."""
    if MARK in page_html: return page_html
    key = '<script src="/stats/count.js"'
    i = page_html.rfind(key)
    if i < 0: i = page_html.rfind('</body>')
    if i < 0: return page_html
    return page_html[:i] + disc_html(lang) + page_html[i:]
