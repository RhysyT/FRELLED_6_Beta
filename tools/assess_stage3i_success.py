"""Assess supplied Stage 3I ZIP as data and retain only expected evidence."""
import hashlib
import json
from pathlib import Path
import zipfile

REPO=Path(__file__).resolve().parents[1]
OUT=REPO/'docs/phase6-installation/stage3i/evidence/linux-r4'
OUT.mkdir(exist_ok=True)
with zipfile.ZipFile(REPO.parent/'Beta Release Testing/STAGE3IRESULTS.zip') as z:
    names={'LINUX_STAGE3I_STARTUP_REPORT.txt','first-viewer.png','reopen-viewer.png'}
    assert set(z.namelist())==names and z.testzip() is None
    for name in names:(OUT/name).write_bytes(z.read(name))
data=(OUT/'LINUX_STAGE3I_STARTUP_REPORT.txt').read_bytes()
text=data.decode('ascii');r,_=json.JSONDecoder().raw_decode(text[text.index('{'):])
expected=json.loads((OUT.parent/'followup-r4/receipt.json').read_text())
assert r['manifest_sha256']==json.loads((OUT.parent/'followup-r4/linux-x64-r4.json').read_text())['manifest_sha256']
assert r['passed'] and set(r['phases'])=={'first','reopen'}
for phase,row in r['phases'].items():
    assert row['passed'] and row['exit_code']==0 and row['tree_empty']
    assert row['checks']==expected['phases'][phase]['checks']
    assert row['runtime_observations'][-1]['tick'] and not row['runtime_observations'][-1]['setup']
assert all(r[k] for k in ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'))
summary=dict(passed=True,assertions=sum(len(v['checks']) for v in r['phases'].values()),
    checked_metadata_files=r['checked_metadata_files'],report_sha256=hashlib.sha256(data).hexdigest(),
    screenshots={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('*.png')})
(OUT/'assessment.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
print(json.dumps(summary))
