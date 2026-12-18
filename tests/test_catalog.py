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
