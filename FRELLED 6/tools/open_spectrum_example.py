"""Open the M5 reference batch in one Qt window, with a fresh Quick job folder."""
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
examples = ROOT/'work/spectral-plotting/examples'
request = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else examples/'request.json'
output = request.parent/('preview-'+uuid4().hex[:10])
raise SystemExit(subprocess.call([sys.executable, str(ROOT/'viewer/spectrum_worker.py'),
    '--request', str(request), '--output', str(output),
    '--save-mode', 'quick', '--plot-mode', 'graphical']))
