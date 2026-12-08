#!/usr/bin/env python3
"""Pack GTFS service-day journeys for the 4 Länder Mobil region. No dependencies.

Usage: python scripts/import_gtfs.py --date 2026-12-08 --feed NAME=feed.zip ...
Coordinates describe stop-to-stop interpolation, not measured vehicle positions.
"""
import argparse,csv,io,json,zipfile,datetime,collections,bisect,gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
# Broad network extent based on the official S-Bahn Bodensee network, not a fare boundary.
BOUNDS=(8.30,46.94,10.42,48.18)
def sec(s):
 if not s:return None
 h,m,s=map(int,s.split(':'));return h*3600+m*60+s
def mode(t):
 t=int(t)
 if t in (4,1000,1200) or 1000<=t<1100:return 2
 if t in (0,1,2,5,6,7) or 100<=t<200 or 400<=t<500 or 900<=t<1000 or 1300<=t<1500:return 0
 if t==3 or 700<=t<900 or t==200 or 200<=t<300:return 1
 return None
def read(z,name):
 matches=[n for n in z.namelist() if n.endswith('/'+name) or n==name]
 if not matches:return iter(())
 return csv.DictReader(io.TextIOWrapper(z.open(matches[0]),encoding='utf-8-sig',newline=''))
def active_services(z,date):
 d=date.strftime('%Y%m%d');weekday=date.strftime('%A').lower();active=set()
 for r in read(z,'calendar.txt'):
  if r.get('start_date','')<=d<=r.get('end_date','') and r.get(weekday)=='1':active.add(r['service_id'])
 for r in read(z,'calendar_dates.txt'):
  if r['date']==d:
   if r['exception_type']=='1':active.add(r['service_id'])
   else:active.discard(r['service_id'])
 return active

def main():
 p=argparse.ArgumentParser();p.add_argument('--date',required=True,type=datetime.date.fromisoformat);p.add_argument('--feed',action='append',required=True);p.add_argument('--output',default=str(ROOT/'dist/assets/timetable.json'));args=p.parse_args()
 stops=[];routes=[];trips=[];sources=[];dedup=set();stop_dedup={};discarded_frequency=0
 for entry in args.feed:
  label,path=entry.split('=',1);z=zipfile.ZipFile(path);active=active_services(z,args.date)
  if not active:raise ValueError(f'{label}: no service for {args.date}; refusing silent empty import')
  agencies={r['agency_id']:r['agency_name'] for r in read(z,'agency.txt')};rmap={}
  for r in read(z,'routes.txt'):
   m=mode(r['route_type'])
   if m is None:continue
   rmap[r['route_id']]=len(routes);routes.append([r.get('route_short_name') or r.get('route_long_name') or 'ÖV',m,agencies.get(r.get('agency_id'),'')])
  smap={}
  for s in read(z,'stops.txt'):
   try:x,y=float(s['stop_lon']),float(s['stop_lat'])
   except (ValueError,KeyError):continue
   if not(BOUNDS[0]<=x<=BOUNDS[2] and BOUNDS[1]<=y<=BOUNDS[3]):continue
   key=(s['stop_name'],round(x,4),round(y,4))
   if key not in stop_dedup:stop_dedup[key]=len(stops);stops.append([s['stop_name'],round(x,5),round(y,5)])
   smap[s['stop_id']]=stop_dedup[key]
  tmap={r['trip_id']:(rmap[r['route_id']],r.get('trip_headsign',''),r.get('trip_short_name','')) for r in read(z,'trips.txt') if r['service_id'] in active and r['route_id'] in rmap}
  # Non-exact frequency services do not have scheduled individual departures.
  freq={r['trip_id'] for r in read(z,'frequencies.txt')};discarded_frequency+=len(freq)
  events=collections.defaultdict(list);outside=collections.defaultdict(list)
  rows=read(z,'stop_times.txt')
  for r in rows:
   tid=r['trip_id'];sid=r['stop_id']
   if tid not in tmap or tid in freq:continue
   if sid not in smap:
    outside[tid].append(int(r['stop_sequence']));continue
   a=sec(r.get('arrival_time')) or sec(r.get('departure_time'));d=sec(r.get('departure_time')) or a
   if a is None or d is None:continue
   events[tid].append((int(r['stop_sequence']),smap[sid],a,d))
  added=0
  for tid,ev in events.items():
   ev.sort();outseq=sorted(outside.get(tid,[]));route,headsign,number=tmap[tid]
   # Split re-entry and long gaps so no invented links cross the region.
   runs=[];run=[]
   for event in ev:
    if run and (bisect.bisect_right(outseq,run[-1][0])<bisect.bisect_left(outseq,event[0]) or event[2]<run[-1][3]):
     if len(run)>=2:runs.append(run)
     run=[]
    run.append(event)
   if len(run)>=2:runs.append(run)
   for run in runs:
    packed=[[e[1],e[2],e[3]] for e in run]
    # Independent feeds may carry the same cross-border trip. Deduplicate by
    # line, mode, rounded stop coordinates, and departure times.
    signature=(routes[route][0],routes[route][1],tuple((round(stops[e[0]][1],3),round(stops[e[0]][2],3),e[2]) for e in packed))
    if signature in dedup:continue
    dedup.add(signature);trips.append([route,headsign,packed,number]);added+=1
  sources.append({'name':label,'file':Path(path).name,'trips':added,'feedInfo':list(read(z,'feed_info.txt'))})
  print(f'{label}: {added} journeys, {len(smap)} stops in region',flush=True)
 # Remove unreferenced routes and stops to keep the static payload compact.
 # Merge identical display routes: geOps has a route_id per vehicle run.
 route_lookup={};route_remap={}
 for i,r in enumerate(routes):
  key=tuple(r)
  if key not in route_lookup:route_lookup[key]=i
  route_remap[i]=route_lookup[key]
 for t in trips:t[0]=route_remap[t[0]]
 used_r=sorted({t[0] for t in trips});used_s=sorted({e[0] for t in trips for e in t[2]});ri={v:i for i,v in enumerate(used_r)};si={v:i for i,v in enumerate(used_s)}
 for t in trips:
  t[0]=ri[t[0]]
  for e in t[2]:e[0]=si[e[0]]
 routes=[routes[i] for i in used_r];stops=[stops[i] for i in used_s]
 trips.sort(key=lambda t:t[2][0][1])
 output={'date':args.date.isoformat(),'bounds':BOUNDS,'timezone':'Europe/Zurich','positionMethod':'linear_between_scheduled_stops','sources':sources,'stops':stops,'routes':routes,'trips':trips,'excludedFrequencyTemplates':discarded_frequency}
 if not trips:raise ValueError('No journeys. Existing data not overwritten.')
 out=Path(args.output);out.parent.mkdir(parents=True,exist_ok=True);tmp=out.with_suffix('.tmp');tmp.write_text(json.dumps(output,ensure_ascii=False,separators=(',',':')));tmp.replace(out)
 with gzip.GzipFile(str(out)+'.gz',mode='wb',compresslevel=9,mtime=0) as f:f.write(out.read_bytes())
 print(f'{len(trips)} journeys, {len(stops)} stops, {len(routes)} routes, {out.stat().st_size:,} bytes',flush=True)
if __name__=='__main__':main()
