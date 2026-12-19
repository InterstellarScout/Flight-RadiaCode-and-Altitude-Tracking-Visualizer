"""Build a browsable, local altitude index and a narrow export for agents."""
from collections import defaultdict
from html import escape
from urllib.parse import quote
from layout import render


def publish(out,summary,rows):
    groups=defaultdict(list)
    for r in rows:
        if r.get('altitude_ft') is not None:
            groups[int(r['altitude_ft']//5000)*5000].append(r)
    def band(lower,group):
        n=len(group)
        num=len({r['flight_id'] for r in group})
        devices=len({r['device'] for r in group})
        width=100*n/len(rows)
        return f'<tr><td>{lower:,}–{lower+5000:,} ft</td><td>{num}</td><td>{devices}</td><td><span class="meter"><span style="width:{width:.2f}%"></span></span>{n:,}</td></tr>'
    table=''.join(band(k,v) for k,v in sorted(groups.items()))
    catalog=[]
    for s in summary:
        fid=s['flight_id']
        catalog.append(f'<tr><td><a href="Individual%20Flight%20Reports/{quote(fid,safe="")}.html">{escape(fid)}</a></td><td>{escape(s["route"])}</td><td>{escape(s["devices"] or "—")}</td><td>{s["max_altitude_ft"]:,.0f} ft</td><td>{s["located"]:,}</td></tr>')
    temperature_link='<a class="temperature-only" href="../Visualizations/Dashboard.html#tempAlt/all">Compare temperature by altitude</a>' if any(s['temperature_samples'] for s in summary) else ''
    body=f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Common Knowledge</title><!-- SUITE --><main>
<div class="pagehead"><div><h1>Common Knowledge</h1><p>Aircraft height and detector measurements across flights</p></div>
<div class="actions"><a href="../Visualizations/Altitude-vs-Radiation.html">Compare flights</a>{temperature_link}<a href="../Processed/Altitude-Bands.csv" download>1,000 ft bands CSV</a><a href="../Processed/Combined-Flights.csv" download>All readings CSV</a></div></div>
<article class="panel"><h2>Where we have readings</h2><p>Each row starts at the lower altitude and stops just below the upper one. Marker counts reflect sampling frequency as well as time spent at altitude. Gaps without an aircraft height are excluded.</p>
<div class="scroll"><table><thead><tr><th>Aircraft altitude</th><th>Flights</th><th>Devices</th><th>Readings</th></tr></thead><tbody>{table}</tbody></table></div></article>
<article class="panel"><h2>Flight catalog</h2><div class="scroll"><table><thead><tr><th>Flight</th><th>Route</th><th>Devices</th><th>Peak altitude</th><th>Located</th></tr></thead><tbody>{''.join(catalog)}</tbody></table></div></article>
<article class="panel"><h2>Contribute a flight</h2><p>Match altitude and detector readings by UTC. Keep aircraft altitude separate from GPS altitude, label the model and register a unique random name for each contributed device dataset. Leave unknown conversions blank. Read the repository’s AGENTS.md for the input format and privacy checks.</p>
<p>Raw detector scales can differ. Use only verified units to compare rates. The detector cannot measure total cosmic radiation exposure.</p></article>
</main><script>/* THEME */</script></html>"""
    page=out/'Reports/Common Knowledge.html'
    page.write_text(render(body,page,'Knowledge','analysis'),encoding='utf8')
