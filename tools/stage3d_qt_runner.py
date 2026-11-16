"""Offline experimental Qt runner. Reuses the verified Stage 3C bundle read-only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def verify(folder, expected=None):
    manifest_path = folder / 'manifest.json'
    if expected and sha(manifest_path) != expected:
        raise ValueError('Stage 3C manifest differs from the tested base bundle.')
    manifest = json.loads(manifest_path.read_text(encoding='ascii'))
    for name, record in manifest['files'].items():
        path = (folder / name).resolve()
        if folder not in path.parents or not path.is_file() or sha(path) != record['sha256']:
            raise ValueError('Missing or changed bundle file: ' + str(path))
    return manifest


def run(bundle, blender, base):
    bundle, blender, base = Path(bundle).resolve(), Path(blender).resolve(), Path(base).resolve()
    if bundle == blender.parent or blender.parent in bundle.parents:
        raise ValueError('Extract the Qt bundle outside Blender.')
    manifest = verify(bundle)
    expected = 'windows-x64' if os.name == 'nt' else 'linux-x64'
    if manifest['target'] != expected or platform.machine().lower() not in ('x86_64', 'amd64'):
        raise ValueError('Qt bundle OS/architecture mismatch.')
    base_manifest = verify(base, manifest['base_manifest_sha256'])
    if base_manifest['target'] != expected:
        raise ValueError('Stage 3C bundle OS mismatch.')
    spec = importlib.util.spec_from_file_location('base_runner', base / 'RUN_SCIENCE_TESTS.py')
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    parent = bundle / 'Beta Release Testing'; parent.mkdir(exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='stage3d-qt-', dir=str(parent))).resolve()
    env = helper.environment(job, base)
    env = {k: v for k, v in env.items() if not k.startswith(('QT_', 'QML'))}
    env.update(QT_API='pyside6', FRELLED_STAGE3D_BUNDLE=str(bundle))
    report = dict(platform=platform.platform(), candidate_qt=manifest['candidate_qt'],
        accepted_qt_unchanged=manifest['accepted_qt'], base_manifest_sha256=manifest['base_manifest_sha256'],
        manifest_sha256=sha(bundle / 'manifest.json'), job=str(job),
        qt_bundle_files_verified=len(manifest['files']), base_files_verified=len(base_manifest['files']),
        desktop=dict(display_present=bool(env.get('DISPLAY')), wayland_present=bool(env.get('WAYLAND_DISPLAY')),
                     session_type=env.get('XDG_SESSION_TYPE')), scope=manifest['scope'])
    before_preferences = helper.snapshot(helper.normal_preferences())
    before_metadata = None
    roots = []

    def command(name, argv, timeout):
        with (job / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(argv, cwd=job, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        if result.returncode:
            raise RuntimeError(name + ' exited with code ' + str(result.returncode))

    try:
        command('discovery', [str(blender), '--background', '--factory-startup', '--offline-mode',
            '--disable-autoexec', '--python-exit-code', '1', '--python', str(base / 'checks.py'), '--', '--discover'], 90)
        report['runtime'] = json.loads((job / 'runtime.json').read_text())
        prefix = Path(report['runtime']['prefix'])
        roots = [prefix / 'Lib/site-packages', prefix / 'lib/python3.13/site-packages']
        paths = lambda: [p for root in roots for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD') for p in root.glob(pattern)]
        before_metadata = helper.snapshot(paths())
        command('private-wheels', [report['runtime']['python'], '-I', '-B', str(bundle / 'qt_checks.py'), '--prepare'], 180)
        command('qt-driver', [str(blender), '--background', '--factory-startup', '--offline-mode',
            '--disable-autoexec', '--python-exit-code', '1', '--python', str(bundle / 'qt_checks.py'), '--', '--driver'], 210)
    except Exception as exc:
        report['error'] = type(exc).__name__ + ': ' + str(exc)
    finally:
        report['normal_preferences_unchanged'] = before_preferences == helper.snapshot(helper.normal_preferences())
        if before_metadata is not None:
            after_metadata = helper.snapshot([p for root in roots
                for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD') for p in root.glob(pattern)])
            report['blender_metadata_unchanged'] = before_metadata == after_metadata
            report['protected_metadata_files'] = len(before_metadata)
        try:
            verify(base, manifest['base_manifest_sha256'])
            report['base_bundle_unchanged'] = True
        except Exception as exc:
            report['base_bundle_unchanged'] = False
            report['base_error'] = str(exc)
    for name in ('qt-driver.json', 'imports.json', 'offscreen.json', 'native.json',
                 'base-wheel-extraction.json', 'qt-wheel-extraction.json'):
        if (job / name).is_file():
            report[name] = json.loads((job / name).read_text())
    okay = (not report.get('error') and report.get('qt-driver.json', {}).get('passed') is True and
            report.get('normal_preferences_unchanged') and report.get('blender_metadata_unchanged') and
            report.get('base_bundle_unchanged'))
    report['passed'] = bool(okay)
    text = 'FRELLED OFFLINE STAGE 3D QT REPORT\n\n' + json.dumps(report, indent=2, ensure_ascii=True)
    for path in sorted(job.rglob('*.log')):
        text += '\n\nLOG: ' + str(path.relative_to(job)) + '\n\n' + path.read_text(encoding='utf-8', errors='replace')
    name = 'LINUX_STAGE3D_QT_REPORT.txt' if expected == 'linux-x64' else 'WINDOWS_STAGE3D_QT_REPORT.txt'
    destination = job / name; destination.write_bytes(text.encode('ascii', errors='backslashreplace'))
    print('Report to return:\n' + str(destination), flush=True)
    print('Qt checks passed.' if okay else 'Qt checks incomplete or failed. Return the report anyway.')
    return destination, bool(okay)


def main():
    bundle = Path(__file__).resolve().parent
    base = Path(sys.argv[2]).expanduser() if len(sys.argv) == 3 else bundle.parent / 'FRELLED_Linux_Stage3C'
    blender = sys.argv[1] if len(sys.argv) >= 2 else shutil.which('blender')
    if len(sys.argv) > 3 or not blender or not Path(blender).expanduser().is_file():
        raise SystemExit('Usage: python3 RUN_QT_TESTS.py /path/to/blender [/path/to/FRELLED_Linux_Stage3C]')
    if not (base / 'manifest.json').is_file():
        raise SystemExit('Place this folder beside the extracted Stage 3C folder, or supply that folder as the second argument.')
    try:
        _, okay = run(bundle, Path(blender).expanduser(), base)
    except ValueError as exc:
        raise SystemExit(str(exc))
    return 0 if okay else 1


if __name__ == '__main__':
    raise SystemExit(main())
