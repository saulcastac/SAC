"""Structural, routing and native-form regression checks. No real submissions."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen
import json
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent.parent
config=json.loads((ROOT/'vercel.json').read_text())
routes={r['source']:r['destination'].lstrip('/') for r in config['rewrites']}
origin=json.loads((ROOT/'site-config.json').read_text())['origin']
class Page(HTMLParser):
 def __init__(self):super().__init__();self.nodes=[]
 def handle_starttag(self,tag,attrs):self.nodes.append((tag,dict(attrs)))
 def handle_startendtag(self,tag,attrs):self.handle_starttag(tag,attrs)

pages={}
CAIO_PAGES={'acompanamiento-ia','direccion-ia'}
ACOMP='acompanamiento-ia'
for file in [ROOT/'index.html',ROOT/'gracias.html',ROOT/'privacidad.html',ROOT/'direccion-ia.html',*sorted((ROOT/'servicios').glob('*.html'))]:
 page=Page();page.feed(file.read_text());pages[file.relative_to(ROOT).as_posix()]=page
 ids=[a['id'] for _,a in page.nodes if 'id' in a]
 assert len(ids)==len(set(ids)),f'Duplicate ids in {file}'
 assert sum(tag=='h1' for tag,_ in page.nodes)==1,f'H1 in {file}'
 titles=[a for tag,a in page.nodes if tag=='title'];assert len(titles)==1
 for tag,a in page.nodes:
  if tag in ('a','link','script','img'):
   url=a.get('href',a.get('src',''));parts=urlsplit(url)
   if parts.scheme or parts.netloc:continue
   if parts.path:
    target=parts.path.lstrip('/') if parts.path.startswith('/') else str(file.relative_to(ROOT).parent / parts.path)
    target=routes.get('/'+target,target)
    if target in ('','.'):target='index.html'
    assert (ROOT/target).exists(),f'Broken resource {file}: {url}'
   elif parts.fragment:target=file.relative_to(ROOT).as_posix()
   else:continue
   if parts.fragment:
    target_page=Page();target_page.feed((ROOT/target).read_text())
    assert any(a.get('id')==parts.fragment for _,a in target_page.nodes),f'Broken anchor {file}: {url}'
 if file.name not in ('gracias.html','privacidad.html') and file.stem!=ACOMP:
  forms=[a for tag,a in page.nodes if tag=='form'];assert len(forms)==1
  assert forms[0]['method']=='POST' and forms[0]['action']=='https://formsubmit.co/saulcastac@gmail.com'
  inputs={a.get('name'):a for tag,a in page.nodes if tag in ('input','textarea','select')}
  for name in ['nombre','mensaje','consentimiento',*(['whatsapp'] if file.stem==ACOMP else ['email'])]:assert 'required' in inputs[name],name
  if file.stem==ACOMP:
   assert 'email' not in inputs and 'cargo' not in inputs and 'colaboradores' not in inputs and 'required' not in inputs['empresa']
   assert inputs['whatsapp']['type']=='tel' and inputs['whatsapp']['inputmode']=='numeric' and inputs['whatsapp']['pattern']=='[0-9]{10}'
   assert inputs['servicio_origen']['value']=='fractional-caio' and forms[0]['data-service']=='fractional-caio'
  elif file.stem in CAIO_PAGES:
   for name in ['empresa','cargo','colaboradores']:assert 'required' in inputs[name],name
   assert inputs['servicio_origen']['value']=='fractional-caio' and forms[0]['data-service']=='fractional-caio'
  else:assert 'required' not in inputs['empresa']
  for name in ['_subject','_template','_next','_honey','servicio_origen','landing_origen','utm_source','utm_medium','utm_campaign','utm_content','utm_term']:assert name in inputs,name
  assert inputs['_next']['value']==origin+'/gracias.html'+('?canal=whatsapp' if file.stem==ACOMP else '')
  assert '_captcha' not in inputs
 if file.parent.name=='servicios':
  assert any(a.get('rel')=='canonical' and a.get('href')==origin+'/servicios/'+file.stem for _,a in page.nodes)
  for key in ['og:title','og:description','og:image','og:url']:assert any(a.get('property')==key for _,a in page.nodes)
  if file.stem not in CAIO_PAGES:
   assert inputs['servicio_origen']['value']==file.stem
   assert file.stem in forms[0]['data-service']
  assert len([a for tag,a in page.nodes if tag=='details'])>=4
assert not config.get('buildCommand') and not config.get('installCommand') and config['outputDirectory']=='.'
assert len(routes)==7 and routes.get('/attendia')=='attendia.html' and '/mapa-ia' not in routes and routes['/direccion-ia']=='direccion-ia.html'
lp=pages['direccion-ia.html']
assert any(a.get('name')=='robots' and 'noindex' in a.get('content','') for _,a in lp.nodes),'landing must be noindex'
assert not any(a.get('rel')=='canonical' for _,a in lp.nodes)
assert not any(tag=='nav' for tag,_ in lp.nodes),'campaign landing has no navigation'
assert any(a.get('property')=='og:url' and a.get('content')==origin+'/direccion-ia' for _,a in lp.nodes)
# Acompañamiento en IA: reglas del documento de copy (4 dic 2026).
import re
acm=(ROOT/'servicios/acompanamiento-ia.html').read_text();ap=pages['servicios/acompanamiento-ia.html']
body=re.sub(r'<script type="application/ld\+json">.*?</script>','',acm,flags=re.S)
assert not re.search(r'\[[A-ZÁÉÍÓÚÑ ,.]{4,}\]',body),'placeholder [CORCHETE] visible'
assert '<table' not in acm,'no tables'
faq=body[body.index('id="faq-title"'):body.index('acm-related')]
assert body.count('Fractional CAIO')==1 and 'Fractional CAIO' in faq,'Fractional CAIO only in the FAQ'
assert sum(tag=='h2' for tag,_ in ap.nodes)==10,'one H2 per section (2–11)'
for anchor in ['etapas','piloto','contacto']:assert any(a.get('id')==anchor for _,a in ap.nodes),anchor
wa=[a for tag,a in ap.nodes if tag=='a' and 'wa.me' in a.get('href','')]
assert len(wa)>=6 and all('?text=Hola%2C%20vi%20la%20p%C3%A1gina%20de%20Direcci%C3%B3n%20de%20IA' in a['href'] for a in wa),'prefilled WhatsApp'
assert {a.get('data-whatsapp') for a in wa}=={'hero','piloto','inversion','contacto','sticky'},'WhatsApp placements'
assert not any(tag=='form' for tag,_ in ap.nodes),'closing goes to the diagnostic, no form'
for cta in ['contacto-diagnostico','sticky-diagnostico','header']:assert any(tag=='a' and a.get('href')=='/diagnostico/' and a.get('data-cta')==cta for tag,a in ap.nodes),cta
assert acm.index('id="contacto"')<acm.index('id="faq-title"'),'diagnostic section before the FAQ'
schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',acm,re.S).group(1))
assert schema['@type']=='FAQPage' and len(schema['mainEntity'])==11
from html import unescape
assert [q['name'] for q in schema['mainEntity']]==[unescape(x) for x in re.findall(r'<summary>(.*?)</summary>',faq)],'FAQPage matches visible FAQ'
sitemap=(ROOT/'sitemap.xml').read_text();ET.parse(ROOT/'sitemap.xml')
assert 'direccion-ia' not in sitemap and origin+'/servicios/acompanamiento-ia' in sitemap
assert sum(tag=='section' and a.get('id')=='direccion-ia' for tag,a in pages['index.html'].nodes)==1,'homepage CAIO section'
for path in ['/',*routes,'/privacidad.html','/gracias.html','/styles.css','/main.js','/analytics.js','/og-image.png','/sitemap.xml','/robots.txt']:
 with urlopen('http://127.0.0.1:8000'+path) as response:
  assert response.status==200,path
print('PASS: acompañamiento copy rules (no placeholders, no tables, CAIO only in FAQ, 10 H2, anchors, prefilled WhatsApp by section, FAQPage, diagnostic CTA before the FAQ, in the header and the sticky bar); 8 pages; 6 clean routes (/mapa-ia redirects to acompañamiento); noindex campaign landing; internal links/anchors/assets; metadata; native forms; sitemap; HTTP resources; buildless Vercel configuration.')
