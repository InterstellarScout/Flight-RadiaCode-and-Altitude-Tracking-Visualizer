"""Run the local pipeline and refresh both offline viewers."""
from pathlib import Path
import subprocess,sys
ROOT=Path(__file__).resolve().parent
for folder in ['Flight Rad Logs/Raw/'+name for name in ('Tufty','RadiaCode','Flight Telemetry')]+['Recording Viewer/Raw']:
    (ROOT/folder).mkdir(parents=True,exist_ok=True)
for script in ['validate.py','Flight Rad Logs/Scripts/correlate.py','Recording Viewer/build.py']:
    subprocess.run([sys.executable,'-B',str(ROOT/script)],check=True)
print('Open',ROOT/'Flight Rad Logs/main.html')
