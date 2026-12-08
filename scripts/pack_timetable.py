#!/usr/bin/env python3
"""Share repeating stop/time patterns between journeys without losing precision."""
import gzip,json,sys
from pathlib import Path

def pack(data):
 if data.get('format')=='4lm-patterns-v1':return data
 patterns=[];indices={};trips=[]
 for route,headsign,events,number in data['trips']:
  base=events[0][1]
  ev=[[sid,a-base,d-base] for sid,a,d in events]
  key=json.dumps([route,headsign,ev],ensure_ascii=False,separators=(',',':'))
  if key not in indices:indices[key]=len(patterns);patterns.append([route,headsign,ev])
  trips.append([indices[key],base,number])
 return {**data,'format':'4lm-patterns-v1','patterns':patterns,'trips':trips}

def unpack(data):
 if data.get('format')!='4lm-patterns-v1':return data
 trips=[]
 for pi,base,number in data['trips']:
  route,headsign,events=data['patterns'][pi]
  trips.append([route,headsign,[[sid,a+base,d+base] for sid,a,d in events],number])
 return {**data,'trips':trips}

def write(path,data):
 path=Path(path);path.write_text(json.dumps(pack(data),ensure_ascii=False,separators=(',',':')),encoding='utf8')
 with gzip.GzipFile(str(path)+'.gz','wb',compresslevel=9,mtime=0) as f:f.write(path.read_bytes())
 print(f'Packed {path.stat().st_size:,} bytes; gzip {Path(str(path)+".gz").stat().st_size:,} bytes')
if __name__=='__main__':
 path=Path(sys.argv[1]);write(path,json.loads(path.read_bytes()))
