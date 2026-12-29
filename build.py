"""Builds the static site from src/ into the repo root.

python3 build.py          -> draft build (draft banner, notes, noindex)
python3 build.py --live   -> production build
"""
import json, os, re, shutil, sys, urllib.parse
from html import escape as esc

LIVE = '--live' in sys.argv
ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'src')
SITE = 'https://tomizs.com'
META_PIXEL_ID = '1639309097614341'
META_PIXEL = f'''<!-- Meta Pixel Code -->
<script>
!function(f,b,e,v,n,t,s)
{{if(f.fbq)return;n=f.fbq=function(){{n.callMethod?
n.callMethod.apply(n,arguments):n.queue.push(arguments)}};
if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
n.queue=[];t=b.createElement(e);t.async=!0;
t.src=v;s=b.getElementsByTagName(e)[0];
s.parentNode.insertBefore(t,s)}}(window, document,'script',
'https://connect.facebook.net/en_US/fbevents.js');
fbq('init', '{META_PIXEL_ID}');
fbq('track', 'PageView');
</script>
<noscript><img height="1" width="1" style="display:none"
src="https://www.facebook.com/tr?id={META_PIXEL_ID}&ev=PageView&noscript=1"
/></noscript>
<!-- End Meta Pixel Code -->
'''
WEBHOOK = os.environ.get('TOMIZ_WEBHOOK', open(os.path.join(SRC, 'webhook.txt')).read().strip() if os.path.exists(os.path.join(SRC, 'webhook.txt')) else '')

read = lambda p: open(os.path.join(SRC, p), encoding='utf-8').read()
ARTICLES = json.loads(read('articles.json'))
ARTICLES_EN = json.loads(read('en/articles.json'))
STORE = json.loads(read('store/store.json'))
DELIVERY_ON = STORE.get('delivery') or STORE['published'] or not LIVE  # only the hidden after-payment page (/store/thanks/) and its data
STORE_ON = STORE['published'] or not LIVE  # the store (and its links in the menu and footer) stays out of a live build until published

# page name -> (url path, title, description, nav key)
PAGES = {
    'home': ('/', 'TomiZ · AI שעובד בשבילך, לא להפך', 'ליווי אישי וכלי AI מעשיים לבעלי עסקים, עצמאים ומומחים: סוכנים, דשבורדים ואוטומציות שחוסכים עבודה שחורה, והפיכת הידע שלך לסדנה, קורס או הרצאה. ולארגונים: הטמעת AI והעברת ידע.', ''),
    'orgs': ('/orgs/', 'לארגונים · TomiZ', 'Unboxing, Train-the-Trainer, מיפוי פערי מיומנויות והטמעת AI לצוותי L&D ומשאבי אנוש.', 'orgs'),
    'experts': ('/experts/', 'לבעלי עסקים ומומחים · TomiZ', 'סוכני AI, דשבורדים ואוטומציות לעסק, וליווי שהופך את הידע שלך לסדנה, קורס או הרצאה.', 'experts'),
    'talks': ('/talks/', 'הרצאות · TomiZ', 'למידה שמחזיקה מים: הרצאה לכנסים, ימי עיון, צוותי הדרכה ומשאבי אנוש.', 'talks'),
    'about': ('/about/', 'אודות · TomiZ', 'שקד וולוז\'ינסקי לנס, מומחית LXD ו-AI, מנחת סדנאות ומרצה, מייסדת TomiZ.', 'about'),
    'blog': ('/blog/', 'משתמשים בבינה בתבונה · TomiZ', 'טיפים קצרים על AI, העברת ידע והדרכה, שאפשר ליישם כבר מחר בבוקר.', 'blog'),
    'ai-dictionary': ('/ai-dictionary/', 'מילון AI למומחים · TomiZ', '8 מונחים שכל מומחה ואיש מקצוע צריך להכיר, ואיך משתמשים בכל אחד כבר מחר בבוקר. מדריך חינמי.', ''),
    'privacy': ('/privacy/', 'מדיניות פרטיות · TomiZ', 'מדיניות הפרטיות של האתר tomizs.com.', ''),
    'accessibility': ('/accessibility/', 'הצהרת נגישות · TomiZ', 'הצהרת הנגישות של האתר tomizs.com.', ''),
}

EN_PAGES = {
    'home': ('/en/', 'TomiZ · AI that works for you, not the other way around', 'Practical AI adoption, workshops and training programs that turn expert knowledge into learning people actually apply. For organizations, L&D teams and experts.', ''),
    'orgs': ('/en/orgs/', 'For organizations · TomiZ', 'Unboxing, Train-the-Trainer, skills-gap analysis and AI adoption for L&D, HR and Customer Education teams.', 'orgs'),
    'experts': ('/en/experts/', 'For experts · TomiZ', 'Your knowledge can become a product: a workshop, course, digital product or any other format.', 'experts'),
    'talks': ('/en/talks/', 'Talks & workshops · TomiZ', 'Talks and workshops on learning, knowledge transfer and AI at work, for conferences, seminars and teams.', 'talks'),
    'about': ('/en/about/', 'About · TomiZ', 'Shaked Volozinski Lanes, LXD and AI specialist, workshop facilitator and speaker, founder of TomiZ.', 'about'),
    'blog': ('/en/blog/', 'Using AI wisely · TomiZ', 'Short tips on AI, knowledge transfer and training that you can apply tomorrow morning.', 'blog'),
    'privacy': ('/en/privacy/', 'Privacy policy · TomiZ', 'The privacy policy of tomizs.com.', ''),
    'accessibility': ('/en/accessibility/', 'Accessibility statement · TomiZ', 'The accessibility statement of tomizs.com.', ''),
}

def links(html, lang='he'):
    pages = EN_PAGES if lang == 'en' else PAGES
    pre = '/en' if lang == 'en' else ''
    html = re.sub(r'href="#a-([\w-]+)"', rf'href="{pre}/blog/\1/"', html)
    html = html.replace('href="#home"', f'href="{pre}/"')
    for name, (path, *_) in pages.items():
        html = html.replace(f'href="#{name}"', f'href="{path}"')
    return html

def other(path):
    """The same page in the other language (falls back to that language's home)."""
    if path.startswith('/en/'):
        he = path[3:]
        return he if he in [p for p, *_ in PAGES.values()] or he.startswith('/blog/') else '/'
    en = '/en' + path
    return en if en in [p for p, *_ in EN_PAGES.values()] or path.startswith('/blog/') else '/en/'

def strip_draft(html):
    if not LIVE:
        return html
    # drop elements marked draft-only (they never nest another draft-only element)
    out = html
    while True:
        m = re.search(r'<(\w+)([^>]*class="[^"]*\bdraft-only\b[^"]*"[^>]*)>', out)
        if not m:
            return out
        tag, start, depth, i = m.group(1), m.start(), 0, m.start()
        pat = re.compile(rf'<{tag}\b|</{tag}>')
        for t in pat.finditer(out, start):
            depth += 1 if not t.group().startswith('</') else -1
            if depth == 0:
                out = out[:start] + out[t.end():]
                break

