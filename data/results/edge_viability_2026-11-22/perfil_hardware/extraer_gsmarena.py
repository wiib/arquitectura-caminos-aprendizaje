# Extrae los campos de la tabla de especificaciones (data-spec) de una página de GSMArena guardada como HTML.
# Uso: python3 -I extraer_gsmarena.py <pagina.html>...   Solo biblioteca estándar; no ejecuta nada de la página.
import sys, re, html
from html.parser import HTMLParser
class P(HTMLParser):
    def __init__(s): super().__init__(); s.spec=None; s.out={}; s.title=''; s.intitle=False; s.canon=''; s.ttl=False; s.lastttl=''; s.buf=''
    def handle_starttag(s,t,a):
        a=dict(a)
        if t=='title': s.intitle=True
        if t=='link' and a.get('rel')=='canonical': s.canon=a.get('href','')
        if t=='td' and a.get('data-spec'): s.spec=a['data-spec']; s.buf=''
        if t=='br' and s.spec: s.buf+=' | '
    def handle_endtag(s,t):
        if t=='title': s.intitle=False
        if t=='td' and s.spec: s.out.setdefault(s.spec,[]).append(re.sub(r'\s+',' ',s.buf).strip()); s.spec=None
    def handle_data(s,d):
        if s.intitle: s.title+=d
        if s.spec: s.buf+=d
for f in sys.argv[1:]:
    p=P(); p.feed(open(f,encoding='utf-8',errors='replace').read())
    print('==',p.title.strip(),'|',p.canon)
    for k in ['year','status','os','chipset','cpu','gpu','internalmemory','tbench']:
        print(f'  {k}: {p.out.get(k)}')
