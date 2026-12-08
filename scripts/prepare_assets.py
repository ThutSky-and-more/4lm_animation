"""Prepare local imagery and Natural Earth map geometry; standard library + Pillow."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from io import BytesIO
import json, math
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist/assets';OUT.mkdir(parents=True,exist_ok=True)
ASSETS={
'logo.webp':('https://4laendermobil.com/wp-content/uploads/2026/06/20251129_4LM_Logo_final_CMYK_345mm_Frutiger_V3a.png',900),
'lindau.webp':('https://4laendermobil.com/wp-content/uploads/2026/06/4-Laender-Mobil-GmbH-Fotomontage-Zuege-in-Lindau-Bild-Achim-Mende-scaled.jpg',1920),
'faehre.webp':('https://4laendermobil.com/wp-content/uploads/2026/06/20230921_Sonnenaufgaben_FaehreKN-Mbg_JCThieke_1-1024x768.jpg',1024),
'geschaeftsstelle.webp':('https://4laendermobil.com/wp-content/uploads/2026/06/IMG_E6451-edited-1024x768.jpg',900),
'streckennetz.webp':('https://4laendermobil.com/wp-content/uploads/2026/06/20260614_Screenshot_S-BahnBodensee_1384x1002-1024x741.png',900),
'bodensee-ticket.webp':('https://4laendermobil.com/wp-content/uploads/2026/06/1032x774_BoTic_Pavillon_2026_Web-1024x768.png',900),
}
def download(item):
 name,(url,width)=item
 if (OUT/name).exists():return {'file':'assets/'+name,'source':url,'bytes':(OUT/name).stat().st_size}
 raw=urlopen(url,timeout=45).read()
 im=Image.open(BytesIO(raw));im.thumbnail((width,width))
 im.save(OUT/name,'WEBP',quality=83,method=6)
 return {'file':'assets/'+name,'source':url,'bytes':(OUT/name).stat().st_size}
assets=list(ThreadPoolExecutor(5).map(download,ASSETS.items()))
# Natural Earth is public domain. Simplify and clip to the region, avoiding tile servers.
def simplify(points,epsilon):
 if len(points)<3:return points
 a,b=points[0],points[-1];dx=b[0]-a[0];dy=b[1]-a[1]
 den=dx*dx+dy*dy
 def dist(p):
  t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
  return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
 i=max(range(1,len(points)-1),key=lambda i:dist(points[i]))
 if dist(points[i])>epsilon:return simplify(points[:i+1],epsilon)[:-1]+simplify(points[i:],epsilon)
 return [a,b]
def clip(poly):
 for axis,edge,greater in [(0,7.4,True),(0,11.3,False),(1,46.3,True),(1,48.8,False)]:
  if not poly:return []
  result=[];prev=poly[-1];pin=prev[axis]>=edge if greater else prev[axis]<=edge
  for cur in poly:
   cin=cur[axis]>=edge if greater else cur[axis]<=edge
   if cin!=pin:
    t=(edge-prev[axis])/(cur[axis]-prev[axis]);result.append([prev[0]+t*(cur[0]-prev[0]),prev[1]+t*(cur[1]-prev[1])])
   if cin:result.append(cur)
   prev,pin=cur,cin
  poly=result
 return poly
country_url='https://raw.githubusercontent.com/datasets/geo-countries/main/data/countries.geojson'
cache=ROOT/'.cache';cache.mkdir(exist_ok=True)
country_file=cache/'countries.geojson'
if not country_file.exists():
 if Path('/tmp/swiss-countries.geojson').exists():country_file.write_bytes(Path('/tmp/swiss-countries.geojson').read_bytes())
 else:country_file.write_bytes(urlopen(country_url,timeout=60).read())
countries=json.loads(country_file.read_bytes())
output={'countries':[],'lakes':[],'attribution':'Natural Earth · Public Domain','sources':['https://www.naturalearthdata.com/','https://github.com/datasets/geo-countries']}
for f in countries['features']:
 p=f['properties'];name=p.get('name',p.get('ADMIN',''))
 if name not in ['Switzerland','Germany','Austria','Liechtenstein']:continue
 geom=f['geometry'];polys=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
 rings=[]
 for poly in polys:
  ring=simplify(poly[0],0.0014)
  if len(ring)>3:rings.append([[round(x,5),round(y,5)] for x,y in ring])
 output['countries'].append({'name':name,'rings':rings})
lakes_url='https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_lakes.geojson'
lake_file=cache/'lakes.geojson'
if not lake_file.exists():lake_file.write_bytes(urlopen(lakes_url,timeout=45).read())
lakes=json.loads(lake_file.read_bytes())
for f in lakes['features']:
 geom=f.get('geometry');p=f['properties']
 if not geom:continue
 polys=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
 rings=[]
 for poly in polys:
  if not any(8.55<x<10.1 and 47.25<y<47.85 for x,y in poly[0]):continue
  ring=clip(simplify(poly[0],0.00055))
  if len(ring)>3:rings.append([[round(x,5),round(y,5)] for x,y in ring])
 if rings:output['lakes'].append({'name':p.get('name',p.get('name_en','See')),'rings':rings})
(OUT/'geography.json').write_text(json.dumps(output,separators=(',',':')),encoding='utf8')
(OUT/'sources.json').write_text(json.dumps({'images':assets,'geography':output['sources']+[lakes_url]},indent=2),encoding='utf8')
print(json.dumps({'images':assets,'countries':[x['name'] for x in output['countries']],'lakes':[x['name'] for x in output['lakes']]},indent=2))