def card(a, lang='he'):
    pre, go = ('/en', 'Read →') if lang == 'en' else ('', 'לקריאה ←')
    return (f'<a class="card reveal" href="{pre}/blog/{a["id"]}/"><span class="tag">{a["tag"]}</span>'
            f'<h3>{a["title"]}</h3><p>{a["teaser"]}</p><span class="go">{go}</span></a>')

def page(body, title, desc, path, nav, lang='he', image='/assets/og.png', head='', scripts='', noindex=False):
    en = lang == 'en'
    d = 'en/' if en else ''
    alt = other(path)
    header = read(d + 'header.html').replace('{{HE_URL}}', alt).replace('href="#en"', f'href="{alt}"')
    if nav:
        header = header.replace(f'data-nav="{nav}"', f'data-nav="{nav}" aria-current="page"')
    banner = '' if LIVE else f'<div class="draft">{"Draft for review · not live" if en else "טיוטה לעיון · לא באוויר"}</div>\n'
    robots = '' if LIVE and not noindex else '<meta name="robots" content="noindex,nofollow">\n'
    hook = f'<script>window.TOMIZ_WEBHOOK={json.dumps(WEBHOOK)}</script>\n' if WEBHOOK else ''
    pixel = META_PIXEL if LIVE else ''
    # hreflang: both language versions + x-default (Hebrew), only when the page has a real twin
    he_path, en_path = (alt, path) if en else (path, alt)
    twin = alt != ('/' if en else '/en/') or path in ('/', '/en/')
    hreflang = (f'<link rel="alternate" hreflang="he" href="{SITE}{he_path}">\n'
                f'<link rel="alternate" hreflang="en" href="{SITE}{en_path}">\n'
                f'<link rel="alternate" hreflang="x-default" href="{SITE}{he_path}">\n') if twin else ''
    html = f'''<!doctype html>
<html lang="{lang}" dir="{'ltr' if en else 'rtl'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{SITE}{path}">
{hreflang}<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}{image}">
<meta property="og:locale" content="{'en_US' if lang == 'en' else 'he_IL'}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;700;800&display=swap">
<link rel="stylesheet" href="/assets/site.css">
{head}{pixel}</head>
<body id="top">
<a class="skip" href="#main">{"Skip to content" if en else "דילוג לתוכן"}</a>
{banner}{header}
<main id="main" tabindex="-1">
{body}
</main>
{read(d + 'contact.html')}
{read(d + 'footer.html')}
{hook}<script src="/assets/site.js" defer></script>
{scripts}</body>
</html>
'''
    if not STORE_ON:
        html = re.sub(r'\s*<a [^>]*data-store[^>]*>[^<]*</a>( ·)?', '', html)
    return strip_draft(links(html, lang))

def write(path, html):
    out = os.path.join(ROOT, path.strip('/'), 'index.html') if path != '/' else os.path.join(ROOT, 'index.html')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(html)

WAVE = '<svg class="wave" viewBox="0 0 1440 56" preserveAspectRatio="none" aria-hidden="true" style="color:var(--bg)"><path fill="currentColor" d="M0 56V28C240 0 480 0 720 22s480 34 720 6v28z"/></svg>'

for name, (path, title, desc, nav) in PAGES.items():
    body = read(f'pages/{name}.html')
    body = body.replace('<div class="articles" id="home-articles"></div>', '<div class="articles">' + ''.join(card(a) for a in ARTICLES[:3]) + '</div>')
    body = body.replace('<div class="articles" id="all-articles"></div>', '<div class="articles">' + ''.join(card(a) for a in ARTICLES) + '</div>')
    write(path, page(body, title, desc, path, nav, 'he',
                     '/assets/ai-dictionary-cover.jpg' if name == 'ai-dictionary' else '/assets/og.png'))

for name, (path, title, desc, nav) in EN_PAGES.items():
    body = read(f'en/pages/{name}.html')
    body = body.replace('<div class="articles" id="home-articles"></div>', '<div class="articles">' + ''.join(card(a, 'en') for a in ARTICLES_EN[:3]) + '</div>')
    body = body.replace('<div class="articles" id="all-articles"></div>', '<div class="articles">' + ''.join(card(a, 'en') for a in ARTICLES_EN) + '</div>')
    write(path, page(body, title, desc, path, nav, 'en'))

ART = {'he': ('', 'ראשי', 'בינה בתבונה', '→ לכל הטיפים'), 'en': ('/en', 'Home', 'Smart AI', '← All tips')}
for lang, arts in (('he', ARTICLES), ('en', ARTICLES_EN)):
    pre, home, crumb, back = ART[lang]
    for a in arts:
        body = (f'<div class="view"><article class="post"><section class="page-head"><div class="wrap narrow">'
                f'<div class="crumbs"><a href="{pre}/">{home}</a> / <a href="{pre}/blog/">{crumb}</a></div>'
                f'<div class="eyebrow" style="color:var(--pink-soft)">{a["tag"]}</div><h1>{a["title"]}</h1></div>{WAVE}</section>'
                f'<div class="wrap narrow">{a["body"]}<a class="back" href="{pre}/blog/">{back}</a></div></article></div>')
        p = f'{pre}/blog/{a["id"]}/'
        write(p, page(body, f'{a["title"]} · TomiZ', a['teaser'], p, 'blog', lang))

# ---- webinar campaign: standalone landing + thanks pages (no site nav/contact/footer, always noindex, not in the sitemap) ----
# Webinar sign-ups go to the site's lead webhook (source = the webinar name) unless TOMIZ_WEBINAR_WEBHOOK or src/webinar/webhook.txt sets another
WEBINAR_WEBHOOK = os.environ.get('TOMIZ_WEBINAR_WEBHOOK', '') or (read('webinar/webhook.txt').strip() if os.path.exists(os.path.join(SRC, 'webinar/webhook.txt')) else '') or WEBHOOK
WEBINAR = {
    'title': 'תפסיקו לעבוד בשביל ה-AI',
    'start': '20261201T080000Z', 'end': '20261201T090000Z',  # Tue 1.12.2026, 10:00-11:00 Israel time (UTC+2)
    'details': 'וובינר חינם בזום עם שקד וולוז\'ינסקי (TomiZ): ייעול תהליכים בעסק עם AI. הקישור לזום יישלח במייל ב-24.11.2026. בואו עם משימה אחת בעסק שאתם רוצים להשתחרר ממנה.',
    'location': 'Zoom (הקישור יישלח במייל)',
    'ics': '/files/tomiz-webinar-2026-12-01.ics',
}
WEBINAR_PAGES = {
    'landing': ('/webinar/', 'תפסיקו לעבוד בשביל ה-AI · וובינר חינם · TomiZ', 'וובינר חינם בזום, 1.12 ב-10:00: איך גורמים ל-AI לעבוד בשבילכם, לא להפך. מראים הכול על המסך, בזמן אמת ובלי מילים גבוהות.'),
    'thanks': ('/webinar/thanks/', 'נרשמתם! · תפסיקו לעבוד בשביל ה-AI · TomiZ', 'ההרשמה לוובינר התקבלה.'),
}
GCAL = 'https://calendar.google.com/calendar/render?' + urllib.parse.urlencode({
    'action': 'TEMPLATE', 'text': f'{WEBINAR["title"]} · וובינר TomiZ', 'dates': f'{WEBINAR["start"]}/{WEBINAR["end"]}',
    'details': WEBINAR['details'], 'location': WEBINAR['location'], 'ctz': 'Asia/Jerusalem'})

