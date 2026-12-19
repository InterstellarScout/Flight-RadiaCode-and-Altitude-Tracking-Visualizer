from pathlib import Path
import sys,shutil,unittest,tempfile,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from validate import validate,BASE

class PrivacyTests(unittest.TestCase):
    def test_clean(self):
        self.assertGreaterEqual(validate(),1)

    def test_reject_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            data=Path(tmp)/'copy'
            shutil.copytree(BASE,data)
            path=next((data/'tracks').glob('*.rctrk'))
            j=json.loads(path.read_text())
            j['markers'][0]['serial_number']='fake'
            path.write_text(json.dumps(j))
            with self.assertRaises(ValueError):validate(data)

    def test_device_registry(self):
        from devices import catalog_devices
        flights=[dict(flight_id='A',device='RadiaCode-110'),dict(flight_id='B',device='RadiaCode-110')]
        first=dict(device_name='unit-123456789abc',model='RadiaCode-110',flights=['A'])
        second=dict(first,device_name='unit-0123456789ab',flights=['B'])
        with tempfile.TemporaryDirectory() as tmp:
            def check(entries):
                (Path(tmp)/'devices.json').write_text(json.dumps(entries))
                return catalog_devices(Path(tmp),flights)
            self.assertNotEqual(*check([first,second]).values())
            self.assertEqual(len(set(check([dict(first,flights=['A','B'])]).values())),1)
            for bad in [dict(second,device_name=first['device_name']),dict(second,device_name='personal'),
                        dict(second,model='Tufty'),dict(second,flights=['A']),dict(second,serial='fake'),
                        dict(second,flights=['C']),dict(second,flights=[])]:
                with self.assertRaises(ValueError):check([first,bad])
            with self.assertRaises(ValueError):check([first])

    def test_optional_temperature(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'data'
            shutil.copytree(BASE,base)
            path=next((base/'tracks').glob('*.rctrk'))
            track=json.loads(path.read_text())
            marker=track['markers'][0]
            for value in [0,-2.5]:
                marker['temp']=value
                path.write_text(json.dumps(track))
                validate(base)
            for value in [True,'private',float('nan'),float('inf'),None]:
                marker['temp']=value
                path.write_text(json.dumps(track))
                with self.assertRaises(ValueError):validate(base)
