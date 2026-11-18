"""Assess the supplied launcher report as data, without executing it."""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / 'docs/phase6-installation/stage3f/evidence'


def assess():
    data = (REPO.parent / 'Beta Release Testing/LINUX_STAGE3F_LAUNCH_REPORT.txt').read_bytes()
    text = data.decode('ascii')
    result, _ = json.JSONDecoder().raw_decode(text[text.index('{'):])
    package = json.loads((OUT / 'linux-x64-bundle.json').read_text())
    expected = json.loads((OUT / 'windows-driver.json').read_text())
    assert result['manifest_sha256'] == package['manifest_sha256']
    assert not result.get('error') and result['driver_exit_code'] == 0
    for key in ('passed', 'normal_preferences_unchanged', 'checked_metadata_unchanged', 'bundles_unchanged'):
        assert result[key] is True, key
    assert result['driver']['passed'] is True
    count = 0
    for phase in ('save', 'reopen'):
        row = result['driver']['phases'][phase]
        assert row['passed'] and row['exit_code'] == 0 and row['tree_empty']
        assert set(row['checks']) == set(expected['phases'][phase]['checks'])
        assert all(v is True for v in row['checks'].values())
        assert all(row[k] == v for k,v in result[phase].items())
        assert row['launcher'].startswith(result['job']+'/Project/') and row['launcher'].endswith('.sh')
        assert row['target'].endswith("/Saved viewer's 50% & sky \u03b1.blend")
        count += len(row['checks'])
    (OUT / 'LINUX_STAGE3F_LAUNCH_REPORT.txt').write_bytes(data)
    (OUT / 'linux-result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='ascii')
    receipt = dict(passed=True, assertions=count, report_sha256=hashlib.sha256(data).hexdigest(),
        manifest_sha256=result['manifest_sha256'], job=result['job'], checked_metadata_files=result['checked_metadata_files'],
        scope='Assessment of native source/project launcher report. No native test rerun; no screenshot assessment.')
    (OUT / 'linux-assessment.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='ascii')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    assess()