def ics():
    def fold(line):  # RFC 5545: lines of at most 75 octets, continued with CRLF + space
        out, cur = [], b''
        for ch in line:
            c = ch.encode('utf-8')
            if len(cur) + len(c) > (75 if not out else 74):
                out.append(cur); cur = b''
            cur += c
        return b'\r\n '.join(out + [cur]).decode('utf-8')
    esc = lambda t: t.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//TomiZ//Webinar//HE', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
             'BEGIN:VEVENT', 'UID:webinar-2026-12-01@tomizs.com', 'DTSTAMP:20261103T000000Z',
             f'DTSTART:{WEBINAR["start"]}', f'DTEND:{WEBINAR["end"]}',
             f'SUMMARY:{esc(WEBINAR["title"] + " · וובינר TomiZ")}', f'DESCRIPTION:{esc(WEBINAR["details"])}',
             f'LOCATION:{esc(WEBINAR["location"])}', f'URL:{SITE}/webinar/',
             'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:הוובינר של TomiZ מתחיל בעוד 30 דקות', 'TRIGGER:-PT30M', 'END:VALARM',
             'END:VEVENT', 'END:VCALENDAR']
    return '\r\n'.join(fold(l) for l in lines) + '\r\n'

def landing(body, title, desc, path, lang='he', gcal=None, ics_path=None):
    en = lang == 'en'
    banner = '' if LIVE else ('<div class="draft">Draft for review · not live</div>\n' if en else '<div class="draft">טיוטה לעיון · לא באוויר</div>\n')
    hook = f'<script>window.TOMIZ_WEBINAR_WEBHOOK={json.dumps(WEBINAR_WEBHOOK)}</script>\n'
    pixel = META_PIXEL if LIVE else ''
    attrs, locale, skip = ('lang="en" dir="ltr"', 'en_US', 'Skip to content') if en else ('lang="he" dir="rtl"', 'he_IL', 'דילוג לתוכן')
    html = f'''<!doctype html>
<html {attrs}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#1E3E38">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta property="og:locale" content="{locale}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;700;800;900&display=swap">
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/webinar.css">
{pixel}</head>
<body class="wb">
<a class="skip" href="#main">{skip}</a>
{banner}<main id="main" tabindex="-1">
{body}
</main>
{hook}<script src="/assets/webinar.js" defer></script>
</body>
</html>
'''
    return strip_draft(html.replace('{{GCAL}}', (gcal or GCAL).replace('&', '&amp;')).replace('{{ICS}}', ics_path or WEBINAR['ics']))

for name, (path, title, desc) in WEBINAR_PAGES.items():
    write(path, landing(read(f'webinar/{name}.html'), title, desc, path))
open(os.path.join(ROOT, WEBINAR['ics'].strip('/')), 'w', encoding='utf-8', newline='').write(ics())

# ---- English webinar 12.1.2027 (abroad audience): /en/webinar/ + /en/webinar/thanks/, same webhook, source 'EN webinar 12.1' ----
EN_WEBINAR = {
    'title': 'One Real Process. One AI Agent. You Approve Everything.',
    'start': '20270112T080000Z', 'end': '20270112T084500Z',  # Tue 12.1.2027, 10:00-10:45 Israel time (UTC+2) = 12:00 Dubai, 13:30 India, 16:00 Singapore
    'details': 'Free live online webinar with Shaked Volozinski Lanes (TomiZ). The link to join will be emailed to you before the webinar. Bring one process in your business that you would like to hand to AI.',
    'location': 'Online (link sent by email)',
    'ics': '/files/tomiz-webinar-2027-01-12-en.ics',
}
EN_WEBINAR_PAGES = {
    'landing': ('/en/webinar/', 'Free webinar: One Real Process. One AI Agent. You Approve Everything. · TomiZ', 'A free 45-minute live online session, Tue Jan 12, 2027: watch one real business process handed to an AI agent, with a human approving every step.'),
    'thanks': ('/en/webinar/thanks/', "You're in! · One Real Process. One AI Agent. · TomiZ", 'Your webinar registration was received.'),
}
EN_GCAL = 'https://calendar.google.com/calendar/render?' + urllib.parse.urlencode({
    'action': 'TEMPLATE', 'text': f'{EN_WEBINAR["title"]} · TomiZ webinar', 'dates': f'{EN_WEBINAR["start"]}/{EN_WEBINAR["end"]}',
    'details': EN_WEBINAR['details'], 'location': EN_WEBINAR['location']})

def en_ics():
    esc = lambda t: t.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//TomiZ//Webinar//EN', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
             'BEGIN:VEVENT', 'UID:webinar-2027-01-12-en@tomizs.com', 'DTSTAMP:20261224T000000Z',
             f'DTSTART:{EN_WEBINAR["start"]}', f'DTEND:{EN_WEBINAR["end"]}',
             f'SUMMARY:{esc(EN_WEBINAR["title"] + " · TomiZ webinar")}', f'DESCRIPTION:{esc(EN_WEBINAR["details"])}',
             f'LOCATION:{esc(EN_WEBINAR["location"])}', f'URL:{SITE}/en/webinar/',
             'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:The TomiZ webinar starts in 30 minutes', 'TRIGGER:-PT30M', 'END:VALARM',
             'END:VEVENT', 'END:VCALENDAR']
    def fold(line):  # RFC 5545: lines of at most 75 octets
        out, cur = [], ''
        for ch in line:
            if len((cur + ch).encode('utf-8')) > (75 if not out else 74):
                out.append(cur); cur = ''
            cur += ch
        return '\r\n '.join(out + [cur])
    return '\r\n'.join(fold(l) for l in lines) + '\r\n'

for name, (path, title, desc) in EN_WEBINAR_PAGES.items():
    write(path, landing(read(f'en/webinar/{name}.html'), title, desc, path, 'en', EN_GCAL, EN_WEBINAR['ics']))
open(os.path.join(ROOT, EN_WEBINAR['ics'].strip('/')), 'w', encoding='utf-8', newline='').write(en_ics())

# ---- TomiZ Club: sales page, thanks page and the members area (own sub-brand, always noindex, not in the sitemap) ----
CLUB = json.loads(read('club/club.json'))
import datetime as _dt
HEB_DAYS = ['שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת', 'ראשון']
HEB_MONTHS = ['ינואר', 'פברואר', 'מרץ', 'אפריל', 'מאי', 'יוני', 'יולי', 'אוגוסט', 'ספטמבר', 'אוקטובר', 'נובמבר', 'דצמבר']
M = CLUB['members_path']
WA = lambda text: 'https://wa.me/' + CLUB['wa_number'] + '?' + urllib.parse.urlencode({'text': text})
PAY = CLUB['pay_url'].replace('&', '&amp;') or '#join'

def ev_times(e):
    d = _dt.date.fromisoformat(e['date']); h, m = map(int, e['start'].split(':'))
    start = _dt.datetime(d.year, d.month, d.day, h, m) - _dt.timedelta(hours=2)  # Israel winter time (UTC+2)
    return d, start, start + _dt.timedelta(minutes=e['minutes'])

