import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import visualize

ROOT = Path(__file__).resolve().parents[1]


class Outliers(unittest.TestCase):
    def test_local_file_roundtrip(self):
        state = dict(version=1, hide=False, marks=['a'*24+':dose'])
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/'.local/outliers.json'
            page = Path(tmp)/'main.html'
            page.write_text('const settings=null/* local outlier settings */;')
            data = json.dumps(state).encode()
            host = '127.0.0.1:8080'
            req = object.__new__(visualize.Viewer)
            req.server = SimpleNamespace(host=host,files={'/main.html':page})
            req.path = '/outliers'
            req.headers = {'Host':host,'Origin':'http://'+host,'Content-Length':str(len(data))}
            req.rfile,req.wfile = io.BytesIO(data),io.BytesIO()
            codes = []
            req.send_response = req.send_error = codes.append
            req.send_header = lambda *_: None
            req.end_headers = lambda: None
            with patch.object(visualize,'SETTINGS',file):
                req.do_POST()
                self.assertFalse(file.exists())
                req.headers['X-Viewer-Token'] = visualize.TOKEN
                req.do_POST()
                self.assertEqual(json.loads(file.read_text()),state)
                req.path = '/main.html'
                req.do_GET()
                self.assertIn(json.dumps(state).encode(),req.wfile.getvalue())
                req.path = '/.local/outliers.json'
                req.do_GET()
                self.assertEqual(codes,[403,204,200,404])
                with self.assertRaises(ValueError):
                    visualize.save_settings(dict(state,marks=['private name']),file)
                self.assertEqual(json.loads(file.read_text()),state)

    @unittest.skipUnless(shutil.which('node'),'Node is optional for offline builds')
    def test_chart_filter(self):
        js = (ROOT/'Interface/chart-controls.js').read_text()
        script = """
const assert=require('node:assert/strict');
const elements={},document={getElementById:id=>elements[id]??={},querySelectorAll:()=>[]};
let channel=4;
const rows=[[0,3],[5,6],[10,90],[70,1]].map(([t,v],i)=>{
 const r=[];r[3]=t;r[4]=v;r[5]=i;r[14]=String(i).padStart(24,'0');return r
});
let shown;
function draw(){shown=controls.filter(rows,channel)}
const controls=chartControls('x',draw);
draw();controls.select(rows[2]);elements.xHide.onclick();
assert.deepEqual(shown.map(r=>r[4]),[3,6,1]);
const saved=snapshotMarks();
elements.xToggle.checked=false;elements.xToggle.onchange();
assert.equal(shown.length,4);assert.equal(marks.size,1);
elements.xToggle.checked=true;elements.xToggle.onchange();
assert.equal(shown.length,3);
channel=5;draw();assert.equal(shown.length,4);
applyMarks(JSON.parse(saved));channel=4;draw();assert.equal(shown.length,3);
assert.deepEqual([...rollingMeans(shown,r=>r[4],r=>r[3],10)],[[0,3,true],[5,4.5,false],[70,1,true]]);
assert.deepEqual([...rollingMeans(rows,r=>r[4],r=>r[3],60)].at(-1),[70,1,false]);
elements.xToggle.checked=false;elements.xToggle.onchange();
controls.select(rows[2]);elements.xHide.onclick();assert.equal(marks.size,0);
"""
        subprocess.run(['node','-e',js+script],check=True)
