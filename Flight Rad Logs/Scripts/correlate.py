"""Correlate FR24 CSV with JSON RadiaCode tracks. No network access."""
import argparse, bisect, csv, datetime, hashlib, json, math, statistics, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys
UI=ROOT.parent/'Interface'
sys.path.insert(0,str(UI))
sys.path.insert(0,str(ROOT/'Scripts'))
import layout
from layout import render
from devices import sample_id, catalog_devices, device_name, tufty, covered, median_text, height_bands
KNOWLEDGE=ROOT.parent/'knowledge'

from reports import generate
from knowledge import publish
P, R, V = (ROOT / s for s in ('Processed','Reports','Visualizations'))
FIELDS = ('flight_id device device_altitude_m timing_quality position_quality timestamp_utc latitude longitude altitude_ft altitude_m ground_speed_kt '
          'heading_deg vertical_speed_fpm dose_rate_usvh count_rate_cps cumulative_dose_usv '
          'flight_phase elapsed_seconds telemetry_interpolated telemetry_gap_seconds '
          'clock_offset_seconds data_quality dose_rate_raw count_rate_raw source marker_index '
          'original_utc gps_distance_km gps_lat gps_lon integrated_seconds temperature_raw').split()

def utc(t):
    return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat().replace('+00:00','Z')

