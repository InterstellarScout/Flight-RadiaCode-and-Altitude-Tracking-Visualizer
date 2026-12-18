import csv, json, sys, tempfile, unittest, zlib, subprocess, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/'Flight Rad Logs/Scripts'
sys.path.insert(0,str(SCRIPTS))
from devices import HEADER,covered,device_name,tufty,height_bands

def journal_row(seq,ms,rate='1.5',count='6'):
    text=f'F0000001,{seq},radiation_fix,2100,2000,100,,{seq}|receipt_bound|{count}|{rate}|gps_sample|{ms}|42.0|-71.0|5000|0||||'
    return f'{text},{zlib.crc32(text.encode()):08x}\n'

class Devices(unittest.TestCase):
    def test_model(self):
        self.assertEqual(device_name({'devices':['RadiaCode-103 #test']}),'RadiaCode-103')
        self.assertEqual(device_name({'devices':['unknown identifier']}),'RadiaCode')
        with self.assertRaises(ValueError):device_name({'devices':['one','two']})

    def test_journal(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.CSV'
            row=journal_row(2,1778671920123,count='')
            p.write_text(HEADER+'\n'+row+row+journal_row(3,'')+'corrupt,00000000\n')
            issues=[]
            m=tufty(p,{},issues)
            self.assertEqual(len(m),1)
            self.assertIsNone(m[0]['countRate'])
            self.assertEqual(m[0]['date'],1778671920.123)
            self.assertEqual(len(issues),2)

    def test_union_and_bands(self):
        rows=[dict(device=d,elapsed_seconds=t,source=d,flight_id='example',altitude_ft=8200,dose_rate_usvh=v,count_rate_cps=None) for t,d,v in [(0,'A',1),(.5,'A',3),(.7,'B',4),(2,'A',None),(3,'B',None),(60,'A',None)]]
        self.assertEqual(covered(rows,10),3)
        band=list(height_bands(rows))[0]
        self.assertEqual(band['mean_dose_rate_usvh'],3)
        self.assertIsNone(band['mean_count_rate_cps'])

    def test_second_source_and_removal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            for d in ['Interface','knowledge','Flight Rad Logs/Scripts','Recording Viewer']:
                shutil.copytree(ROOT/d,base/d,ignore=shutil.ignore_patterns('Raw','__pycache__','Recording Viewer.html'))
            app=base/'Flight Rad Logs'
            raw=app/'Raw/Tufty'
            raw.mkdir(parents=True)
            path=raw/'F0000001.CSV'
            def build():
                subprocess.run([sys.executable,'-B',str(app/'Scripts/correlate.py')],check=True,capture_output=True)
                subprocess.run([sys.executable,'-B',str(base/'Recording Viewer/build.py')],check=True,capture_output=True)
            path.write_text(HEADER+'\n'+journal_row(1,1778671920123)+journal_row(2,1778671921123))
            detector=app/'Raw/RadiaCode/local.rctrk'
            detector.parent.mkdir()
            track={'devices':[{'model':'RC-110-123456'}],
                   'markers':[dict(date=1778671920+i,countRate=10,doseRate=2) for i in range(20)]}
            original=json.dumps(track)
            detector.write_text(original)
            build()
            self.assertEqual(detector.read_text(),original)
            with (app/'Processed/Combined-Flights.csv').open() as stream:
                self.assertEqual(sum(r['device']=='RadiaCode-110' for r in csv.DictReader(stream)),20)
            with (app/'Processed/Combined-Flights.csv').open() as stream:
                data=[r for r in csv.DictReader(stream) if r['device']=='Tufty']
            self.assertEqual(len(data),2)
            self.assertEqual(data[0]['device_altitude_m'],'5000.0')
            self.assertEqual(data[0]['dose_rate_usvh'],'1.5')
            self.assertEqual(data[0]['altitude_ft'],'0.0')
            self.assertEqual(len(list((app/'Devices').glob('*/main.html'))),3)
            for p in [app/'main.html',app/'Reports/Flight Radiation Analysis.html',app/'Visualizations/Dashboard.html',base/'Recording Viewer/Recording Viewer.html']:
                self.assertNotIn('id="deviceScope" disabled',p.read_text())
                self.assertIn('>Tufty</option>',p.read_text())
                self.assertIn('RadiaCode-110',p.read_text())
                self.assertNotIn('RC-110-123456',p.read_text())
            detector.unlink()
            path.unlink()
            build()
            self.assertIn('id="deviceScope" disabled',(app/'main.html').read_text())

    def test_radiacode_exports(self):
        for model in ['101','102','103','103G','110']:
            for label in ['RadiaCode-'+model,'radiacode '+model.lower(),'RC-'+model+'-123456']:
                for metadata in [{'devices':[label]},{'device':label},{'devices':{'model':label}}]:
                    self.assertEqual(device_name(metadata),'RadiaCode-'+model)
        self.assertEqual(device_name({'devices':['RC-110123456']}),'RadiaCode')
