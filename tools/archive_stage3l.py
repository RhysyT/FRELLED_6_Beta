"""Retain preflight success/refusal/recovery evidence and check the refusal text."""
import json
from pathlib import Path
import shutil

REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing/Stage3L'
OUT=REPO/'docs/phase6-installation/stage3l/evidence'
OUT.mkdir(exist_ok=True)
job=ROOT/'Jobs/l-w_l3hgiy'
r=json.loads((job/'receipt.json').read_text())
assert r['passed'] and set(r['phases'])=={'first','missing','reopen','cycle','removed'}
assert all(row['passed'] and all(row['checks'].values()) for row in r['phases'].values())
for phase in ('first','reopen'):assert r['phases'][phase]['tree_empty'] and r['phases'][phase]['exit_code']==0
failure=(job/'missing-dependency.log').read_text(encoding='utf-8')
assert 'Required package is missing: scipy' in failure and 'Traceback' not in failure and 'Read blend:' not in failure
for name in ('receipt.json','WINDOWS_STAGE3L_PREFLIGHT_REPORT.txt','first-viewer.png','reopen-viewer.png','missing-dependency.log'):
    shutil.copyfile(job/name,OUT/name)
for name in ('windows-x64-r2','linux-x64-r1'):
    shutil.copyfile(ROOT/'Results'/(name+'.json'),OUT/(name+'.json'))
w=json.loads((ROOT/'FRELLED_Windows_Stage3L_Harness_r2/manifest.json').read_text())
l=json.loads((ROOT/'FRELLED_Linux_Stage3L_Preflight_r1/manifest.json').read_text())
assert w['files']==l['files']
shutil.copyfile(ROOT/'FRELLED_Linux_Stage3L_Preflight_r1/manifest.json',OUT/'linux-manifest.json')
summary=dict(passed=True,phase_assertions={p:len(v['checks']) for p,v in r['phases'].items()},
    identical_harness_files=len(l['files']),readable_refusal_without_traceback=True,
    checked_metadata_files=r['checked_metadata_files'],scope='Windows dependency preflight/refusal/recovery. Native Linux pending.')
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
print(json.dumps(summary))