def save(path, rows, fields=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf8') as out:
        writer=csv.DictWriter(out,fieldnames=fields or list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

def inputs(sub,ext):
    seen=set()
    folders=[ROOT/'Raw'/sub]
    if sub in ('RadiaCode','Flight Telemetry'):
        folders.append(KNOWLEDGE/('tracks' if sub=='RadiaCode' else 'telemetry'))
    for folder in folders:
        for f in sorted(p for p in folder.glob('*') if p.suffix.lower()=='.'+ext):
            h=hashlib.sha256(f.read_bytes()).hexdigest()
            if h not in seen:
                seen.add(h)
                yield f

def aircraft(f):
    points={}
    with f.open(encoding='utf-8-sig') as stream:
        for r in csv.DictReader(stream):
            t=int(r['Timestamp'])
            if utc(t)!=r['UTC']:
                raise ValueError(f'{f.name} inconsistent UTC at {t}')
            lat,lon=map(float,r['Position'].split(','))
            pt=(lat,lon,float(r['Altitude']),float(r['Speed']),float(r['Direction']))
            if t in points and points[t]!=pt:
                raise ValueError(f'{f.name} conflicting timestamp {t}')
            points[t]=pt
    ts=sorted(points)
    if len(ts)<2:
        raise ValueError(f'{f.name} requires at least two points')
    return ts, points

def position(track,t,limit):
    ts,pts=track
    i=bisect.bisect_left(ts,t)
    exact=t in pts
    if not exact and (i==0 or i==len(ts)):
        return {}
    a,b=ts[max(i-1,0)],ts[max(i,1)]
    if exact and i+1<len(ts) and t-a>limit:
        a,b=t,ts[i+1]
    gap=b-a
    result=dict(telemetry_gap_seconds=0 if exact else gap,telemetry_interpolated=False)
    if gap>limit and not exact:
        return result
    x,y=pts[a],pts[b]
    frac=(t-a)/gap
    lat,lon,alt,speed,hdg=[u+frac*(v-u) for u,v in zip(x,y)]
    def angle(k):
        return x[k]+frac*((y[k]-x[k]+180)%360-180)
    vs=round(60*(y[2]-x[2])/gap,2) if gap<=limit else None
    phase=('ground' if alt==0 and speed<100 else 'unknown' if vs is None else
           'ascent' if vs>300 else 'descent' if vs< -300 else 'cruise')
    result.update(latitude=round(lat,7),longitude=round((angle(1)+180)%360-180,7),
                  altitude_ft=round(alt,2),altitude_m=round(alt*.3048,2),
                  ground_speed_kt=round(speed,2),heading_deg=round(angle(4)%360,2)%360,
                  vertical_speed_fpm=vs,flight_phase=phase,telemetry_interpolated=not exact)
    return result

def distance(m,p):
    lat=math.radians(m['lat'])
    other=math.radians(p['latitude'])
    h=math.sin((lat-other)/2)**2+math.cos(lat)*math.cos(other)*math.sin(math.radians(m['lon']-p['longitude'])/2)**2
    return round(12742*math.asin(min(1,math.sqrt(h))),3)

def correlate(fid,track,events,c):
    rows=[]
    total=seconds=0
    prev=None
    prev_dose=None
    for t,name,i,m in sorted(events):
        p=position(track,t,c['max_telemetry_gap'])
        flags=[]
        if 'latitude' not in p:
            flags.append('telemetry_gap')
        elif 'lat' in m and 'lon' in m:
            p['gps_distance_km']=distance(m,p)
            if p['gps_distance_km']>10:
                flags.append('gps_disagreement')
        badge=m.get('tufty',False)
        if badge:flags.append('tufty_receipt_bound')
        dose=1 if badge else c['dose_to_usvh'].get(name)
        count=1 if badge else c['count_to_cps'].get(name)
        rate=m['doseRate']*dose if dose and m['doseRate'] is not None else None
        if not dose: flags.append('dose_units_unknown')
        if not count: flags.append('count_units_unknown')
        if prev:
            dt=t-prev[0]
            if dt==0: flags.append('duplicate_time')
            if dt>c['max_radiation_gap'] or prev[1]!=name:
                flags.append('recording_break')
        if rate is not None:
            if prev_dose and prev_dose[1]==name:
                delta=t-prev_dose[0]
                if 0<delta<=c['max_radiation_gap']:
                    total+=delta*(rate+prev_dose[2])/7200
                    seconds+=delta
            prev_dose=t,name,rate
        prev=t,name,rate
        rows.append(dict(p,temperature_raw=m.get('temp'),device=m.get('device','RadiaCode'),device_altitude_m=m.get('device_altitude_m'),
            timing_quality=m.get('timing_quality'),position_quality=m.get('position_quality'),gps_lat=m.get('lat'),gps_lon=m.get('lon'),flight_id=fid,timestamp_utc=utc(t),source=name,marker_index=i,
            original_utc=utc(m['date']),elapsed_seconds=t-track[0][0],clock_offset_seconds=t-m['date'],
            dose_rate_raw=m['doseRate'],count_rate_raw=m['countRate'],dose_rate_usvh=rate,
            count_rate_cps=m['countRate']*count if count and m['countRate'] is not None else None,
            cumulative_dose_usv=round(total,9) if rate is not None else None,
            integrated_seconds=seconds if rate is not None else None,data_quality='|'.join(flags) or 'ok'))
    return rows

def run():
    c=json.loads((ROOT/'Scripts/config.yaml').read_text())
    manifest=json.loads((KNOWLEDGE/'flights.json').read_text())
    catalog=catalog_devices(KNOWLEDGE,manifest)
    for entry in manifest:c['routes'].setdefault(entry['flight_id'],entry['route'])
    local=ROOT/'Raw/settings.json'
    if local.is_file():
        for key,value in json.loads(local.read_text()).items():
            if isinstance(value,dict):c[key].update(value)
            else:c[key]=value
    flights={}
    for f in inputs('Flight Telemetry','csv'):
        if f.stem in flights and KNOWLEDGE in f.parents:continue
        if f.stem in flights: raise ValueError('Duplicate flight ID '+f.stem)
        flights[f.stem]=aircraft(f)
    if not flights: raise ValueError('No telemetry found')
    for factors in ('count_to_cps','dose_to_usvh'):
        if any(not math.isfinite(x) or x<=0 for x in c[factors].values()):raise ValueError('Conversion factors must be positive')
    groups={k:[] for k in flights}
    audit=[]
    inventory=[]
    seen=set()
    journal_rows={}
    issues=[]
    sources=[*inputs('RadiaCode','rctrk'),*inputs('Tufty','csv')]
    for f in sources:
        n=f.name
        if n in seen and KNOWLEDGE in f.parents:continue
        if n in seen: raise ValueError('Duplicate recording name '+n)
        seen.add(n)
        badge=f.suffix.lower()=='.csv'
        alias=c.get('device_labels',{}).get(n)
        j={} if badge else json.loads(f.read_text(encoding='utf-8-sig'))
        device=device_name(j,alias) if alias or not badge else 'Tufty'
        if KNOWLEDGE in f.parents:
            device=catalog[f.stem]
        elif device in catalog.values():
            raise ValueError('Choose a private device label distinct from the shared catalog')
        markers=tufty(f,journal_rows,issues,device) if badge else j['markers']
        if not markers:continue
        if not badge:
            for m in markers:
                if not isinstance(m.get('date'),(int,float)) or not math.isfinite(m['date']):raise ValueError(f'{n}: invalid UTC')
                temp=m.get('temp')
                if temp is not None and (type(temp) not in (int,float) or not math.isfinite(temp)):
                    raise ValueError(f'{n}: invalid temperature')
                for field in ('countRate','doseRate'):
                    value=m.get(field)
                    if value is None or not math.isfinite(value) or value<0:raise ValueError(f'{n}: invalid {field}')
        for m in markers:m['device']=device
        offset=c['clock_offsets'].get(n,0)
        times=sorted(m['date']+offset for m in markers)
        overlaps={k:bisect.bisect_right(times,ts[-1])-bisect.bisect_left(times,ts[0]) for k,(ts,_) in flights.items()}
        candidates=[k for k,v in overlaps.items() if v]
        fid=c['assign_tracks'].get(n)
        if n in c['exclude_tracks']: status='excluded'
        elif fid: status='manual'
        elif KNOWLEDGE in f.parents and f.stem in candidates:
            fid=f.stem
            status='catalog'
        elif len(candidates)==1 and overlaps[candidates[0]]>=(1 if badge else 20):
            fid=candidates[0]
            status='automatic'
        else: status='review' if candidates else 'no_overlap'
        if status=='excluded':fid=None
        if fid and fid not in flights:raise ValueError(f'{n}: unknown assigned flight')
        used=0
        for i,m in enumerate(markers):
            t=m['date']+offset
            inside=fid and flights[fid][0][0]<=t<=flights[fid][0][-1]
            if inside:
                groups[fid].append((t,n,m.get('line',i),m))
                used+=1
            audit.append(dict(source=n,device=device,marker_index=m.get('line',i),original_utc=utc(m['date']),timestamp_utc=utc(t),
                              flight_id=fid if inside else '',status='paired' if inside else 'outside_window' if fid else status,
                              dose_rate_raw=m['doseRate'],count_rate_raw=m['countRate']))
        inventory.append(dict(source=n,device=device,sv=j.get('sv'),markers=len(times),start_utc=utc(times[0]),end_utc=utc(times[-1]),
            median_interval_s=statistics.median([b-a for a,b in zip(times,times[1:])]) if len(times)>1 else '',
            overlaps=' | '.join(f'{k} ({overlaps[k]})' for k in candidates),decision=status,flight_id=fid,used=used))
    save(P/'Tufty-Issues.csv',issues,['source','line','reason'])
    save(P/'All-Markers.csv',audit,'source device marker_index original_utc timestamp_utc flight_id status dose_rate_raw count_rate_raw'.split())
    if inventory:save(P/'Recording-Inventory.csv',inventory)
    by_device={}
    flight_ids=sorted(flights,key=lambda k:flights[k][0][0])
    labels=sorted({m['device'] for events in groups.values() for _,_,_,m in events})
    for device in labels:
        by_device[device]={fid:correlate(fid,flights[fid],[x for x in groups[fid] if x[3]['device']==device],c) for fid in flight_ids}
    results={fid:sorted((r for group in by_device.values() for r in group[fid]),key=lambda r:r['elapsed_seconds']) for fid in flight_ids}
    layout.configure(labels)
    export(results,flights,inventory,c)
    if len(labels)>1:
        for label,group in by_device.items():
            layout.select(label)
            export(group,flights,[i for i in inventory if i['device']==label],c)
        layout.select(None)

def clock_check(track,rows,c):
    # Estimate along-track lag using high-speed points and local aircraft velocity.
    lags=[]
    for r in rows:
        if r.get('ground_speed_kt',0)<200 or r.get('gps_distance_km',999)>10: continue
        t=track[0][0]+r['elapsed_seconds']
        a,b=[position(track,t+d,c['max_telemetry_gap']) for d in (-5,5)]
        if 'latitude' not in a or 'latitude' not in b: continue
        k=math.cos(math.radians(r['latitude']))
        vx=(b['longitude']-a['longitude'])*k/10
        vy=(b['latitude']-a['latitude'])/10
        if vx*vx+vy*vy>1e-7:
            lags.append(((r['gps_lon']-r['longitude'])*k*vx+(r['gps_lat']-r['latitude'])*vy)/(vx*vx+vy*vy))
    return round(statistics.median(lags),2) if len(lags)>=20 else None

def map_source():
    scripts=ROOT/'Scripts'
    shapes=[]
    for state in json.loads((scripts/'us-states.json').read_text())['features']:
        geometry=state['geometry']
        polygons=geometry['coordinates']
        if geometry['type']=='Polygon':
            polygons=[polygons]
        def bounds(poly):
            xs,ys=zip(*poly[0])
            return min(xs),min(ys),max(xs),max(ys)
        def area(box):
            x,y,X,Y=box
            return (X-x)*(Y-y)
        x,y,X,Y=max(map(bounds,polygons),key=area)
        shapes.append([state['id'],polygons,[(x+X)/2,(y+Y)/2]])
    source=(scripts/'route-map.js').read_text()
    return source.replace('STATE_DATA',json.dumps(shapes,separators=(',',':'))).replace('MAP_LICENSE',(scripts/'Map-License.txt').read_text())

def export(results,flights,inventory,c):
    out=layout.current_root()
    P,R,V=(out/name for name in ('Processed','Reports','Visualizations'))
    mixed=layout.mixed()
    summary=[]
    charts=[]
    allrows=[]
    notes=R/'Individual Flight Reports'
    notes.mkdir(parents=True,exist_ok=True)
    V.mkdir(exist_ok=True)
    if out!=ROOT:
        (out/'Scripts').mkdir(exist_ok=True)
        (out/'Scripts/Map-License.txt').write_bytes((ROOT/'Scripts/Map-License.txt').read_bytes())
    report=['# Flight radiation analysis','',
        f'{sum(bool(r) for r in results.values())} of {len(results)} flights have in-window readings. '
        f'{sum(len(r) for r in results.values()):,} of {sum(i["markers"] for i in inventory):,} markers fall in paired windows.','',
        '| Flight | Route | Readings | Located | Gaps | Sampled time¹ |','|---|---|---:|---:|---:|---:|']
    method=f"""## Reading the results

¹ Sampled time sums consecutive intervals of at most {c['max_radiation_gap']} seconds within each recording, divided by the full telemetry duration. Marker counts can greatly overstate coverage. Gaps count readings with no supported aircraft position.

Flight times include taxi and stops. Aircraft coordinates come from telemetry. Linear interpolation stops at {c['max_telemetry_gap']} seconds. GPS disagreement above 10 km is flagged. Along-track timing estimates may include GPS lag and are diagnostic only. See the summary CSV for clock checks.

Raw rates retain the export scale. Blank normalized fields indicate unverified units. Compare raw dose values only within a recording. Dose integration uses trapezoids over sampled intervals with configured units, including intervals without aircraft positions. It omits breaks and is never extrapolated to a full flight.

Reported altitude can be barometric. Flight phases are estimates. Sensor averaging, geographic latitude, solar activity and atmospheric shielding complicate comparisons. The detector misses parts of the cosmic field, particularly neutrons. These readings cannot establish total aviation dose. No spectra are present in the marker schema.
"""
    for fid,rows in results.items():
        ts,pts=flights[fid]
        route=c['routes'].get(fid,'')
        located=[r for r in rows if 'latitude' in r]
        sampled=covered(rows,c['max_radiation_gap'])
        coverage=round(100*sampled/(ts[-1]-ts[0]),2)
        lag=None if mixed else clock_check(flights[fid],rows,c)
        s=dict(flight_id=fid,devices=' | '.join(sorted({r['device'] for r in rows})),route=route,start_utc=utc(ts[0]),end_utc=utc(ts[-1]),telemetry_rows=len(ts),
            max_altitude_ft=max(p[2] for p in pts.values()),max_gap_s=max(b-a for a,b in zip(ts,ts[1:])),
            readings=len(rows),located=len(located),interpolated=sum(r['telemetry_interpolated'] for r in located),
            missing_position=len(rows)-len(located),gps_comparisons=sum(r.get('gps_distance_km') is not None for r in rows),gps_disagreements=sum('gps_disagreement' in r['data_quality'] for r in rows),
            sampled_seconds=sampled,coverage_pct=coverage,estimated_residual_seconds=lag,
            integrated_usv=next((r['cumulative_dose_usv'] for r in reversed(rows) if r['cumulative_dose_usv'] is not None),None) if not mixed and all(r['dose_rate_raw'] is None or r['dose_rate_usvh'] is not None for r in rows) else None)
        temps=[r['temperature_raw'] for r in rows if r['temperature_raw'] is not None]
        s.update(temperature_samples=len(temps),temperature_min=min(temps,default=None),
                 temperature_median=statistics.median(temps) if temps else None,temperature_max=max(temps,default=None))
        summary.append(s)
        allrows.extend(rows)
        save(P/'Individual Flights'/f'{fid}.csv',rows,FIELDS)
        report.append(f"| [[{fid}]] | {route} | {len(rows):,} | {len(located):,} | {s['missing_position']} | {coverage}% |")
        displayed=[dict(r,dose_rate_raw=r['dose_rate_usvh'],count_rate_raw=r['count_rate_cps'],cumulative_dose_usv=None) for r in rows] if mixed else rows
        detail=[f'# {fid} · {route}','',f"{utc(ts[0])} to {utc(ts[-1])} · {len(ts):,} telemetry fixes · {s['max_altitude_ft']:,.0f} ft maximum",'']
        if rows:
            detail.extend([', '.join(sorted({r['source'] for r in rows})), '',
                f"{len(rows):,} readings cover {coverage}% of the telemetry window by time. {len(located):,} have aircraft positions, including {s['interpolated']:,} interpolations. Marker GPS comparisons available = {s['gps_comparisons']}. Differences over 10 km = {s['gps_disagreements']}.",'',
                f"Estimated residual timing correction in seconds — {lag if lag is not None else 'insufficient data'}.",
                '', 'Integrated sampled dose unavailable without confirmed units.' if s['integrated_usv'] is None else f"Integrated sampled dose {s['integrated_usv']:.5f} µSv.",'',
                '| Phase | Markers | Median raw dose rate | Median raw count rate |','|---|---:|---:|---:|'])
            for phase in ['ground','ascent','cruise','descent','unknown']:
                subset=[r for r in displayed if r.get('flight_phase')==phase]
                if subset: detail.append(f"| {phase} | {len(subset)} | {median_text(subset,'dose_rate_raw')} | {median_text(subset,'count_rate_raw')} |")
        else: detail.append('Telemetry only. No paired recording. Missing measurements do not indicate zero radiation.')
        if mixed:
            detail=[item.replace('Median raw dose rate','Median µSv/h').replace('Median raw count rate','Median cps').replace('Integrated sampled dose unavailable without confirmed units.','Choose a device for dose integration.') for item in detail]
        (notes/f'{fid}.md').write_text('\n'.join(detail+['',method,'[[Flight Radiation Analysis]]']))
        charts.append(dict(s=s,path=[[pts[t][1],pts[t][0],pts[t][2],t-ts[0]] for t in ts],
            data=[[r.get(k) for k in 'longitude latitude altitude_ft elapsed_seconds dose_rate_raw count_rate_raw flight_phase cumulative_dose_usv timestamp_utc dose_rate_usvh count_rate_cps device device_altitude_m temperature_raw'.split()]+[sample_id(r)] for r in displayed]))
    save(P/'Altitude-Bands.csv',list(height_bands(allrows)),'flight_id lower_ft upper_exclusive_ft devices device_seconds readings mean_dose_rate_usvh n_dose_rate_usvh mean_count_rate_cps n_count_rate_cps'.split())
    save(P/'Combined-Flights.csv',allrows,FIELDS)
    save(P/'Flight-Summary.csv',summary)
    report+=['','## Recording decisions','']+[f"- {i['source']} — {i['decision']}, {i['used']:,} of {i['markers']:,} used. UTC overlaps with {i['overlaps'] or 'no flight'}." for i in inventory]
    report+=['',method,'[Dashboard](../Visualizations/Dashboard.html) · [Map](../Visualizations/Interactive-Radiation-Map.html) · [Flight summary](../Processed/Flight-Summary.csv)']
    (R/'Flight Radiation Analysis.md').write_text('\n'.join(report))
    analysis={fid:[dict(r,dose_rate_raw=r['dose_rate_usvh'],count_rate_raw=r['count_rate_cps']) for r in group] for fid,group in results.items()} if mixed else results
    generate(R,summary,inventory,analysis,method)
    publish(out,summary,allrows)
    maps=map_source()
    template=(ROOT/'Scripts/view.html').read_text().replace('/* ROUTE_MAP */',maps)
    template=render(template,V/'Dashboard.html','Dashboard','dashboard')
    for mode,file in [('compare','Dashboard'),('map','Interactive-Radiation-Map'),('alt','Altitude-vs-Radiation'),('compare','Flight-Comparisons')]:
        (V/(file+'.html')).write_text(template.replace('START_MODE',mode).replace('DATA_HERE',json.dumps(charts,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')).replace('MAX_RAD',str(c['max_radiation_gap'])).replace('GAP_LIMIT',str(c['max_telemetry_gap'])))
    home=(ROOT/'Scripts/home.html').read_text().replace('/* ROUTE_MAP */',maps)
    home=render(home,out/'main.html','Latest flight','home')
    home=home.replace('GAP_LIMIT',str(c['max_telemetry_gap'])).replace('MAX_RAD',str(c['max_radiation_gap']))
    payload=json.dumps(charts,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')
    (out/'main.html').write_text(home.replace('HOME_FLIGHTS',payload))
    print(f'{len(results)} flights, {len(allrows)} paired readings',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--watch',action='store_true')
    args=parser.parse_args()
    previous=None
    while True:
        files=[*inputs('Flight Telemetry','csv'),*inputs('RadiaCode','rctrk'),*inputs('Tufty','csv'),*(ROOT/'Raw').glob('settings.json'),KNOWLEDGE/'devices.json',KNOWLEDGE/'flights.json',ROOT/'Scripts/config.yaml',ROOT/'Scripts/home.html',ROOT/'Scripts/view.html',ROOT/'Scripts/route-map.js',ROOT/'Scripts/us-states.json',ROOT/'Scripts/Map-License.txt',UI/'styles.css',UI/'theme.js',UI/'scales.js',UI/'chart-controls.js']
        state=[(f,f.stat().st_mtime_ns,f.stat().st_size) for f in files]
        if state!=previous:
            try:
                run()
                previous=state
            except (ValueError,KeyError,OSError,IndexError) as e:
                if not args.watch: raise
                print('Waiting for valid input',e,flush=True)
        if not args.watch: break
        time.sleep(10)
