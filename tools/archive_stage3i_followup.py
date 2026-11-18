"""Retain r3 follow-up evidence and verify real archive extraction names."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile

REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing'
OUT=REPO/'docs/phase6-installation/stage3i/evidence/followup-r3'
OUT.mkdir(exist_ok=True)
job=ROOT/'Stage3I/Jobs/i-16_3k2bg'
report=json.loads((job/'receipt.json').read_text())
assert report['passed'] and all(r['tree_empty'] and r['exit_code']==0 and r['passed'] for r in report['phases'].values())
for name in ('receipt.json','WINDOWS_STAGE3I_STARTUP_REPORT.txt','first-viewer.png','reopen-viewer.png'):
    shutil.copyfile(job/name,OUT/name)
for name in ('windows-x64-r8','linux-x64-r3'):
    shutil.copyfile(ROOT/'Stage3I/Results'/(name+'.json'),OUT/(name+'.json'))
windows=ROOT/'Stage3I/FRELLED_Windows_Stage3I_Harness_r8'
linux=ROOT/'Stage3I/FRELLED_Linux_Stage3I_Installed_r3'
w=json.loads((windows/'manifest.json').read_text())
l=json.loads((linux/'manifest.json').read_text())
assert w['files']==l['files']
shutil.copyfile(linux/'manifest.json',OUT/'linux-manifest.json')
dest=Path(tempfile.mkdtemp(prefix='extract-',dir=ROOT/'Stage3I/Jobs'))
archive=ROOT/'Packages/FRELLED_Linux_Stage3I_Installed_r3.zip'
with zipfile.ZipFile(archive) as z:
    assert {p.split('/')[0] for p in z.namelist()}=={linux.name}
    longest=max(len(str(dest/p)) for p in z.namelist())
    assert longest<240
    z.extractall(dest)
assert [p.name for p in dest.iterdir()]==[linux.name]
assert all(hashlib.sha256((dest/linux.name/p).read_bytes()).hexdigest()==r['sha256'] for p,r in l['files'].items())
receipt=dict(passed=True,windows_assertions=sum(len(r['checks']) for r in report['phases'].values()),
    identical_payload_files=len(l['files']),extracted_folder=linux.name,longest_extracted_path=longest,
    scope='Windows installed startup/reopen and real stage-named ZIP extraction. Native Linux timer follow-up pending.')
(OUT/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='ascii')
print(json.dumps(receipt))
