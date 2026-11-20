"""Retain compact follow-up evidence without copying runtime products."""
import json
from pathlib import Path
import shutil
REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing/LF1'
DEST=REPO/'docs/phase6-installation/render-probe/evidence/lookup-followup'
DEST.mkdir(parents=True,exist_ok=True)
for name,relative in {'checks.json':'c1/w/checks/checks.json',
                      'native.json':'n3/w/checks/checks.json','gui.json':'g1/w/gui/checks.json'}.items():
    assert json.loads((ROOT/relative).read_text())['passed']
    shutil.copyfile(ROOT/relative,DEST/name)
for name,relative in {'controls.png':'g1/w/gui/controls.png','dropdown.png':'g1/w/gui/dropdown.png',
                      'file-menu.png':'g2/w/gui/file-menu.png','half.png':'g1/w/gui/half.png'}.items():
    shutil.copyfile(ROOT/relative,DEST/name)
print('Retained follow-up evidence:',sum(p.stat().st_size for p in DEST.iterdir()),'bytes')
delivery=ROOT/'delivery/checks.json'
if delivery.is_file():
    assert json.loads(delivery.read_text())['passed']
    shutil.copyfile(delivery,DEST/'delivery.json')
    build=REPO.parent/'Beta Release Testing/B4/lk1'
    shutil.copyfile(build/'build.json',DEST/'build.json')
    shutil.copyfile(ROOT/'build-budget.json',DEST/'build-budget.json')
    total,longest=0,0
    for root in (ROOT,build):
        for path in root.rglob('*'):
            if path.is_file():total+=path.stat().st_size;longest=max(longest,len(str(path)))
    budget=dict(runtime_output_bytes=total,longest_actual_path=longest,
                alert_threshold_bytes=5_000_000_000,threshold_exceeded=total>5_000_000_000,
                retained_evidence_bytes_excluding_budget=sum(p.stat().st_size for p in DEST.iterdir()))
    (DEST/'budget.json').write_text(json.dumps(budget,indent=2)+'\n')
    print(json.dumps(budget))
