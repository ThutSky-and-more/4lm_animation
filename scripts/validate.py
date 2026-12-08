#!/usr/bin/env python3
"""Check deployed pages, packaged data, event ordering and regional coverage."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import json,gzip,sys
from pack_timetable import unpack
ROOT=Path(__file__).resolve().parents[1];DIST=ROOT/'dist'
errors=[]
class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.ids=set()
 def handle_starttag(self,t,a):
  a=dict(a)
  if a.get('id'):self.ids.add(a['id'])
  for k in ['href','src']:
   if a.get(k):self.links.append(a[k])
parsed={}
for page in DIST.glob('*.html'):
 p=Links();p.feed(page.read_text());parsed[page]=p
 for link in p.links:
  u=urlsplit(link)
  if u.scheme or u.netloc or not u.path:continue
  target=(page.parent/unquote(u.path)).resolve()
  if not target.exists():errors.append(f'{page.name}: missing {link}')
for page,p in parsed.items():
 for link in p.links:
  u=urlsplit(link)
  if u.scheme or u.netloc or not u.fragment:continue
  target=(page.parent/(u.path or page.name)).resolve()
  if target in parsed and unquote(u.fragment) not in parsed[target].ids:errors.append(f'{page.name}: missing anchor {link}')
raw=(DIST/'assets/timetable.json').read_bytes()
assert gzip.decompress((DIST/'assets/timetable.json.gz').read_bytes())==raw,'Compressed data differs'
d=unpack(json.loads(raw));assert d['trips'] and d['stops'] and d['sources']
for t in d['trips']:
 r,_,events,*_=t
 assert 0<=r<len(d['routes']) and len(events)>=2
 assert events[-1][1]>=events[0][2]
 for i,(sid,a,dep) in enumerate(events):
  assert 0<=sid<len(d['stops']) and 0<=a<=dep
  if i:assert a>=events[i-1][2],('Time went backwards',t)
for name in ['Schaffhausen','Romanshorn','Appenzell','Vaduz','Bludenz','Aulendorf']:
 assert any(name.casefold() in s[0].casefold() for s in d['stops']),f'Regional coverage missing: {name}'
assert all(any(d['routes'][t[0]][1]==mode for t in d['trips']) for mode in [0,1,2])
if errors:raise SystemExit('\n'.join(errors))
print(f'PASS: {len(parsed)} pages; all local links and anchors; {len(d["trips"]):,} valid journeys; gzip matches; all three modes and regional coverage')
