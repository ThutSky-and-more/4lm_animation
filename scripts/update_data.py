#!/usr/bin/env python3
"""Refresh the frozen GTFS snapshot. Never needs an API key or a backend."""
import argparse,datetime,json,subprocess,sys,gzip
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--date',required=True,type=datetime.date.fromisoformat);p.add_argument('--swiss-zip',type=Path);p.add_argument('--refresh',action='store_true');args=p.parse_args()
cache=ROOT/'.cache/gtfs';cache.mkdir(parents=True,exist_ok=True)
year=args.date.year
# The new Swiss timetable begins on the second Sunday in December.
dec1=datetime.date(year,12,1);second_sunday=dec1+datetime.timedelta(days=(6-dec1.weekday())%7+7)
if args.date>=second_sunday:year+=1
feeds=[
 ('Swiss-geOps',[f'https://data.opentransportdata.swiss/en/dataset/timetable-{year}-gtfs2020/permalink','https://gtfs.geops.de/dl/gtfs_complete.zip'],'https://opentransportdata.swiss/de/terms-of-use/'),
 ('NVBW-Freiburg',['https://www.nvbw.de/fileadmin/user_upload/service/open_data/fahrplandaten_ohne_liniennetz/rbfreiburg.zip'],'https://www.nvbw.de/open-data/fahrplandaten'),
 ('NVBW-Tuebingen',['https://www.nvbw.de/fileadmin/user_upload/service/open_data/fahrplandaten_ohne_liniennetz/rbtuebingen.zip'],'https://www.nvbw.de/open-data/fahrplandaten')]
inputs=[];info={}
for name,urls,terms in feeds:
 dest=cache/(name+'.zip');used=urls[-1]
 if name=='Swiss-geOps' and args.swiss_zip:dest=args.swiss_zip;used='https://opentransportdata.swiss/'
 elif args.refresh or not dest.exists():
  errors=[]
  for url in urls:
   try:
    print('Download',name,url,flush=True)
    temp=dest.with_suffix('.download')
    with urlopen(url,timeout=90) as response,open(temp,'wb') as output:
     while block:=response.read(1024*1024):output.write(block)
    temp.replace(dest);used=url;break
   except Exception as error:errors.append(str(error));print('Unavailable:',error,flush=True)
  else:raise RuntimeError(f'{name}: '+', '.join(errors))
 inputs.extend(['--feed',name+'='+str(dest)]);info[name]={'url':used,'termsUrl':terms}
subprocess.run([sys.executable,str(ROOT/'scripts/import_gtfs.py'),'--date',args.date.isoformat(),*inputs],check=True)
path=ROOT/'dist/assets/timetable.json';data=json.loads(path.read_bytes())
for source in data['sources']:
 source.update(info[source['name']]);source['retrievedDate']=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
with gzip.GzipFile(str(path)+'.gz','wb',compresslevel=9,mtime=0) as f:f.write(path.read_bytes())
meta={k:v for k,v in data.items() if k not in ['stops','routes','trips']};meta.update({'journeySections':len(data['trips']),'stops':len(data['stops']),'routes':len(data['routes'])})
(ROOT/'dist/assets/timetable.meta.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
subprocess.run([sys.executable,str(ROOT/'scripts/pack_timetable.py'),str(path)],check=True)
print('Snapshot updated:',args.date,flush=True)