def ev_gcal(e):
    _, s, t = ev_times(e)
    return 'https://calendar.google.com/calendar/render?' + urllib.parse.urlencode({
        'action': 'TEMPLATE', 'text': f'{e["title"]} · TomiZ Club', 'dates': f'{s:%Y%m%dT%H%M%SZ}/{t:%Y%m%dT%H%M%SZ}',
        'details': e['desc'] + ' הקישור ל-Teams נמצא באתר החברים.', 'location': 'Microsoft Teams', 'ctz': 'Asia/Jerusalem'})

def free_gcal():
    e = CLUB['events'][0]; _, s, t = ev_times(e)
    return 'https://calendar.google.com/calendar/render?' + urllib.parse.urlencode({
        'action': 'TEMPLATE', 'text': f'{e["title"]} · TomiZ Club (מפגש פתוח)', 'dates': f'{s:%Y%m%dT%H%M%SZ}/{t:%Y%m%dT%H%M%SZ}',
        'details': e['desc'] + ' כניסה למפגש: https://v.webi-web.com/invite/RG7HQQ', 'location': 'https://v.webi-web.com/invite/RG7HQQ', 'ctz': 'Asia/Jerusalem'}).replace('&', '&amp;')

def ev_card(e, nxt=False, add=True):
    d, *_ = ev_times(e)
    link = f'<a class="cl-ev-add" href="{ev_gcal(e)}" target="_blank" rel="noopener">+ ליומן</a>' if add else ''
    return (f'<div class="cl-ev{" next" if nxt else ""}"><div class="cl-ev-date"><b>{d.day}.{d.month}</b><small>יום {HEB_DAYS[d.weekday()]}</small></div>'
            f'<div><h3>{e["title"]}</h3><p>{e["start"]} · {e["minutes"]} דקות · Teams</p></div>{link}</div>')

def club_ics():
    esc = lambda t: t.replace('\\', '\\\\').replace(';', '\\;').replace(',', '\\,')
    lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//TomiZ//Club//HE', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH']
    for e in CLUB['events']:
        _, s, t = ev_times(e)
        lines += ['BEGIN:VEVENT', f'UID:{e["id"]}@club.tomizs.com', 'DTSTAMP:20261120T000000Z', f'DTSTART:{s:%Y%m%dT%H%M%SZ}', f'DTEND:{t:%Y%m%dT%H%M%SZ}',
                  f'SUMMARY:{esc(e["title"] + " · TomiZ Club")}', f'DESCRIPTION:{esc(e["desc"])}', 'LOCATION:Microsoft Teams', f'URL:{SITE}{M}',
                  'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:מפגש TomiZ Club בעוד 30 דקות', 'TRIGGER:-PT30M', 'END:VALARM', 'END:VEVENT']
    lines.append('END:VCALENDAR')
    def fold(line):  # RFC 5545: lines of at most 75 octets
        out, cur = [], b''
        for ch in line:
            c = ch.encode('utf-8')
            if len(cur) + len(c) > (75 if not out else 74):
                out.append(cur); cur = b''
            cur += c
        return b'\r\n '.join(out + [cur]).decode('utf-8')
    return '\r\n'.join(fold(l) for l in lines) + '\r\n'

def month_table(y, m):
    evs = {e['date'] for e in CLUB['events']}
    first = _dt.date(y, m, 1); lead = (first.weekday() + 1) % 7  # weeks start on Sunday
    days = (_dt.date(y + (m == 12), m % 12 + 1, 1) - first).days
    cells = [''] * lead + list(range(1, days + 1)); cells += [''] * (-len(cells) % 7)
    rows = ''
    for i in range(0, len(cells), 7):
        tds = ''
        for c in cells[i:i + 7]:
            if c == '':
                tds += '<td></td>'; continue
            iso = f'{y}-{m:02d}-{c:02d}'
            cls = ' class="ev"' if iso in evs else (' class="launch"' if iso == CLUB['launch'] else '')
            tds += f'<td{cls}><span>{c}</span></td>'
        rows += f'<tr>{tds}</tr>'
    head = ''.join(f'<th>{d}</th>' for d in 'אבגדהוש')
    return f'<table class="clm-cal"><caption>{HEB_MONTHS[m - 1]} {y}</caption><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>'

STAMP = ('<svg class="cl-stamp" viewBox="0 0 120 120"><defs><path id="clr" d="M60 60m-44 0a44 44 0 1 1 88 0a44 44 0 1 1-88 0"/></defs>'
         '<circle cx="60" cy="60" r="58" fill="#E94E77"/><circle cx="60" cy="60" r="34" fill="none" stroke="#fff" stroke-width="1.5" stroke-dasharray="2 4"/>'
         '<text direction="ltr" fill="#fff" font-family="Rubik,sans-serif" font-size="11" font-weight="700" letter-spacing="1.5"><textPath href="#clr">TOMIZ CLUB • FOUNDING MEMBER • 2026 •</textPath></text>'
         '<text direction="ltr" unicode-bidi="bidi-override" x="60" y="68" text-anchor="middle" fill="#fff" font-family="Secular One,Rubik,sans-serif" font-size="24">69₪</text></svg>')
TOP = '<div class="cl-top"><a class="cl-lock" href="/club/" aria-label="TomiZ Club"><img src="/assets/logo_dark.png" width="88" height="26" alt="TomiZ"><b>Club</b></a><a class="cl-ask" href="{{WA_ASK}}" target="_blank" rel="noopener">שאלה? וואטסאפ</a></div>'
FOOT = '<footer class="cl-foot"><div class="wrap"><img src="/assets/logo_light.png" width="82" height="24" alt="TomiZ" loading="lazy"><span>TomiZ Club הוא קהילה של TomiZ · עוסק מורשה 206075012 · <a href="/">tomizs.com</a> · <a href="/club/terms/">תקנון וביטולים</a> · <a href="/privacy/">מדיניות פרטיות</a> · <a href="/accessibility/">הצהרת נגישות</a></span></div></footer>'

