"""Assess the supplied Linux report as data and retain its visual evidence."""
import hashlib
import json
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent/'Beta Release Testing'
OUT = REPO/'docs/phase6-installation/stage3h/evidence/linux'
OUT.mkdir(exist_ok=True)
data = (ROOT/'LINUX_STAGE3H_INSTALLED_REPORT.txt').read_bytes()
text = data.decode('ascii')
report, _ = json.JSONDecoder().raw_decode(text[text.index('{'):])
expected = {}
for name in ('windows-receipt.json','windows-ui-receipt.json'):
    expected.update(json.loads((OUT.parent/name).read_text())['phases'])
assert report['manifest_sha256'] == json.loads((OUT.parent/'linux-x64-bundle.json').read_text())['manifest_sha256']
assert set(report['phases']) == set(expected) and not report['ui_only']
count = 0
for name, row in report['phases'].items():
    assert row['passed'] and not row['error']
    assert row['checks'] == expected[name]['checks']
    count += len(row['checks'])
for key in ('passed','normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'):
    assert report[key] is True
(OUT/'LINUX_STAGE3H_INSTALLED_REPORT.txt').write_bytes(data)
for name in ('chooser.png','installed-viewer.png'):
    shutil.copyfile(ROOT/name, OUT/name)
receipt = dict(passed=True, assertions=count, report_sha256=hashlib.sha256(data).hexdigest(),
    manifest_sha256=report['manifest_sha256'], checked_metadata_files=report['checked_metadata_files'],
    screenshots={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.glob('*.png')})
(OUT/'assessment.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='ascii')
print(json.dumps(receipt))
