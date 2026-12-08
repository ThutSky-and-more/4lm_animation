#!/usr/bin/env python3
"""Exercise the editorial workflow in an isolated copy, never production content."""
from pathlib import Path
import json,shutil,subprocess,sys,tempfile

ROOT=Path(__file__).resolve().parents[1]
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf8')

with tempfile.TemporaryDirectory(prefix='4lm-content-') as temporary:
 root=Path(temporary)
 for folder in ['templates','content','scripts']:shutil.copytree(ROOT/folder,root/folder)
 def build():subprocess.run([sys.executable,str(root/'scripts/build.py')],check=True,capture_output=True)
 def page(name):return (root/'dist'/name).read_text(encoding='utf8')
 build()
 assert 'cms-feature-card' not in page('index.html'),'The unchanged original announcement should retain its artwork'

 # Editing text and a shared image must reach the site without injecting HTML.
 path=root/'content/pages/home.json';data=json.loads(path.read_text());data['blocks'][0]['text']='Neuer Titel <script>alert(1)</script>';write(path,data)
 path=root/'content/images.json';data=json.loads(path.read_text());logo=next(i for i in data['images'] if 'Logo' in i['label']);logo['image']='/assets/uploads/neues-logo.png';logo['alt']='Logo "Neu"';write(path,data)
 # A published news item receives a real detail page and becomes the home feature.
 news={'title':'Neue Verbindung','date':'2026-01-01','published':True,'featured':True,'image':'/assets/uploads/news.jpg','excerpt':'Eine neue Meldung','body':'**Mehr Verbindungen**\n\n[Infos](https://example.org)\n\n<script>bad()</script>\n\n[Ungültig](javascript:bad)'}
 # Sort after the existing announcement without depending on the current date.
 for old in (root/'content/news').glob('*.json'):old.unlink()
 write(root/'content/news/neue-verbindung.json',news)
 draft=dict(news,title='Unveröffentlichter Entwurf',published=False);write(root/'content/news/entwurf.json',draft)
 future=dict(news,title='Künftige Meldung',date='2999-01-01');write(root/'content/news/zukunft.json',future)
 job={'title':'Projektleitung & Kommunikation','date':'2026-01-01','published':True,'pensum':'60–80 %','location':'Kreuzlingen','start':'nach Vereinbarung','description':'## Deine Aufgaben\n\n- Projekte begleiten\n- Partner verbinden','email':'bewerbung@example.org'}
 write(root/'content/jobs/projektleitung.json',job)
 build()
 home=page('index.html');assert 'Neuer Titel &lt;script&gt;alert(1)&lt;/script&gt;' in home
 assert 'assets/uploads/neues-logo.png' in home and 'Logo &quot;Neu&quot;' in home
 assert 'Neue Verbindung' in home and 'href="news/neue-verbindung/"' in home
 article=page('news/neue-verbindung/index.html')
 assert '<base href="../../">' in article and '<strong>Mehr Verbindungen</strong>' in article
 assert '<script>bad()' not in article and 'href="javascript:' not in article
 assert 'assets/uploads/news.jpg' in article
 assert not (root/'dist/news/entwurf').exists() and not (root/'dist/news/zukunft').exists()
 assert 'Projektleitung &amp; Kommunikation' in page('jobs.html')
 detail=page('jobs/projektleitung/index.html');assert '<li>Projekte begleiten</li>' in detail
 assert 'subject=Projektleitung%20%26%20Kommunikation' in detail
 # Closing a vacancy removes both its listing and any previously generated URL.
 job['published']=False;write(root/'content/jobs/projektleitung.json',job);build()
 assert not (root/'dist/jobs/projektleitung').exists() and 'cms-job-card' not in page('jobs.html')
print('PASS: text and shared image edits, news publishing, safe formatting, hidden drafts, future dates, job publishing and closing')
