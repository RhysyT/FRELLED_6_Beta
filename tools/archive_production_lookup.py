"""Retain compact integration evidence, leaving raw products outside Git."""
import hashlib
import json
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent/'Beta Release Testing/LI1'
DEST = REPO/'docs/phase6-installation/render-probe/evidence/production-lookup'
reports = {
    'production.json': 'p1/w/production/checks.json',
    'encoding.json': 'e1/w/Stage29 Encoding/checks.json',
    'gui.json': 'g3/w/gui/checks.json',
    'animation.json': 'a1/w/animation/source-animation.json',
    'panel.json': 'u1/w/panel/checks.json',
    'resave.json': 's1/w/resave/checks.json',
}
DEST.mkdir(parents=True, exist_ok=True)
for name, relative in reports.items():
    source = ROOT/relative
    assert json.loads(source.read_text())['passed'], source
    shutil.copyfile(source, DEST/name)
for name, relative in {
    'm33-lookup.png': 'g3/w/gui/m33-lookup.png',
    'viridis-lookup.png': 'g3/w/gui/viridis-lookup.png',
    'clipped-lookup.png': 'g3/w/gui/clipped-lookup.png',
    'panel-normal.png': 'u1/w/panel/normal.png',
    'panel-narrow.png': 'u1/w/panel/narrow.png',
}.items():
    shutil.copyfile(ROOT/relative, DEST/name)
files = [p for p in ROOT.rglob('*') if p.is_file()]
budget = dict(root=str(ROOT), runtime_bytes=sum(p.stat().st_size for p in files),
              runtime_files=len(files), longest_actual_path=max(len(str(p)) for p in files),
              alert_threshold_bytes=5_000_000_000, threshold_exceeded=False,
              retained_evidence_bytes_excluding_budget=sum(p.stat().st_size for p in DEST.iterdir()),
              reports=reports, production_sha256={})
for name in ('lookup_transfer.py', 'geometry.py', 'volumes.py', 'encoding_controls.py', 'panel_help.py'):
    budget['production_sha256'][name] = hashlib.sha256((REPO/'FRELLED 6/viewer'/name).read_bytes()).hexdigest()
assert budget['runtime_bytes'] < budget['alert_threshold_bytes']
(DEST/'budget.json').write_text(json.dumps(budget, indent=2)+'\n')
print(json.dumps({k:v for k,v in budget.items() if k not in ('reports','production_sha256')}, indent=2))