def sales_page(body, title, desc, path, members=None):
    banner = '' if LIVE else '<div class="draft">טיוטה לעיון · לא באוויר</div>\n'
    hook = f'<script>window.TOMIZ_WEBHOOK={json.dumps(WEBHOOK)}</script>\n' if WEBHOOK else ''
    pixel = META_PIXEL if (LIVE and members is None) else ''
    if members is not None:
        tabs = [('', 'בית'), ('recordings/', 'הדרכות מוקלטות'), ('guides/', 'מדריכים'), ('perks/', 'הטבות וקביעת פגישה')]
        nav = ''.join(f'<a href="{M}{p}"{" aria-current=\"page\"" if p == members else ""}>{t}</a>' for p, t in tabs)
        body = (f'<header class="clm-head" style="position:static;box-shadow:none"><div class="wrap"><div class="cl-top"><a class="cl-lock" href="{M}" aria-label="TomiZ Club">'
                f'<img src="/assets/logo_light.png" width="88" height="26" alt="TomiZ"><b>Club</b></a><span style="font-size:14px;opacity:.8">אזור החברים</span></div>'
                f'<nav class="clm-nav" aria-label="אזור החברים">{nav}</nav></div></header>\n<main id="main" tabindex="-1">{body}</main>\n{FOOT}')
    else:
        body = f'<main id="main" tabindex="-1">\n{body}\n</main>'
    events = CLUB['events']
    rep = {
        '{{TOP}}': TOP, '{{FOOT}}': FOOT, '{{STAMP}}': STAMP, '{{PAY}}': PAY, '{{M}}': M, '{{MEMBERS}}': M,
        '{{EVENTS}}': ''.join(ev_card(e, i == 0) for i, e in enumerate(events)),
        '{{EVENTS_SHORT}}': ', '.join(f'{ev_times(e)[0].day}.{ev_times(e)[0].month}' for e in events[:-1]) + f' ו-{ev_times(events[-1])[0].day}.{ev_times(events[-1])[0].month}, בשעה {events[0]["start"]}',
        '{{ICS_ALL}}': '/files/tomiz-club-events.ics', '{{BOOK}}': CLUB['book_url'],
        '{{WA_GROUP}}': CLUB['wa_group'] or '#', '{{WA_ASK}}': WA('היי שקד, יש לי שאלה על TomiZ Club'),
        '{{WA_BOOK}}': WA('היי שקד, אני מ-TomiZ Club ורוצה לקבוע פגישה'),
        '{{FREE_GCAL}}': free_gcal(),
    }
    if '{{NEXT}}' in body:
        e = events[0]; d, *_ = ev_times(e)
        zoom = f'<a class="cl-btn" href="{CLUB["teams_url"]}" target="_blank" rel="noopener">כניסה ל-Teams</a>' if CLUB['teams_url'] else '<span class="cl-btn" style="opacity:.6;cursor:default">קישור ה-Teams יופיע כאן</span>'
        rep['{{NEXT}}'] = (f'<div class="clm-box clm-next"><p class="cl-eye">המפגש הבא</p><h2>{e["title"]}</h2>'
                           f'<p class="when">יום {HEB_DAYS[d.weekday()]}, {d.day}.{d.month}.{d.year} · {e["start"]}</p><p>{e["desc"]}</p>'
                           f'<div class="row">{zoom}<a class="cl-btn line" style="color:#fff;border-color:rgba(255,255,255,.6)" href="{ev_gcal(e)}" target="_blank" rel="noopener">+ ליומן</a></div></div>')
    if '{{CALS}}' in body:
        months = sorted({(int(x[:4]), int(x[5:7])) for x in [CLUB['launch']] + [e['date'] for e in events]})
        rep['{{CALS}}'] = ''.join(month_table(y, m) for y, m in months)
    if '{{RECS}}' in body:
        done = ''.join(f'<a class="clm-card" href="{r["url"]}" target="_blank" rel="noopener"><div class="thumb"><span class="play"></span></div><div class="body"><span class="kind">הקלטה · {r["date"]}</span><h3>{r["title"]}</h3><p>{r.get("desc", "")}</p></div></a>' for r in CLUB['recordings'])
        recorded = {r.get('event') for r in CLUB['recordings']}
        soon = ''.join(f'<div class="clm-card"><div class="thumb soon">בקרוב</div><div class="body"><span class="kind">יעלה אחרי {ev_times(e)[0].day}.{ev_times(e)[0].month}</span><h3>{e["title"]}</h3><p>{e["desc"]}</p></div></div>' for e in events if e['id'] not in recorded)
        rep['{{RECS}}'] = done + soon
    if '{{GUIDES}}' in body:
        rep['{{GUIDES}}'] = ''.join(f'<a class="clm-card" href="{g["url"]}" target="_blank" rel="noopener"><div class="thumb">{g["title"]}</div><div class="body"><span class="kind">{g["kind"]}</span><h3>{g["title"]}</h3><p>{g["desc"]}</p><span class="open">לפתיחה ←</span></div></a>' for g in CLUB['guides'])
    for k, v in rep.items():
        body = body.replace(k, v)
    for k, v in rep.items():  # TOP/FOOT carry placeholders of their own
        body = body.replace(k, v)
    hyp = read('hyp-return.html') if path == '/club/thanks/' else ''  # clean Hyp's reply off the address before the pixel
    html = f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex,nofollow">
