"""Strict allowlist for the shared catalog. Never upload private inputs to validate them."""
import argparse, secrets, sys, csv, datetime, json, math, re
from pathlib import Path

BASE=Path(__file__).resolve().parent/'knowledge'
ID=r'\d{2}\.\d{2}\.\d{2}-[A-Z0-9]{2}\d{1,4}'
sys.path.insert(0,str(BASE.parent/'Flight Rad Logs/Scripts'))
from devices import MODEL_CODE, catalog_devices
MODEL=rf'(?:RadiaCode-{MODEL_CODE}|Tufty)'
KEYS=set('flight_id flight_number route telemetry recording device readings start_utc end_utc'.split())

def require(ok,reason):
    if not ok:raise ValueError(reason)

def number(v):
    return type(v) in (int,float) and math.isfinite(v)

def validate(base=BASE):
    index=json.loads((base/'flights.json').read_text())
    allowed={'flights.json','devices.json'}
    ids=set()
    for item in index:
        require(set(item)==KEYS,'Unexpected manifest fields')
        fid=item['flight_id']
        require(re.fullmatch(ID,fid) and fid not in ids,'Invalid or duplicate flight ID')
        ids.add(fid)
        require(item['flight_number']==fid.split('-')[1],'Incorrect flight number')
        require(re.fullmatch('[A-Z]{3} → [A-Z]{3}',item['route']),'Invalid route')
        require(re.fullmatch(MODEL,item['device']),'Expected a model, without any individual identifier')
        require(item['recording']==fid+'.rctrk' and item['telemetry']==fid+'.csv','Unsafe source name')
        track='tracks/'+item['recording']
        aircraft='telemetry/'+item['telemetry']
        allowed.update([track,aircraft])
        require(not (base/track).is_symlink() and not (base/aircraft).is_symlink(),'Symlink input')
        times=[]
        with (base/aircraft).open() as stream:
            reader=csv.reader(stream)
            require(next(reader)==['Timestamp','UTC','Position','Altitude','Speed','Direction'],'Extra telemetry columns')
            for row in reader:
                t,date,pos,alt,speed,heading=row
                t=int(t)
                require(date==datetime.datetime.fromtimestamp(t,datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'Invalid clock')
                x,y=map(float,pos.split(','))
                require(-90<=x<=90 and -180<=y<=180,'Position outside range')
                require(-2000<=float(alt)<=100000 and 0<=float(speed)<=1500 and 0<=float(heading)<=360,'Invalid telemetry')
                require(not times or t>times[-1],'Unordered fixes')
                times.append(t)
        require(len(times)>=2,'Insufficient telemetry')
        for key,t in [('start_utc',times[0]),('end_utc',times[-1])]:
            require(item[key]==datetime.datetime.fromtimestamp(t,datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'Manifest times differ')
        data=json.loads((base/track).read_text())
        require(set(data)=={'title','devices','markers'} and data['title']==fid and data['devices']==[item['device']],'Unapproved metadata')
        require(len(data['markers'])==item['readings']>0,'Recording count mismatch')
        for m in data['markers']:
            require(set(m)-{'temp'}=={'date','countRate','doseRate'},'Unexpected marker metadata')
            require(all(number(v) and (k=='temp' or v>=0) for k,v in m.items()),'Invalid reading')
            require(times[0]<=m['date']<=times[-1],'Out-of-window point')
    catalog_devices(base,index)
    actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file() and p.name!='.DS_Store'}
    require(actual==allowed,'Unlisted shared files')
    return len(ids)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-device-name',action='store_true',help='Print a random public name without changing files')
    if parser.parse_args().new_device_name:
        existing={entry['device_name'] for entry in json.loads((BASE/'devices.json').read_text())}
        name='unit-'+secrets.token_hex(6)
        while name in existing:name='unit-'+secrets.token_hex(6)
        print(name)
    else:
        print(validate(),'flights passed catalog checks')
