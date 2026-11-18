"""Retain and assess the supplied Linux Stage 3I failure as data."""
import hashlib
import json
from pathlib import Path

REPO=Path(__file__).resolve().parents[1]
data=(REPO.parent/'Beta Release Testing/LINUX_STAGE3I_STARTUP_REPORT.txt').read_bytes()
text=data.decode('ascii')
report,_=json.JSONDecoder().raw_decode(text[text.index('{'):])
root=REPO/'docs/phase6-installation/stage3i/evidence'
assert report['manifest_sha256']==json.loads((root/'linux-x64-r2.json').read_text())['manifest_sha256']
assert report['passed'] is False and set(report['phases'])=={'first'}
first=report['phases']['first']
assert first['passed'] is False and 'runtime remains active' in first['error']
assert first['checks']['supported installed save'] and first['checks']['launcher remembers profile']
assert all(first['checks'].values()) and first['exit_code']==0 and first['tree_empty']
for key in ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'):
    assert report[key] is True
out=root/'linux-r2';out.mkdir(exist_ok=True)
(out/'LINUX_STAGE3I_STARTUP_REPORT.txt').write_bytes(data)
receipt=dict(assessment_passed=True,native_test_passed=False,completed_assertions=len(first['checks']),
    failed_assertion='runtime remains active',reopen_attempted=False,checked_metadata_files=report['checked_metadata_files'],
    report_sha256=hashlib.sha256(data).hexdigest(),manifest_sha256=report['manifest_sha256'])
(out/'assessment.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='ascii')
print(json.dumps(receipt))