<meta name="color-scheme" content="light">
<meta name="theme-color" content="{'#2D5A52' if members is not None else '#FCE6EC'}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta property="og:locale" content="he_IL">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;700;800&family=Secular+One&display=swap">
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/club.css">
{hyp}{pixel}</head>
<body class="cl">
<a class="skip" href="#main">דילוג לתוכן</a>
{banner}{body}
{hook}<script>window.TOMIZ_CLUB={json.dumps({'price': CLUB.get('price', 69), 'pass_params': CLUB.get('pay_pass_params', False), 'join_hook': CLUB.get('join_hook', ''), 'free_hook': CLUB.get('free_hook', '')})}</script>
<script src="/assets/club.js" defer></script>
</body>
</html>
'''
    return strip_draft(html)

CLUB_DESC = 'קהילה לבעלי עסקים: מפגש לייב כל שבועיים, אתר חברים עם כלים מוכנים וקבוצת וואטסאפ לליווי. רשימת ההמתנה פתוחה.'
write('/club/', sales_page(read('club/landing.html'), 'TomiZ Club · המקום שבו ה-AI מתחיל לעבוד בשבילכם', CLUB_DESC, '/club/'))
write('/club/waitlist/thanks/', sales_page(read('club/waitlist-thanks.html'), 'נרשמתם לרשימת ההמתנה · TomiZ Club', 'ההרשמה לרשימת ההמתנה של TomiZ Club התקבלה.', '/club/waitlist/thanks/'))
write('/club/terms/', sales_page(read('club/terms.html'), 'תקנון ומדיניות ביטול · TomiZ Club', 'תנאי ההצטרפות, החיוב והביטול של TomiZ Club.', '/club/terms/'))
write('/club/free/thanks/', sales_page(read('club/free-thanks.html'), 'נרשמתם למפגש החינמי · TomiZ Club', 'ההרשמה למפגש הפתיחה החינמי של TomiZ Club התקבלה.', '/club/free/thanks/'))
write('/club/thanks/', sales_page(read('club/thanks.html'), 'ברוכים הבאים · TomiZ Club', 'ההצטרפות ל-TomiZ Club התקבלה.', '/club/thanks/'))
os.makedirs(os.path.join(ROOT, 'files'), exist_ok=True)
open(os.path.join(ROOT, 'files/tomiz-club-events.ics'), 'w', encoding='utf-8', newline='').write(club_ics())
# ---- club members area: /club/login/ and /club/account/ (no site nav, always noindex, not in the sitemap) ----
# Draft until approved: a draft banner shows even in a --live build. The auth endpoint (src/club-members/endpoint.txt or
# TOMIZ_CLUB_AUTH) is a server that checks members and sends login codes; with none set the pages run in demo mode.
CLUB_DRAFT = False
CLUB_AUTH = os.environ.get('TOMIZ_CLUB_AUTH', '') or (read('club-members/endpoint.txt').strip() if os.path.exists(os.path.join(SRC, 'club-members/endpoint.txt')) else '')
CLUB_PAGES = {
    'login': ('/club/login/', 'כניסה לאזור החברות · TomiZ Club', 'כניסה לאזור החברות של TomiZ Club.'),
    'home': ('/club/home/', 'בית · TomiZ Club', 'דף הבית של חברות TomiZ Club.'),
    'recordings': ('/club/recordings/', 'הקלטות · TomiZ Club', 'הקלטות המפגשים והוובינרים של TomiZ Club.'),
    'guides': ('/club/guides/', 'מדריכים · TomiZ Club', 'המדריכים והתבניות של TomiZ Club.'),
    'prompts': ('/club/prompts/', 'פרומפטים מומלצים · TomiZ Club', 'פרומפטים מומלצים לחברות TomiZ Club.'),
    'tips': ('/club/tips/', 'טיפים · TomiZ Club', 'טיפים קצרים לחברות TomiZ Club.'),
    'account': ('/club/account/', 'האזור שלי · TomiZ Club', 'האזור האישי של חברות TomiZ Club.'),
}
CLUB_NAV = [('home', 'בית'), ('recordings', 'הקלטות'), ('guides', 'מדריכים'), ('prompts', 'פרומפטים'), ('tips', 'טיפים')]
# intro of each content page: (eyebrow, h1 with <mark>, lead, one-line pitch for the home page tile)
CLUB_SECTIONS = {
    'recordings': ('הקלטות', 'כל המפגשים, <mark>מתי שנוח לך</mark>', 'כל מפגש לייב עולה לכאן תוך יום. אפשר לצפות בקצב שלכם ולעצור כדי ליישם תוך כדי.', 'כל המפגשים והוובינרים, מהחדש לישן.'),
    'guides': ('מדריכים', 'מדריכים ש<mark>חוסכים זמן</mark>', 'מדריכים צעד אחרי צעד, אוספי פרומפטים ותבניות. כל אחד נפתח בלשונית חדשה.', 'מדריכים, תבניות וצ\'קליסטים להורדה.'),
    'prompts': ('פרומפטים מומלצים', 'פרומפטים <mark>מוכנים להעתקה</mark>', 'מעתיקים, ממלאים את החלקים שבסוגריים בפרטים שלכם, ומדביקים ב-Claude או ב-ChatGPT.', 'מעתיקות, ממלאות את הסוגריים ומדביקות.'),
    'tips': ('טיפים', 'טיפ קטן, <mark>הבדל גדול</mark>', 'טיפ חדש עולה כל שבוע. קצר, ואפשר ליישם אותו עוד היום.', 'טיפים קצרים שאפשר ליישם היום.'),
}
CLUB_CONTENT = json.loads(read('club-members/content.json'))
def ph(text):
    """Escape, and show [square bracket] text as a visible placeholder."""
    t = esc(text or '')
    return re.sub(r'\[([^\[\]]*)\]', r'<span class="ph">[\1]</span>', t)
def club_card(kind, it):
    h = 'h3'
    if kind == 'recordings':
        meta = ' · '.join(ph(x) for x in (it.get('date'), it.get('length')) if x)
        return (f'<article class="cm-item"><span class="cm-chip">{ph(it.get("topic"))}</span><{h}>{ph(it["title"])}</{h}>'
                f'<p class="cm-meta">{meta}</p><p>{ph(it.get("desc"))}</p>'
                f'<a class="wb-btn ghost cm-go" data-href="{esc(it["key"])}" data-soon="ההקלטה תעלה בקרוב" target="_blank" rel="noopener">לצפייה בהקלטה</a></article>')
    if kind == 'guides':
        link = (f'<a class="wb-btn ghost cm-go" href="{esc(it["url"])}">לפתיחת המדריך</a>' if it.get('url')
                else '<span class="cm-soon">בקרוב</span>')
        return (f'<article class="cm-item"><span class="cm-chip">{ph(it.get("type"))}</span><{h}>{ph(it["title"])}</{h}>'
                f'<p>{ph(it.get("desc"))}</p>{link}</article>')
    if kind == 'prompts':
        body = (f'<pre class="cm-prompt" dir="auto">{ph(it.get("text"))}</pre>'
                                 f'<button class="wb-btn ghost cm-copy" type="button">העתקת הפרומפט</button>')
        return (f'<article class="cm-item"><span class="cm-chip">{ph(it.get("tool"))}</span><{h}>{ph(it["title"])}</{h}>'
                f'<p>{ph(it.get("use"))}</p>{body}</article>')
    if kind == 'tips':
        return (f'<article class="cm-item cm-tip"><p class="cm-meta">{ph(it.get("date"))}</p><{h}>{ph(it["title"])}</{h}>'
                f'<p>{ph(it.get("text"))}</p></article>')
def club_section(kind):
    eyebrow, h1, lead, _ = CLUB_SECTIONS[kind]
    items = '\n'.join(club_card(kind, it) for it in CLUB_CONTENT[kind])
    return (f'<section class="cm-head"><div class="wrap"><p class="wb-eyebrow">{eyebrow}</p><h1 class="cm-h1">{h1}</h1>'
            f'<p class="cm-lead">{ph(lead)}</p></div></section>\n'
            f'<section class="wb-sec cm-list"><div class="wrap"><div class="cm-grid{" one" if kind == "prompts" else ""}">\n{items}\n</div></div></section>')
def club_home():
    body = read('club-members/home.html')
    latest = [('recordings', 'הקלטה חדשה'), ('prompts', 'פרומפט חדש'), ('tips', 'טיפ חדש')]
    def teaser(k, lbl):
        it = CLUB_CONTENT[k][0]
        line = it.get('desc') or it.get('use') or it.get('text')
        return (f'<a class="cm-item cm-tile" href="{CLUB_PAGES[k][0]}"><span class="cm-chip pink">{lbl}</span>'
                f'<h3>{ph(it["title"])}</h3><p>{ph(line)}</p></a>')
    new = '\n'.join(teaser(k, lbl) for k, lbl in latest if CLUB_CONTENT[k])
    secs = '\n'.join(f'<a class="cm-item cm-tile" href="{CLUB_PAGES[k][0]}"><span class="wb-num">{len(CLUB_CONTENT[k])}</span>'
                     f'<h3>{CLUB_SECTIONS[k][0]}</h3><p>{CLUB_SECTIONS[k][3]}</p></a>' for k in CLUB_SECTIONS)
    return body.replace('{{new}}', new).replace('{{sections}}', secs)
def club_nav(current):
    items = ''.join(f'<a href="{CLUB_PAGES[k][0]}"{" aria-current=\"page\"" if k == current else ""}>{label}</a>' for k, label in CLUB_NAV)
    me = ' aria-current="page"' if current == 'account' else ''
    return (f'<header class="cm-bar"><div class="wrap"><a class="cm-brand" href="/club/home/"><img src="/assets/logo_light.png" width="102" height="30" alt="TomiZ"><span>Club</span></a>'
            f'<a class="cm-me" href="/club/account/"{me}><span class="cm-avatar" data-f="initial" aria-hidden="true"></span>האזור שלי</a></div>'
            f'<nav class="cm-nav" aria-label="ניווט במועדון"><div class="wrap">{items}</div></nav></header>\n')
CLUB_FOOT = '<footer class="wb-foot"><div class="wrap"><img src="/assets/logo_light.png" width="102" height="30" alt="TomiZ" loading="lazy"><span>© TomiZ · עוסק מורשה 206075012 · <a href="/club/terms/" target="_blank" rel="noopener">תקנון וביטולים</a> · <a href="/privacy/" target="_blank" rel="noopener">מדיניות פרטיות</a> · <a href="/accessibility/" target="_blank" rel="noopener">הצהרת נגישות</a></span></div></footer>'
def club_page(body, title, desc, name):
    banner = '<div class="draft">טיוטה לעיון · לא באוויר</div>\n' if CLUB_DRAFT or not LIVE else ''
    if name != 'login':  # member pages: shared nav, content shown only after the endpoint confirms an active member
        body = (club_nav(name) + '<div class="cm-loading" id="cm-loading" role="status">טוענים את המועדון...</div>\n'
                f'<div id="cm-app" hidden>\n{body}\n</div>\n{CLUB_FOOT}')
    return f'''<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="robots" content="noindex,nofollow">
