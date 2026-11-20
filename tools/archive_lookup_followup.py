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
