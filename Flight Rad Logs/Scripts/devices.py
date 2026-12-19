"""Device adapters and interval arithmetic. Device names never derive from serials."""
import hashlib, json, math, re, statistics, zlib
from collections import defaultdict

HEADER='session,sequence,kind,elapsed_ms,source_ms,detector_tick_10ms,gps_utc,values,crc32'
MODEL_CODE=r'(?:10[1-9]G?|110|ZERO)'
MODEL=re.compile(r'^\s*(?:radiacode|rc)[\s_-]*('+MODEL_CODE+r')(?![A-Za-z0-9])',re.I)

def catalog_devices(base, manifest):
    # Each registry entry represents one contributed source across one or more flights.
    registry=json.loads((base/'devices.json').read_text())
    expected={x['flight_id']:x['device'] for x in manifest}
    names=set()
    labels={}
    if not isinstance(registry,list):
        raise ValueError('Expected a device registry list')
    for entry in registry:
        if not isinstance(entry,dict) or set(entry)!={'device_name','model','flights'}:
            raise ValueError('Unexpected device registry fields')
        name,model,flights=entry['device_name'],entry['model'],entry['flights']
        if not isinstance(name,str) or not re.fullmatch(r'unit-[0-9a-f]{12}',name) or name in names:
            raise ValueError('Invalid or duplicate device name. Generate one with python3 validate.py --new-device-name')
        names.add(name)
        if not isinstance(flights,list) or not flights:
            raise ValueError('Each device must have at least one flight')
        for fid in flights:
            if not isinstance(fid,str) or fid not in expected or fid in labels or expected[fid]!=model:
                raise ValueError('Unknown, repeated or model-mismatched device assignment')
            labels[fid]=f'{model} {name}'
    if labels.keys()!=expected.keys():
        raise ValueError('Register every contributed flight in knowledge/devices.json')
    return labels


def device_name(track,override=None):
    if override:
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9 _.-]{0,39}',override):
            raise ValueError('Use a short device alias without identifiers')
        return override
    names=track.get('devices') or []
    if isinstance(names,(str,dict)):names=[names]
    if len(names)>1:
        raise ValueError('Ambiguous recording. Split the detector streams or configure a device alias.')
    if names==['Tufty']:return 'Tufty'
    value=names[0] if names else track.get('device','')
    if isinstance(value,dict):value=value.get('model') or value.get('name','')
    m=MODEL.match(str(value))
    return 'RadiaCode-'+m[1].upper() if m else 'RadiaCode'

def number(value):
    if not value:return None
    n=float(value)
    if not math.isfinite(n):raise ValueError('Non-finite measurement')
    return n

def tufty(path,seen,issues,device='Tufty'):
    """Read Utility-Tufty aligned radiation_fix rows only. Preserve split channels."""
    markers=[]
    with path.open('rb') as stream:
        if stream.readline().decode('utf-8-sig').strip()!=HEADER:
            raise ValueError(f'{path.name}: expected a Utility-Tufty flight journal')
        for line_no,line in enumerate(stream,2):
            try:
                raw,crc=line.rstrip(b'\r\n').rsplit(b',',1)
                if len(crc)!=8 or zlib.crc32(raw)!=int(crc,16):
                    raise ValueError('checksum')
                session,seq,kind,_,_,_,_,payload=raw.decode('ascii').split(',')
                if kind!='radiation_fix':continue
                v=payload.split('|')
                if len(v)<9:raise ValueError('short payload')
                if not v[5] or v[1]!='receipt_bound':raise ValueError('missing aligned UTC')
                ms=int(v[5])
                if not 946684800000<=ms<4102444800000:raise ValueError('invalid UTC milliseconds')
                count,dose=map(number,v[2:4])
                if count is None and dose is None:raise ValueError('missing rates')
                if any(x is not None and x<0 for x in (count,dose)):raise ValueError('negative rate')
                m=dict(date=ms/1000,countRate=count,doseRate=dose,device_altitude_m=number(v[8]),
                       timing_quality=v[1],position_quality=v[4],line=line_no,tufty=True)
                if v[6] and v[7]:
                    m.update(lat=number(v[6]),lon=number(v[7]))
                    if abs(m['lat'])>90 or abs(m['lon'])>180:raise ValueError('invalid position')
                key=(device,session,int(seq),ms)
                if key in seen:
                    if seen[key]!=raw:raise ValueError('conflicting duplicate')
                    continue
                seen[key]=raw
                markers.append(m)
            except (ValueError,IndexError,OverflowError) as err:
                issues.append(dict(source=path.name,line=line_no,reason=str(err)))
    return markers

def covered(rows,limit):
    """Union of same-source sampling intervals, counting overlaps once."""
    ends={}
    total=0
    edge=-math.inf
    for row in rows:
        t=row['elapsed_seconds']
        key=(row['device'],row['source'])
        previous=ends.get(key)
        if previous is not None and 0<t-previous<=limit:
            total+=max(0,t-max(edge,previous))
            edge=max(edge,t)
        ends[key]=t
    return round(total,3)

def median_text(rows,key):
    vals=[r[key] for r in rows if r[key] is not None]
    return f'{statistics.median(vals):.3f}' if vals else '—'

def height_bands(rows):
    """One vote per device per UTC second within each 1,000-foot bin."""
    bins=defaultdict(lambda:defaultdict(list))
    for r in rows:
        if r.get('altitude_ft') is None:continue
        band=math.floor(r['altitude_ft']/1000)*1000
        bins[r['flight_id'],band][r['device'],int(r['elapsed_seconds'])].append(r)
    for (flight,band),groups in sorted(bins.items()):
        rec=dict(flight_id=flight,lower_ft=band,upper_exclusive_ft=band+1000,
                 devices=len({k[0] for k in groups}),device_seconds=len(groups),
                 readings=sum(map(len,groups.values())))
        for key in ['dose_rate_usvh','count_rate_cps']:
            values=[]
            for group in groups.values():
                valid=[r[key] for r in group if r[key] is not None]
                if valid:values.append(statistics.mean(valid))
            rec['mean_'+key]=round(statistics.mean(values),6) if values else None
            rec['n_'+key]=len(values)
        yield rec


def sample_id(row):
    # The same observation has the same key in every generated page and device scope.
    identity=[str(row[k]) for k in ('flight_id','device','source','marker_index','original_utc')]
    return hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:24]
