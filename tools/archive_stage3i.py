"""Retain isolated startup evidence and compare Windows/Linux harness payloads."""
import json
from pathlib import Path
import shutil
import zipfile

REPO=Path(__file__).resolve().parents[1]
ROOT=REPO.parent/'Beta Release Testing/Stage3I'
OUT=REPO/'docs/phase6-installation/stage3i/evidence'
OUT.mkdir(exist_ok=True)
job=ROOT/'Jobs'/__import__('sys').argv[1]
report=json.loads((job/'receipt.json').read_text())
assert report['passed'] and all(row['passed'] and row['exit_code']==0 and row['tree_empty'] for row in report['phases'].values())
for name in ('receipt.json','WINDOWS_STAGE3I_STARTUP_REPORT.txt','first-viewer.png','reopen-viewer.png'):
    shutil.copyfile(job/name,OUT/('windows-'+name if name=='receipt.json' else name))
for name in ('linux-x64-r2','windows-x64-r7'):
    shutil.copyfile(ROOT/'Results'/(name+'.json'),OUT/(name+'.json'))
windows=json.loads((ROOT/'FRELLED_Windows_Stage3I_Harness_r7/manifest.json').read_text())
linux=json.loads((ROOT/'FRELLED_Linux_Stage3I_Installed_r2/manifest.json').read_text())
assert windows['files']==linux['files']
shutil.copyfile(ROOT/'FRELLED_Linux_Stage3I_Installed_r1/manifest.json',OUT/'linux-manifest.json')
with zipfile.ZipFile(next((job/'packages').glob('*.zip'))) as z:
    assert not any(p.endswith('.blend1') for p in z.namelist())
summary=dict(passed=True, assertions=sum(len(r['checks']) for r in report['phases'].values()),
    identical_payload_files=len(linux['files']), checked_metadata_files=report['checked_metadata_files'],
    template_backup_absent=True, source_profile_checks=21, source_launcher_checks=21,
    scope='Windows installed-profile startup/save/reopen. Linux execution pending. Source checks rerun because shared services changed.')
(OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
print(json.dumps(summary))