<meta name="theme-color" content="#1E3E38">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Rubik:wght@400;500;700;800;900&display=swap">
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/webinar.css">
<link rel="stylesheet" href="/assets/club-members.css">
</head>
<body class="wb cm cm-{name}">
<a class="skip" href="#main">דילוג לתוכן</a>
{banner}<main id="main" tabindex="-1">
{body}
</main>
<script>window.TOMIZ_CLUB_AUTH={json.dumps(CLUB_AUTH)}</script>
<script src="/assets/club-members.js" defer></script>
</body>
</html>
'''
for name, (path, title, desc) in CLUB_PAGES.items():
    body = club_home() if name == 'home' else club_section(name) if name in CLUB_SECTIONS else read(f'club-members/{name}.html')
    write(path, club_page(body, title, desc, name))

# ---- digital store: /store/, one page per product, /store/terms/, /store/thanks/ (all from src/store/store.json) ----
STORE_ITEMS = [p for p in STORE['products'] if p.get('status') == 'on']
if not STORE.get('pdf_ready'):  # no PDF link in Make yet: don't promise buyers one
    for p in STORE_ITEMS:
        p['tags'] = [t for t in p.get('tags', []) if 'PDF' not in t]
        p['faq'] = [[q, a.replace(' ועם גרסת PDF', '')] for q, a in p.get('faq', [])]
BIZNUM = re.search(r'עוסק מורשה מספר (\d{9})\b', read('club/terms.html'))[1]  # the business number: one source, the club terms
def store_build():
    wa = lambda text: ('https://wa.me/' + STORE['wa_number'] + '?' + urllib.parse.urlencode({'text': text})).replace('&', '&amp;')
    css = '<link rel="stylesheet" href="/assets/store.css">\n'
    data = {'hook': STORE['hook'], 'products': {p['slug']: {'slug': p['slug'], 'name': p['name'], 'hyp_name': p['hyp_name'], 'price': p['price']} for p in STORE_ITEMS}}
    js = '<script src="/assets/store-data.js?v=3"></script>\n<script src="/assets/store.js?v=3" defer></script>\n'  # raise v when these files change
    open(os.path.join(ROOT, 'assets/store-data.js'), 'w', encoding='utf-8').write('// Generated by build.py from src/store/store.json\nwindow.TOMIZ_STORE=' + json.dumps(data, ensure_ascii=False) + ';\n')
    names = [p['hyp_name'] for p in STORE_ITEMS]
    assert len(set(names)) == len(names), 'two store products share a hyp_name: buyers could get the wrong product'
    # Hyp's reply came back without a readable product name (real purchase, 27.12.2026), so the price is what identifies the product
    prices = [p['price'] for p in STORE_ITEMS]
    assert len(set(prices)) == len(prices) and not set(prices) & {19, 69, 89, 200}, 'store prices must be unique, also against the other TomiZ payment links (19, 69, 89, 200)'
    if not STORE_ON: shutil.rmtree(os.path.join(ROOT, 'store'), ignore_errors=True)  # no leftovers from a draft build
    # the after-payment page: when the browser blocks storage the reply comes in the fragment; take it off before the Meta pixel loads
    HASH = '<script>if(location.hash.indexOf("#paid=")===0){window.TOMIZ_PAID=decodeURIComponent(location.hash.slice(6));try{history.replaceState(null,"",location.pathname)}catch(e){window.fbq=function(){}}}</script>\n'
    out = []
    def put(path, body, title, desc, noindex=False):
        body = body.replace('{{WAVE}}', WAVE).replace('{{WA_ASK}}', wa('היי שקד, יש לי שאלה על מוצר בחנות')).replace('{{WA_HELP}}', wa('היי שקד, קניתי בחנות והמייל עם המוצר לא הגיע'))
        write(path, page(body, title, desc, path, 'store', head=css + (HASH if noindex else ''), scripts=js, noindex=noindex))
        if not noindex: out.append(path)
    put('/store/thanks/', read('store/thanks.html'), 'תודה על הרכישה · TomiZ', 'התשלום התקבל. תודה!', noindex=True)
    if not STORE_ON: return out
    price = lambda p: f'<span class="st-price">{p["price"]} ₪</span>'
    tags = lambda p: '<div class="st-tags">' + ''.join(f'<span>{t}</span>' for t in p['tags']) + '</div>'
    def cover(p):
        c = p['cover']
        art = '<div class="st-tl"><b></b><b></b><b></b><b></b></div>' if c.get('art') == 'timeline' else '<i></i><i></i>'
        return (f'<div class="st-cover" aria-hidden="true"><div class="st-sheet"><small>{c["label"]}</small><strong>{c["title"]}</strong>{art}<em>{c["done"]}</em></div></div>')
    req = lambda p: f'<p class="st-req">{p["requires"]}</p>' if p.get('requires') else ''
    def buy(p):
        url = p['pay_url'].replace('&', '&amp;')
        btn = (f'<a class="btn primary" data-buy="{p["slug"]}" href="{url}">לרכישה מאובטחת</a>' if url
               else '<span class="btn off" role="note">הרכישה תיפתח בקרוב</span>')
        return (f'{req(p)}<div class="st-buy">{price(p)}{btn}</div>'
                '<p class="st-fine">המחיר סופי וכולל מע"מ. תשלום חד-פעמי בעמוד המאובטח של Hyp. הקישור למוצר נשלח במייל אחרי התשלום. הרכישה כפופה ל<a href="/store/terms/">תנאי הרכישה והביטולים</a>.</p>')
    cards = ''.join(f'<a class="st-card reveal" href="/store/{p["slug"]}/">{cover(p)}<div class="st-body"><span class="st-kind">{p["kind"]}</span>'
                    f'<h2>{p["name"]}</h2><p>{p["short"]}</p>{req(p)}{tags(p)}<div class="st-row">{price(p)}<span class="btn primary">לפרטים</span></div></div></a>' for p in STORE_ITEMS)
    help_band = (f'<div class="st-help"><div><b>רוצים לבנות את זה יחד איתי?</b><span>בליווי אישי בונים על התהליכים והידע שלכם, ואתם מאשרים כל שלב.</span></div>'
                 f'<a class="btn dark" href="{wa("היי שקד, הגעתי מהחנות באתר ואשמח לשמוע על ליווי אישי")}" target="_blank" rel="noopener">לשיחה על ליווי</a></div>')
    put('/store/', f'''<div class="view" data-view="store">
  <section class="page-head"><div class="wrap">
    <div class="crumbs"><a href="#home">ראשי</a> / חנות</div>
    <h1>מוצרים שעובדים איתם, לא רק קוראים</h1>
    <p>מדריכים וכלים דיגיטליים של TomiZ, עם פרומפטים מוכנים ותוצר בסוף כל שלב.</p>
  </div>{WAVE}</section>
  <section class="st-wrap"><div class="wrap">
    <div class="st-grid{ {1: " solo", 2: " duo"}.get(len(STORE_ITEMS), "")}">{cards}</div>
    {help_band}
  </div></section>
