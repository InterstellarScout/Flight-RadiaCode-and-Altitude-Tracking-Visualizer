from html import escape as e
from urllib.parse import quote
from devices import median_text
from layout import render

def write(page,title,sub,actions,body):
    html=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · Radiation Log</title><!-- SUITE -->
<main><div class="pagehead"><div><h1>{e(title)}</h1><p>{e(sub)}</p></div><div class="actions">{actions}</div></div>
{body}</main><script>/* THEME */</script></body></html>'''
    page.write_text(render(html,page,'Analysis','analysis'),encoding='utf8')

def stats(items):
    return '<div class="numbers">'+''.join(f'<div class="stat">{label}<strong>{value}</strong></div>' for label,value in items)+'</div>'

def table(title,head,rows):
    return f'<article class="panel"><h2>{title}</h2><div class="scroll"><table><thead><tr>'+''.join(f'<th scope="col">{col}</th>' for col in head)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{cell}</td>' for cell in row)+'</tr>' for row in rows)+'</tbody></table></div></article>'

def generate(folder,summary,inventory,results,method):
    methods='<article class="panel"><h2>How to read the results</h2>'+''.join('<p>'+e(p.lstrip('¹ '))+'</p>' for p in method.strip().split('\n\n')[1:])+'</article>'
    total=lambda key:sum(s[key] for s in summary)
    paired=sum(bool(s['readings']) for s in summary)
    overview=stats([('Flights with readings',f'{paired} / {len(summary)}'),('Paired readings',f'{total("readings"):,}'),('Located',f'{total("located"):,}'),('Missing position',f'{total("missing_position"):,}')])
    flight_rows=[]
    for s in summary:
        fid=s['flight_id'];name=quote(fid,safe='');rows=results[fid]
        pct=s['coverage_pct']
        meter=f'<span class="meter"><span style="width:{pct}%"></span></span>{pct:.2f}%' if rows else 'Telemetry only'
        flight_rows.append([f'<a href="Individual%20Flight%20Reports/{name}.html">{e(fid)}</a>',e(s['route']),f'{len(rows):,}',f'{s["located"]:,}',f'{s["missing_position"]:,}',meter])
        actions=f'<a href="../Flight%20Radiation%20Analysis.html">All reports</a><a href="../../Visualizations/Dashboard.html#map/{name}">Route map</a><a href="../../Processed/Individual%20Flights/{name}.csv" download>Flight CSV</a>'
        body=stats([('Peak altitude',f'{s["max_altitude_ft"]:,.0f} ft'),('Readings',f'{len(rows):,}'),('Located',f'{s["located"]:,}'),('Sampled time',f'{pct:.2f}%' if rows else '—')])
        phase_rows=[]
        for phase in ['ground','ascent','cruise','descent','unknown']:
            group=[r for r in rows if r.get('flight_phase')==phase]
            if group:phase_rows.append([phase.title(),f'{len(group):,}',*[median_text(group,k) for k in ('dose_rate_raw','count_rate_raw')]])
        if phase_rows:
            body+=table('Located readings by flight phase',['Phase','Readings','Median dose rate · raw','Median count rate · raw'],phase_rows)
        if s['temperature_samples']:
            thermal=[]
            for phase in ['ground','ascent','cruise','descent','unknown']:
                group=[r for r in rows if r.get('flight_phase')==phase and r.get('temperature_raw') is not None]
                if group:
                    values=[r['temperature_raw'] for r in group]
                    thermal.append([phase.title(),f'{len(values):,}',f'{min(values):.2f}',median_text(group,'temperature_raw'),f'{max(values):.2f}'])
            body+='<div class="temperature-only">'+table('Temperature by flight phase · raw',['Phase','Samples','Minimum','Median','Maximum'],thermal)
            body+=f'<p>Sensor and units unverified. <a href="../../Visualizations/Dashboard.html#tempTime/{name}">Explore temperature over time</a></p></div>'
        lag=s['estimated_residual_seconds']
        dose=s['integrated_usv']
        body+='<article class="panel"><h2>Data quality</h2>'
        body+=f'<p>{s["telemetry_rows"]:,} aircraft fixes. The longest telemetry gap was {s["max_gap_s"]:,} seconds.</p>'
        if rows:
            body+=f'<p>{s["interpolated"]:,} positions were interpolated. {s["missing_position"]:,} readings lack a position. GPS comparisons available = {s["gps_comparisons"]:,}. Differences over 10 km = {s["gps_disagreements"]:,}.</p>'
            body+='<p>Estimated residual clock offset &nbsp; '+(f'{lag:+.2f} seconds' if lag is not None else 'Insufficient data')+'</p>'
            body+='<p>'+('Integrated sampled dose is unavailable without verified units.' if dose is None else f'Integrated sampled dose {dose:.5f} µSv.')+'</p>'
            body+='<p>Devices &nbsp; '+e(s['devices'])+'</p>'
            body+='<p>Source files &nbsp; '+e(', '.join(sorted({r['source'] for r in rows})))+'</p>'
        else:body+='<p>No paired recording. Missing readings do not indicate zero exposure.</p>'
        body+='</article>'
        write(folder/'Individual Flight Reports'/(fid+'.html'),fid+' · '+s['route'],s['start_utc'].replace('T',' ')+' to '+s['end_utc'].replace('T',' ')+' · UTC',actions,body+methods)
    overview+=table('Flight coverage',['Flight report','Route','Readings','Located','Gaps','Sampled time'],flight_rows)
    temperatures=[[e(s['flight_id']),e(s['route']),f'{s["temperature_samples"]:,}',*[f'{s[k]:.2f}' for k in ('temperature_min','temperature_median','temperature_max')]] for s in summary if s['temperature_samples']]
    if temperatures:
        overview+='<div class="temperature-only">'+table('Temperature · raw, units unverified',['Flight','Route','Samples','Minimum','Median','Maximum'],temperatures)+'</div>'
    audit=[[e(i['source']),e(i['device']),e(i['decision'].replace('_',' ').capitalize()),e(i['overlaps'] or 'None'),f'{i["used"]:,}',f'{i["markers"]:,}'] for i in inventory]
    overview+=table('Recording matches',['Recording','Device','Decision','UTC overlap (readings)','Used','Total'],audit)
    actions='<a href="../Visualizations/Altitude-vs-Radiation.html">Compare altitude</a><a href="../Processed/Flight-Summary.csv" download>Summary CSV</a><a href="../Processed/Altitude-Bands.csv" download>Altitude bands CSV</a>'
    write(folder/'Flight Radiation Analysis.html','Flight radiation analysis',f'{total("readings"):,} of {sum(i["markers"] for i in inventory):,} recorded markers fall inside matched flight windows. Select a flight for its report.',actions,overview+methods)
