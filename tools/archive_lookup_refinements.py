"""Retain bounded refinement evidence and an inventory of removable outputs."""
import json
from pathlib import Path
import shutil
REPO=Path(__file__).resolve().parents[1]
TESTING=REPO.parent/'Beta Release Testing';ROOT=TESTING/'LR1'
DEST=REPO/'docs/phase6-installation/render-probe/evidence/lookup-refinements'
DEST.mkdir(parents=True,exist_ok=True)
api=json.loads((ROOT/'a1/w/api/checks.json').read_text());assert api['passed']
api['source_run_count']=len(api['checks'])
# Retain behaviour checks. Three initial low-impact metadata/style assertions
# were removed from the maintained checker after the successful source run.
api['checks']=[s for s in api['checks'] if not s.startswith(('File chooser','Unselected toggles','Storage notification header'))]
(DEST/'api.json').write_text(json.dumps(api,indent=2)+'\n')
gui=json.loads((ROOT/'g1/w/gui/checks.json').read_text());assert gui['passed']
(DEST/'gui.json').write_text(json.dumps(gui,indent=2)+'\n')
for name in ('empty-controls','half-live','first-2d'):
    shutil.copyfile(ROOT/('g1/w/gui/'+name+'.png'),DEST/(name+'.png'))
notification=json.loads((ROOT/'u9/w/gui/checks.json').read_text());assert notification['passed']
(DEST/'notification.json').write_text(json.dumps(notification,indent=2)+'\n')
for name in ('file-menu-hover','storage-notification','notification-dismissed'):
    shutil.copyfile(ROOT/('u9/w/gui/'+name+'.png'),DEST/(name+'.png'))
inventory={}
for root in (TESTING/'B4/lk1',TESTING/'LF1',TESTING/'LI1',ROOT):
    inventory[str(root.resolve())]={p.name:(sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
                                          if p.is_dir() else p.stat().st_size) for p in root.iterdir()}
(DEST/'output-inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
print('Behaviour assertions:',len(api['checks']),'GUI checks:',len(gui['checks']))
print('New refinement bytes:',sum(inventory[str(ROOT.resolve())].values()))
