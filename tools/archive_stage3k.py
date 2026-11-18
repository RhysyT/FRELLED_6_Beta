"""Retain the update/reinstall checks, final installed version and file hashes."""
import hashlib
import json
from pathlib import Path
import shutil
import tomllib

REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing/Stage3K'
OUT=REPO/'docs/phase6-installation/stage3k/evidence'
OUT.mkdir(exist_ok=True)
job=ROOT/'Jobs/k-kiy5_x9o'
r=json.loads((job/'receipt.json').read_text())
assert r['passed'] and set(r['phases'])=={'first','updated','removed','reinstalled'}
for phase,row in r['phases'].items():
    assert row['passed'] and all(row['checks'].values())
    if phase!='removed':assert row['tree_empty'] and row['exit_code']==0
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==digest for p,digest in r['protected_files'].items())
installed=job/'p/resources/extensions/frelled_h/frelled_stage3h'
version=tomllib.loads((installed/'blender_manifest.toml').read_text())['version']
assert version=='0.0.2'
for name in ('receipt.json','WINDOWS_STAGE3K_UPDATE_REPORT.txt','first-viewer.png','updated-viewer.png','reinstalled-viewer.png','worker.json'):
    shutil.copyfile(job/name,OUT/name)
for name in ('windows-x64-r1','linux-x64-r1'):
    shutil.copyfile(ROOT/'Results'/(name+'.json'),OUT/(name+'.json'))
w=json.loads((ROOT/'FRELLED_Windows_Stage3K_Harness_r1/manifest.json').read_text())
l=json.loads((ROOT/'FRELLED_Linux_Stage3K_Update_r1/manifest.json').read_text())
assert w['files']==l['files']
shutil.copyfile(ROOT/'FRELLED_Linux_Stage3K_Update_r1/manifest.json',OUT/'linux-manifest.json')
summary=dict(passed=True,phase_assertions={p:len(v['checks']) for p,v in r['phases'].items()},
    protected_file_count=len(r['protected_files']),final_installed_version=version,
    identical_harness_files=len(l['files']),checked_metadata_files=r['checked_metadata_files'],
    scope='Windows extension replacement and reinstall preserve project/profile bytes. Native Linux pending.')
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
print(json.dumps(summary))
