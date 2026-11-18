"""Assess the supplied r3 failure as data, retaining its queued-setup observation."""
import hashlib
import json
from pathlib import Path

REPO=Path(__file__).resolve().parents[1]
data=(REPO.parent/'Beta Release Testing/LINUX_STAGE3I_STARTUP_REPORT (1).txt').read_bytes()
text=data.decode('ascii')
r,_=json.JSONDecoder().raw_decode(text[text.index('{'):])
root=REPO/'docs/phase6-installation/stage3i/evidence'
assert r['manifest_sha256']==json.loads((root/'followup-r3/linux-x64-r3.json').read_text())['manifest_sha256']
assert not r['passed'] and set(r['phases'])=={'first'}
first=r['phases']['first']
assert not first['passed'] and 'runtime active before save or reopen verification' in first['error']
assert len(first['checks'])==11 and all(first['checks'].values())
assert first['runtime_observations'][0]['setup'] is True
assert first['runtime_observations'][0]['tick'] is False
assert first['runtime_observations'][0]['load_handler'] is True
assert first['exit_code']==0 and first['tree_empty']
assert all(r[k] for k in ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'))
out=root/'linux-r3';out.mkdir(exist_ok=True)
(out/'LINUX_STAGE3I_STARTUP_REPORT.txt').write_bytes(data)
receipt=dict(assessment_passed=True,native_test_passed=False,completed_assertions=11,
    setup_still_queued=True,save_attempted=False,reopen_attempted=False,
    checked_metadata_files=r['checked_metadata_files'],report_sha256=hashlib.sha256(data).hexdigest())
(out/'assessment.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='ascii')
print(json.dumps(receipt))
