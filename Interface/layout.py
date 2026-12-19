"""Shared shell. Device scopes are offline pages, including on file://."""
import hashlib, os
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT=Path(__file__).resolve().parent.parent
FLIGHT=ROOT/'Flight Rad Logs'
LABELS=[]
SCOPE=None

def configure(labels):
    global LABELS,SCOPE
    LABELS=labels
    SCOPE=None

def select(label):
    global SCOPE
    SCOPE=label

def mixed():
    return len(LABELS)>1 and SCOPE is None

def scope_root(label):
    if label is None or len(LABELS)<2:return FLIGHT
    return FLIGHT/'Devices'/hashlib.sha256(label.encode()).hexdigest()[:16]

def current_root():
    return scope_root(SCOPE)

def chart_controls(prefix):
    return f"""<div class="plot-controls" id="{prefix}Controls">
<label id="{prefix}AverageLabel"><input type="checkbox" id="{prefix}Average">Average line</label>
<select id="{prefix}Window" hidden aria-label="Average type"><option value="rolling">60-second rolling</option><option value="overall">Overall average</option></select>
<span id="{prefix}Selection" role="status">Select a dot to inspect or hide it.</span>
<button id="{prefix}Hide" type="button" disabled>Mark outlier</button>
<label><input id="{prefix}Toggle" type="checkbox" checked><span id="{prefix}Count">Hide marked outliers</span></label>
<details><summary>Outlier file</summary><button id="{prefix}Save" type="button">Download copy</button>
<label>Load file<input id="{prefix}Load" type="file" accept=".json"></label></details>
<small class="marks-status" role="status"></small></div>"""

def render(template,page,active,style):
    root=current_root()
    viewer=style=='viewer'
    def link(target):
        return quote(os.path.relpath(target,page.parent))
    links=[]
    for label,target in [('Latest flight',root/'main.html'),('Dashboard',root/'Visualizations/Dashboard.html'),
                         ('Analysis',root/'Reports/Flight Radiation Analysis.html'),
                         ('Knowledge',root/'Reports/Common Knowledge.html'),('Recordings',ROOT/'Recording Viewer/Recording Viewer.html')]:
        attr=' aria-current="page"' if label==active else ''
        links.append(f'<a href="{link(target)}"{attr}>{"Home" if label=="Latest flight" else label}</a>')
    disabled=' disabled' if len(LABELS)<2 else ''
    options=[]
    for label in [None,*LABELS]:
        selected=' selected' if label==SCOPE else ''
        url='' if viewer else link(scope_root(label)/page.relative_to(root))
        options.append(f'<option value="{url}"{selected}>{escape(label or "All devices data")}</option>')
    explanation='Add another device to enable filtering.' if disabled else 'Select a recording source.'
    shell=f"""<body class="{style}"><header class="suite"><div class="suite-inner">
    <div class="brand"><svg viewBox="0 0 36 36" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.3"><circle cx="18" cy="18" r="16" opacity=".45"/><path d="M2 19H10L14 10L19 26L23 15L26 19H34" stroke-linejoin="round"/></svg>Lazy Man's Altitude Tracker</div>
    <div class="suite-links" role="navigation" aria-label="Main">{''.join(links)}</div>
    <label class="device-choice" title="{explanation}">Device <select id="deviceScope"{disabled}>{''.join(options)}</select></label>
    <button id="theme" type="button">Light mode</button></div></header>"""
    if not viewer and len(LABELS)==1:
        shell+='<div class="scope-note">'+escape(LABELS[0])+' · Device selection unlocks when a second device has matched readings.</div>'
    if mixed() and not viewer:
        shell+='<div class="scope-note">All devices · Counts include all paired samples. Coverage combines overlapping intervals once. Charts and medians use verified units only. Choose a device for raw rates or cumulative dose.</div>'
        template=template.replace('Raw export scales are unverified. Compare patterns within each flight only.', 'Only unit-verified samples are shown.').replace('Raw rates have unverified units and cannot establish total radiation exposure.', 'Only unit-verified rates are plotted.').replace('Raw units can differ between recordings. Confirm the export scales before comparing magnitudes.', 'Only unit-verified rates are plotted.')
        template=template.replace('<option value="9">Dose rate · µSv/h</option><option value="10">Count rate · cps</option>','')
        template=template.replace('Cumulative dose requires verified dose-rate units. The current exports have no confirmed conversion. Choose Rate over time to inspect the original measurements.', 'Select a single device for cumulative dose.').replace('Dose rate · raw','Dose rate · µSv/h').replace('Count rate · raw','Count rate · cps').replace('Median raw dose rate','Median µSv/h').replace('Median raw count rate','Median cps').replace('Median raw ','Median ').replace('Integrated sampled dose is unavailable without verified units.','Choose an individual device to inspect sampled dose.')
    css=Path(__file__).with_name('styles.css').read_text()
    script=Path(__file__).with_name('theme.js').read_text()
    if style in ('home','dashboard','viewer'):
        for name in ('scales.js','chart-controls.js'):
            script+='\n'+Path(__file__).with_name(name).read_text()
        for prefix in ('reading','thermal'):
            template=template.replace('<!-- '+prefix+' controls -->',chart_controls(prefix))
    if not viewer:
        script+="""
document.getElementById('deviceScope').onchange=function(){
 const fragment=typeof active==='string'?'#'+active+'/'+(flight.value==='all'?'all':encodeURIComponent(flights[selected].s.flight_id)):window.location.hash;
 window.location.href=this.value+preferences()+fragment
};
"""
    template=template.replace('<title>',"<title>Lazy Man’s Altitude Tracker · ",1)
    return template.replace('<!-- SUITE -->','<style>'+css+'</style>'+shell).replace('/* THEME */',script)
