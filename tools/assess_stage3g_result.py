"""Validate supplied Stage 3G evidence as data, without running its contents."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'docs/phase6-installation/stage3g/evidence'
data = (ROOT / 'linux/LINUX_STAGE3G_PROFILE_REPORT.txt').read_bytes()
text = data.decode('ascii')
result, _ = json.JSONDecoder().raw_decode(text[text.index('{'):])
expected = json.loads((ROOT / 'windows-driver.json').read_text())
package = json.loads((ROOT / 'linux-x64-bundle.json').read_text())
assert result['manifest_sha256'] == package['manifest_sha256']
assert result['driver_exit_code'] == 0 and result['driver']['passed']
for key in ('passed', 'normal_preferences_unchanged', 'checked_metadata_unchanged', 'bundles_unchanged'):
    assert result[key] is True, key
count = 0
for phase in ('first', 'reopen'):
    row = result['driver']['phases'][phase]
    assert row['passed'] and row['exit_code'] == 0 and row['tree_empty']
    assert set(row['checks']) == set(expected['phases'][phase]['checks'])
    assert all(v is True for v in row['checks'].values())
    assert row['api_confirmation'] is False and row['cancelled_before_choice'] is False
    assert row['launcher'].endswith("/Open_Profile's 50% & sky \u03b1.sh")
    count += len(row['checks'])
receipt = dict(passed=True, assertions=count, report_sha256=hashlib.sha256(data).hexdigest(),
    manifest_sha256=result['manifest_sha256'], checked_metadata_files=result['checked_metadata_files'],
    screenshot_sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'linux').glob('*.png')},
    scope='Supplied native report assessment. Screenshots reviewed separately. No rerun.')
(ROOT / 'linux/assessment.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='ascii')
print(json.dumps(receipt, indent=2))
