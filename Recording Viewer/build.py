"""Build a recording library from local tracks plus correlated aircraft positions."""
from pathlib import Path
import csv, json, sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT/'Interface'),str(ROOT/'Flight Rad Logs/Scripts')]
import layout
from devices import device_name, sample_id

def flight_tracks():
    table=ROOT/'Flight Rad Logs/Processed/Combined-Flights.csv'
    groups={}
    if table.exists():
        with table.open(encoding='utf8') as inp:
            for row in csv.DictReader(inp):
                key=row['flight_id'],row['source'],row['device']
                from datetime import datetime
                point={'sample_id':sample_id(row),'date':datetime.fromisoformat(row['timestamp_utc'].replace('Z','+00:00')).timestamp()}
                for raw,out in [('latitude','lat'),('longitude','lon'),('dose_rate_raw','doseRate'),
                                ('count_rate_raw','countRate'),('altitude_ft','altitude_ft'),
                                ('device_altitude_m','device_altitude_m'),('temperature_raw','temp')]:
                    point[out]=float(row[raw]) if row[raw] else None
                groups.setdefault(key,[]).append(point)
    for (fid,name,dev),markers in groups.items():
        markers.sort(key=lambda point:point['date'])
        yield name,dict(periods=[dict(start=markers[0]['date'],end=markers[-1]['date'])],title=fid+' · '+dev,devices=[dev],markers=markers)

def build():
    items=list(flight_tracks())
    for f in sorted((HERE/'Raw').rglob('*.rctrk')):
        j=json.loads(f.read_text(encoding='utf-8-sig'))
        if j.get('markers'):
            j['devices']=[device_name(j)]
            items.append((f.name,j))
    if not items:raise ValueError('No tracks. Run python3 build.py from the repository root.')
    layout.configure(sorted({j['devices'][0] for _,j in items}))
    data=json.dumps(items,ensure_ascii=True,allow_nan=False,separators=(',',':')).replace('<',r'\u003c')
    path=HERE/'Recording Viewer.html'
    page=layout.render((HERE/'viewer.template').read_text(),path,'Recordings','viewer')
    path.write_text(page.replace('LIBRARY_DATA',data),encoding='utf8')
    print(len(items),'recordings loaded')
if __name__=='__main__':build()
