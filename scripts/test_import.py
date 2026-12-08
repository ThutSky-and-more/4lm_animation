"""Small meaningful end-to-end checks for GTFS service dates and discontinuities."""
import unittest,tempfile,zipfile,csv,io,subprocess,sys,json
from pathlib import Path
from pack_timetable import pack,unpack
ROOT=Path(__file__).resolve().parents[1]
class ImportTest(unittest.TestCase):
 def test_service_calendar_sparse_sequences_and_reentry(self):
  with tempfile.TemporaryDirectory() as td:
   archive=Path(td)/'fixture.zip';out=Path(td)/'result.json'
   files={
    'agency.txt':[['agency_id','agency_name'],['a','Test']],
    'routes.txt':[['route_id','agency_id','route_short_name','route_type'],['r','a','S1','2']],
    'calendar.txt':[['service_id','monday','tuesday','wednesday','thursday','friday','saturday','sunday','start_date','end_date'],['valid',1,1,1,1,1,1,1,'20260101','20261231'],['extra',0,0,0,0,0,0,0,'20260101','20261231']],
    'calendar_dates.txt':[['service_id','date','exception_type'],['valid','20261208',2],['extra','20261208',1]],
    'stops.txt':[['stop_id','stop_name','stop_lon','stop_lat'],['A','A',9,47.5],['B','B',9.1,47.5],['X','Outside',7,47.5],['C','C',9.2,47.5],['D','D',9.3,47.5]],
    'trips.txt':[['route_id','service_id','trip_id','trip_headsign','trip_short_name'],['r','valid','removed','D','1'],['r','extra','added','D','2']],
    'stop_times.txt':[['trip_id','arrival_time','departure_time','stop_id','stop_sequence'],['removed','10:00:00','10:00:00','A',1],['removed','10:10:00','10:10:00','B',2],['added','25:00:00','25:00:00','A',10],['added','25:10:00','25:11:00','B',20],['added','25:20:00','25:20:00','X',30],['added','25:30:00','25:30:00','C',40],['added','25:40:00','25:40:00','D',50]]}
   with zipfile.ZipFile(archive,'w') as z:
    for name,rows in files.items():
     s=io.StringIO();csv.writer(s).writerows(rows);z.writestr(name,s.getvalue())
   subprocess.run([sys.executable,str(ROOT/'scripts/import_gtfs.py'),'--date','2026-12-08','--feed','Test='+str(archive),'--output',str(out)],check=True,capture_output=True)
   d=json.loads(out.read_bytes());self.assertEqual(len(d['trips']),2)
   self.assertEqual([[d['stops'][e[0]][0] for e in t[2]] for t in d['trips']],[['A','B'],['C','D']])
   self.assertEqual(d['trips'][0][2][0][1],25*3600)
   self.assertEqual(unpack(pack(d))['trips'],d['trips'])
if __name__=='__main__':unittest.main()
