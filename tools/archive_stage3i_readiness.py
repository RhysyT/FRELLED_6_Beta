"""Retain the controlled delayed-start result and current Linux package identity."""
import json
from pathlib import Path
import shutil
import zipfile

REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing/Stage3I'
OUT=REPO/'docs/phase6-installation/stage3i/evidence/followup-r4'
OUT.mkdir(exist_ok=True)
job=ROOT/'Jobs/i-liw_0mgz'
r=json.loads((job/'receipt.json').read_text())
assert r['passed']
summary={}
for phase,row in r['phases'].items():
    assert row['passed'] and row['tree_empty'] and row['exit_code']==0
    observations=row['runtime_observations']
    assert observations[0]['setup'] and not observations[0]['tick']
    assert not observations[-1]['setup'] and observations[-1]['tick']
    assert observations[-1]['elapsed']-observations[0]['elapsed']>=5
    summary[phase]=dict(assertions=len(row['checks']),observations=len(observations),
        first=observations[0],last=observations[-1])
for name in ('receipt.json','WINDOWS_STAGE3I_STARTUP_REPORT.txt','first-viewer.png','reopen-viewer.png','context.json'):
    shutil.copyfile(job/name,OUT/name)
for name in ('windows-x64-r9','linux-x64-r4'):
    shutil.copyfile(ROOT/'Results'/(name+'.json'),OUT/(name+'.json'))
w=json.loads((ROOT/'FRELLED_Windows_Stage3I_Harness_r9/manifest.json').read_text())
l=json.loads((ROOT/'FRELLED_Linux_Stage3I_Installed_r4/manifest.json').read_text())
assert w['files']==l['files']
with zipfile.ZipFile(ROOT.parent/'Packages/FRELLED_Linux_Stage3I_Installed_r4.zip') as z:
    assert {p.split('/')[0] for p in z.namelist()}=={'FRELLED_Linux_Stage3I_Installed_r4'}
shutil.copyfile(ROOT/'FRELLED_Linux_Stage3I_Installed_r4/manifest.json',OUT/'linux-manifest.json')
(OUT/'verification.json').write_text(json.dumps(dict(passed=True,controlled_delayed_setup=True,
    phases=summary,identical_payload_files=len(l['files']),stage_named_zip_root=True),indent=2)+'\n',encoding='ascii')
print(json.dumps(summary))
