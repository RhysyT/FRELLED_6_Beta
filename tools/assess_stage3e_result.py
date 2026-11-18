"""Retain and assess supplied Stage 3E evidence without executing attachments."""
import hashlib
import json
from pathlib import Path
import zipfile

REPO = Path(__file__).resolve().parents[1]
INPUT = REPO.parent / 'Beta Release Testing'
OUT = REPO / 'docs/phase6-installation/stage3e/evidence'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def assess():
    raw = (INPUT / 'LINUX_STAGE3E_VIEWER_REPORT.txt').read_bytes()
    text = raw.decode('ascii')
    report, _ = json.JSONDecoder().raw_decode(text[text.index('{'):])
    manifest = json.loads((OUT / 'linux-x64-bundle.json').read_text())
    assert report['manifest_sha256'] == manifest['manifest_sha256']
    assert report['target'] == 'linux-x64' and report['candidate_qt'] == '6.9.3'
    assert report['accepted_qt_unchanged'] == '6.11.2'
    assert not report.get('error')
    assert report['runtime']['blender'] == '5.2.1 LTS'
    assert report['runtime']['numpy']['version'] == '2.3.4'
    assert report['runtime']['OpenImageIO']['version'] == '3.1.13.1'
    for key in ('passed', 'outer_tree_empty', 'normal_preferences_unchanged',
                'blender_metadata_unchanged', 'bundles_and_input_unchanged'):
        assert report[key] is True, key
    assert all(report[k] == 0 for k in ('discovery_exit_code', 'private-wheels_exit_code',
        'private-preferences_exit_code', 'viewer-driver_exit_code', 'viewer_exit_code'))
    checks = report['integration']['checks']
    assert set(checks) == set(json.loads((OUT / 'integration.json').read_text())['checks'])
    assert report['integration']['passed'] and len(checks) == 23 and all(v is True for v in checks.values())
    job = report['job']
    assert len(report['integration']['image_paths']) == 80
    assert all(p.startswith(job+'/Project/Assets/Cubes/') for p in report['integration']['image_paths'])
    for key in ('normal-close', 'blender-close'):
        result = report[key]
        assert result['passed'] and result['qt_platform'] == 'xcb' and result['qt_version'] == '6.9.3'
        assert result['channels'] == 80 and result['max_absolute_error'] <= 2e-6
        assert result['private_cursor_paths'] == [job+'/lib/libxcb-cursor.so.0']
        assert result['qt_module'].startswith(job+'/private-dependencies/')
    names = {'viewer-startup.png', 'normal-close-window.png', 'normal-close-spectrum.png',
             'blender-close-window.png', 'blender-close-spectrum.png'}
    image_records = {}
    with zipfile.ZipFile(INPUT / 'ExtraImages.zip') as archive:
        assert set(archive.namelist()) == names and len(archive.infolist()) == len(names)
        assert archive.testzip() is None
        for name in sorted(names):
            data = archive.read(name)
            assert len(data) < 10_000_000 and data.startswith(b'\x89PNG\r\n\x1a\n')
            (OUT / ('linux-'+name)).write_bytes(data)
            image_records[name] = dict(bytes=len(data), sha256=sha(data))
    (OUT / 'LINUX_STAGE3E_VIEWER_REPORT.txt').write_bytes(raw)
    (OUT / 'linux-result.json').write_text(json.dumps(report, indent=2)+'\n', encoding='ascii')
    result = dict(passed=True, report_sha256=sha(raw), images_zip_sha256=sha((INPUT / 'ExtraImages.zip').read_bytes()),
        manifest_sha256=report['manifest_sha256'], assertions=len(checks), job=job,
        checked_metadata_files=report['checked_metadata_files'], image_receipts=image_records,
        scope='Assessment of supplied native report and PNG bytes. No test rerun. Visual review recorded separately.')
    (OUT / 'linux-assessment.json').write_text(json.dumps(result, indent=2)+'\n', encoding='ascii')
    print(json.dumps({k:v for k,v in result.items() if k != 'image_receipts'}, indent=2))


if __name__ == '__main__':
    assess()