</div>''', 'חנות · TomiZ', 'מדריכים וכלים דיגיטליים של TomiZ לבעלי עסקים ומומחים, עם פרומפטים מוכנים להעתקה ותוצר בסוף כל שלב.')
    for p in STORE_ITEMS:
        faq = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in p['faq'])
        put(f'/store/{p["slug"]}/', f'''<div class="view" data-view="store">
  <section class="st-hero"><div class="wrap">
    <div>
      <div class="crumbs"><a href="#home">ראשי</a> / <a href="/store/">חנות</a></div>
      <span class="st-pill">{p["kind"]}</span>
      <h1>{p["name"]}</h1>
      <p class="lead">{p["lead"]}</p>
      {tags(p)}
      {buy(p)}
    </div>
    {cover(p)}
  </div>{WAVE}</section>
  <section class="block"><div class="wrap" style="padding-block:24px 56px">
    <h2 class="h2s">{p["outcomes_title"]}</h2>
    <ul class="st-out">{"".join(f"<li><span>{x}</span></li>" for x in p["outcomes"])}</ul>
  </div></section>
  <section class="block tinted"><div class="wrap" style="padding-block:56px">
    <h2 class="h2s">{p["inside_title"]}</h2>
    <ol class="st-toc">{"".join(f"<li><span>{x}</span></li>" for x in p["inside"])}</ol>
  </div></section>
  <section class="block"><div class="wrap" style="padding-block:56px">
    <div class="st-fit">
      <div><h3>זה בשבילכם אם</h3><p>{p["fit"]}</p></div>
      <div><h3>זה פחות מתאים אם</h3><p>{p["notfit"]}</p></div>
      <div><h3>מה צריך</h3><p>{p["need"]}</p></div>
    </div>
    <div class="st-by"><img src="/assets/shaked.jpg" width="92" height="92" alt="שקד וולוז'ינסקי לנס" loading="lazy"><div><b>שקד וולוז'ינסקי לנס, מייסדת TomiZ</b><span>מומחית LXD ו-AI. עוזרת לבעלי עסקים ולמומחים להפוך ידע מורכב למשהו שאנשים לומדים, זוכרים ומיישמים.</span></div></div>
  </div></section>
  <section class="block tinted"><div class="wrap narrow" style="padding-block:56px">
    <h2 class="h2s">שאלות נפוצות</h2>
    <div class="st-faq">{faq}</div>
  </div></section>
  <section class="st-end"><div class="wrap">
    <h2>{p["name"]}</h2>
    {buy(p)}
  </div></section>
  <section class="block"><div class="wrap" style="padding-block:24px 56px">{help_band}</div></section>
</div>''', f'{p["name"]} · TomiZ', p['short'])
    ask = 'היי שקד, אני רוצה לבטל עסקה באתר.\nשם מלא: \nמה קניתי: \nתאריך הרכישה: \nמייל או טלפון שמסרתי בתשלום: '
    mail = 'mailto:office@tomizs.com?' + urllib.parse.urlencode({'subject': 'בקשה לביטול עסקה', 'body': ask.replace('\n', '\r\n')}, quote_via=urllib.parse.quote).replace('&', '&amp;')
    # /store/go/<slug>/: the ad's address. It goes straight on to the Hyp payment page. Meta adds ?fbclid=... to every ad link,
    # and Hyp rejects a signed payment link with any extra parameter ("שגיאת אימות"), so ads must never link to Hyp itself.
    for p in STORE_ITEMS:
        if not p.get('pay_url'): continue
        u = json.dumps(p['pay_url']); s = json.dumps(p['slug']); pix = META_PIXEL if LIVE else ''
        write(f'/store/go/{p["slug"]}/', f'''<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>מעבר לתשלום · TomiZ</title>
{pix}<script>
try{{localStorage.setItem('tomiz_store',JSON.stringify({{slug:{s},at:Date.now()}}))}}catch(e){{}}
if(window.fbq)fbq('track','InitiateCheckout',{{content_name:{s},value:{p["price"]},currency:'ILS'}});
setTimeout(function(){{location.replace({u})}},500);
</script></head>
<body style="font-family:Rubik,Arial,sans-serif;text-align:center;padding:40px 16px;background:#F9F7F2;color:#2D5A52">
<p>מעבירים אתכם לעמוד התשלום המאובטח...</p>
<p><a href="{p["pay_url"].replace('&', '&amp;')}">לא עבר? לחצו כאן</a></p>
</body></html>
''')
    put('/store/cancel/', read('store/cancel.html').replace('{{MAIL_CANCEL}}', mail).replace('{{WA_CANCEL}}', wa(ask)), 'ביטול עסקה · TomiZ', 'בקשה לביטול רכישה באתר TomiZ, במייל או בוואטסאפ.')
    put('/store/terms/', read('store/terms.html').replace('{{BIZNUM}}', BIZNUM).replace('{{UPDATED}}', STORE.get('terms_updated', '')), 'תנאי רכישה וביטולים · TomiZ', 'תנאי הרכישה, המשלוח הדיגיטלי והביטולים בחנות של TomiZ.')
    return out
STORE_URLS = store_build() if DELIVERY_ON else []
if not DELIVERY_ON:  # remove what a draft build left behind, so an unpublished store never gets committed
    shutil.rmtree(os.path.join(ROOT, 'store'), ignore_errors=True)
    if os.path.exists(os.path.join(ROOT, 'assets/store-data.js')): os.remove(os.path.join(ROOT, 'assets/store-data.js'))

urls = ([p for p, *_ in PAGES.values()] + [p for p, *_ in EN_PAGES.values()]
        + STORE_URLS + [f'/blog/{a["id"]}/' for a in ARTICLES] + [f'/en/blog/{a["id"]}/' for a in ARTICLES_EN])
open(os.path.join(ROOT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{SITE}{u}</loc></url>\n' for u in urls) + '</urlset>\n')
open(os.path.join(ROOT, 'robots.txt'), 'w').write(('User-agent: *\nAllow: /\nSitemap: ' + SITE + '/sitemap.xml\n') if LIVE else 'User-agent: *\nDisallow: /\n')
print(('LIVE' if LIVE else 'DRAFT'), 'build:', len(urls), 'pages')
