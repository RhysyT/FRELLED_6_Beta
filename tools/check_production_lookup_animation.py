"""Reuse the accepted two-frame animation smoke without rewriting old evidence."""
import importlib.util
import json
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
# work_paths imports no Blender, unlike the viewer package itself.
spec = importlib.util.spec_from_file_location('lookup_animation_smoke', REPO/'tools/check_stage3m_source_animation.py')
smoke = importlib.util.module_from_spec(spec); spec.loader.exec_module(smoke)
job = Path(os.environ['FRELLED_WORK_DIR'])/'animation'
job.mkdir(parents=True)
code = smoke.inside(job)
report = json.loads((job/'source-animation.json').read_text())
print(json.dumps(report, indent=2), flush=True)
raise SystemExit(code)
