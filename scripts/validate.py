#!/usr/bin/env python3
"""Check generated pages, media, editor config and packaged timetable."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import json,gzip,re
from pack_timetable import unpack
ROOT=Path(__file__).resolve().parents[1];DIST=ROOT/'dist';errors=[]
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.ids=set();self.base=None
 def handle_starttag(self,t,a):
  a=dict(a)
  if t=='base':self.base=a.get('href');return
  if a.get('id'):self.ids.add(a['id'])
  for k in ['href','src']:
   if a.get(k):self.links.append(a[k])
parsed={}
for page in DIST.rglob('*.html'):
 p=Links();source=page.read_text();p.feed(source);parsed[page.resolve()]=p
 if '__4LM_' in source:errors.append(f'{page}: unresolved CMS token')
for page,p in parsed.items():
 base=(page.parent/(p.base or '.')).resolve()
 for link in p.links:
  u=urlsplit(link)
  if u.scheme or u.netloc:continue
  if not u.path:
   if not u.fragment:continue
   target=page
  else:target=(DIST/unquote(u.path).lstrip('/')).resolve() if u.path.startswith('/') else (base/unquote(u.path)).resolve()
  if target.is_dir():target=target/'index.html'
  if not target.exists():errors.append(f'{page.relative_to(DIST)}: missing {link}');continue
  if u.fragment and target in parsed and unquote(u.fragment) not in parsed[target].ids:errors.append(f'{page.relative_to(DIST)}: missing anchor {link}')
# An accidental empty inline stylesheet would change the original typography.
for name in ['index','mission','ueber-uns','jobs','kontakt']:
 source=(DIST/(name+'.html')).read_text()
 assert sum(len(m[1]) for m in re.finditer(r'<style[^>]*>(.*?)</style>',source,re.S))>20000,f'{name}: original styles are missing'
config=json.loads((DIST/'admin/config.yml').read_text());assert config['backend']['name']=='git-gateway' and config['backend']['branch']=='main'
assert {c['name'] for c in config['collections']}=={'news','jobs','pages','images'}
for collection in config['collections']:
 if collection.get('folder'):assert (ROOT/collection['folder']).is_dir()
 for entry in collection.get('files',[]):assert (ROOT/entry['file']).is_file()
raw=(DIST/'assets/timetable.json').read_bytes();assert gzip.decompress((DIST/'assets/timetable.json.gz').read_bytes())==raw
network=unpack(json.loads(raw));assert network['trips'] and network['stops']
for trip in network['trips']:
 r,_,events,*_=trip;assert 0<=r<len(network['routes']) and len(events)>=2
 for i,(sid,a,dep) in enumerate(events):
  assert 0<=sid<len(network['stops']) and 0<=a<=dep
  if i:assert a>=events[i-1][2]
for name in ['Schaffhausen','Romanshorn','Appenzell','Vaduz','Bludenz','Aulendorf']:assert any(name.casefold() in s[0].casefold() for s in network['stops']),name
if errors:raise SystemExit('\n'.join(errors))
print(f'PASS: {len(parsed)} HTML pages, local links and anchors, native styles, CMS files, {len(network["trips"]):,} timetable sections, matching gzip')
