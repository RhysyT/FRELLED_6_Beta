"""Retain managed dependency integration results and platform package identities."""
import json
from pathlib import Path
import shutil

REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing/Stage3J'
OUT=REPO/'docs/phase6-installation/stage3j/evidence'
OUT.mkdir(exist_ok=True)
job=ROOT/'Jobs/j-p7xtj5ic'
r=json.loads((job/'receipt.json').read_text())
assert r['passed'] and set(r['phases'])=={'first','reopen','cycle','removed'}
assert all(row['passed'] and all(row['checks'].values()) for row in r['phases'].values())
for phase in ('first','reopen'):assert r['phases'][phase]['tree_empty'] and r['phases'][phase]['exit_code']==0
for name in ('receipt.json','WINDOWS_STAGE3J_MANAGED_REPORT.txt','first-viewer.png','reopen-viewer.png','worker.json'):
    shutil.copyfile(job/name,OUT/name)
for name in ('windows-x64-r2','linux-x64-r1'):
    shutil.copyfile(ROOT/'Results'/(name+'.json'),OUT/(name+'.json'))
w=json.loads((ROOT/'FRELLED_Windows_Stage3J_Harness_r2/manifest.json').read_text())
l=json.loads((ROOT/'FRELLED_Linux_Stage3J_Managed_r1/manifest.json').read_text())
assert w['files']==l['files'] and len(w['packages'])==len(l['packages'])==22
shutil.copyfile(ROOT/'FRELLED_Linux_Stage3J_Managed_r1/manifest.json',OUT/'linux-manifest.json')
summary=dict(passed=True,phase_assertions={p:len(v['checks']) for p,v in r['phases'].items()},
    wheel_count=22,identical_harness_files=len(l['files']),checked_metadata_files=r['checked_metadata_files'],
    scope='Windows managed non-Qt installation, installed startup/reopen, worker, disable/enable and removal. Native Linux pending.')
managed=job/'p/resources/extensions/.local/lib/python3.13/site-packages'
remnants=[str(p.relative_to(managed)) for p in managed.rglob('*') if p.is_file() and
    (p.suffix.lower() in {'.pyd','.dll','.so'} or p.name=='METADATA')]
summary['native_or_metadata_remnants_after_fresh_restart']=remnants
assert not remnants,remnants
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
print(json.dumps(summary))
