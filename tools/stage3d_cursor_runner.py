"""Linux-only private cursor-library follow-up. No apt, pip or system changes."""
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
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def verify(folder, expected=None):
    path = folder / 'manifest.json'
    if expected and sha(path) != expected:
        raise ValueError('Unexpected manifest: ' + str(path))
    manifest = json.loads(path.read_text(encoding='ascii'))
    for name, record in manifest['files'].items():
        file = (folder / name).resolve()
        if folder not in file.parents or not file.is_file() or sha(file) != record['sha256']:
            raise ValueError('Missing or changed file: ' + str(file))
    return manifest


def select_site(qt, version):
    candidates = sorted((qt / 'Beta Release Testing').glob('stage3d-qt-*'),
                        key=lambda p: p.stat().st_mtime, reverse=True)
    for job in candidates:
        try:
            imported = json.loads((job / 'imports.json').read_text())
            offscreen = json.loads((job / 'offscreen.json').read_text())
            site = job / 'extensions/.local/lib/python3.13/site-packages'
            if (job.is_symlink() or (qt / 'Beta Release Testing').resolve() not in job.resolve().parents):
                continue
            if (imported['passed'] and imported['runtime_qt'] == version and offscreen['passed'] and
                    (site / 'PySide6/Qt/plugins/platforms/libqxcb.so').is_file()):
                return job.resolve(), site.resolve()
        except (OSError, ValueError, KeyError):
            continue
    raise ValueError('No intact Qt job with the previously passing offscreen test was found. Keep the earlier Qt test files.')


def private_library_path(directory, previous):
    # No empty trailing component: it would add the working directory to lookup.
    return str(directory) + (':' + previous if previous else '')


def snapshot_site(site):
    names = ['PySide6/__init__.py', 'PySide6/QtCore.abi3.so', 'PySide6/QtGui.abi3.so',
        'PySide6/QtWidgets.abi3.so', 'PySide6/Qt/plugins/platforms/libqxcb.so',
        'PySide6/Qt/lib/libQt6Core.so.6', 'PySide6/Qt/lib/libQt6Gui.so.6',
        'PySide6/Qt/lib/libQt6Widgets.so.6', 'PySide6/Qt/lib/libQt6XcbQpa.so.6']
    return {name: sha(site / name) for name in names}


def driver():
    job = Path(os.environ['FRELLED_PROBE_JOB']).resolve()
    base = Path(os.environ['FRELLED_STAGE3C_BUNDLE']).resolve()
    qt = Path(os.environ['FRELLED_STAGE3D_BUNDLE']).resolve()
    site = Path(os.environ['BLENDER_USER_EXTENSIONS']) / '.local/lib/python3.13/site-packages'
    private = job / 'lib/libxcb-cursor.so.0'
    result = dict(passed=False, private_library=str(private), ldd=None)
    try:
        plugin = site / 'PySide6/Qt/plugins/platforms/libqxcb.so'
        probe = subprocess.run(['ldd', str(plugin)], text=True, capture_output=True, timeout=20)
        text = probe.stdout + probe.stderr
        missing = [line.strip() for line in text.splitlines() if 'not found' in line]
        resolved = [line.split('=>', 1)[1].rsplit(' (', 1)[0].strip() for line in text.splitlines()
                    if 'libxcb-cursor.so.0 =>' in line and 'not found' not in line]
        result['ldd'] = dict(returncode=probe.returncode, text=text, missing=missing, cursor_paths=resolved)
        assert probe.returncode == 0 and not missing, missing
        assert resolved and all(Path(p).resolve() == private for p in resolved), resolved
        sys.path.insert(0, str(base / 'source/FRELLED 6/viewer'))
        from process_tree import ProcessTree
        command = [sys.executable, '-I', '-B', str(base / 'source/FRELLED 6/viewer/worker_bootstrap.py'),
                   '--site', str(site), '--', str(qt / 'qt_checks.py'), '--gui', 'native']
        tree = ProcessTree(4)
        with (job / 'native.log').open('w', encoding='utf-8') as log:
            try:
                process = tree.start(command, log)
                code = process.wait(timeout=50); tree.stop()
                assert tree.counts()[0] == 0
                result['native_exit_code'] = code
                assert code == 0, ('Native Qt probe failed', code)
                native = json.loads((job / 'native.json').read_text())
                assert native['passed'] and native['qt_platform'] == 'xcb', native
                result['passed'] = True
            finally:
                tree.close()
    except Exception:
        import traceback
        result['error'] = traceback.format_exc()
    (job / 'cursor-result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='ascii')
    return 0 if result['passed'] else 1


def run(bundle, blender, qt, base):
    if platform.system() != 'Linux' or platform.machine() != 'x86_64':
        raise ValueError('This native library follow-up is for Linux x86_64 only.')
    bundle, blender, qt, base = [Path(p).resolve() for p in (bundle, blender, qt, base)]
    if bundle == blender.parent or blender.parent in bundle.parents:
        raise ValueError('Extract the follow-up outside Blender.')
    manifest = verify(bundle)
    qt_manifest = verify(qt, manifest['qt_manifest_sha256'])
    verify(base, qt_manifest['base_manifest_sha256'])
    previous_job, site = select_site(qt, manifest['candidate_qt'])
    helper = load('base_controller', base / 'RUN_SCIENCE_TESTS.py')
    old_site = snapshot_site(site)
    prefs_before = helper.snapshot(helper.normal_preferences())
    output = bundle / 'Beta Release Testing'; output.mkdir(exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='stage3d-cursor-', dir=str(output))).resolve()
    env = helper.environment(job, base)
    env = {k:v for k,v in env.items() if not k.startswith(('QT_', 'QML'))}
    env.update(QT_API='pyside6', QT_QPA_PLATFORM='xcb', QT_DEBUG_PLUGINS='1',
               FRELLED_STAGE3D_BUNDLE=str(qt))
    (job / 'lib').mkdir()
    shutil.copyfile(bundle / 'lib/libxcb-cursor.so.0', job / 'lib/libxcb-cursor.so.0')
    report = dict(scope=manifest['scope'], candidate_qt=manifest['candidate_qt'],
        manifest_sha256=sha(bundle / 'manifest.json'), job=str(job), previous_job=str(previous_job),
        previous_site=str(site), cursor_package=manifest['package'], passed=False)
    roots, metadata_before = [], None
    try:
        with (job / 'discovery.log').open('w') as log:
            p = subprocess.run([str(blender), '--background', '--factory-startup', '--offline-mode',
                '--disable-autoexec', '--python-exit-code', '1', '--python', str(base / 'checks.py'), '--', '--discover'],
                cwd=job, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=90)
        assert p.returncode == 0, 'Interpreter discovery failed'
        runtime = json.loads((job / 'runtime.json').read_text()); report['runtime'] = runtime
        prefix = Path(runtime['prefix'])
        roots = [prefix / 'lib/python3.13/site-packages']
        paths = lambda: [p for root in roots for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD') for p in root.glob(pattern)]
        metadata_before = helper.snapshot(paths())
        report['checked_blender_metadata_files'] = len(metadata_before)
        # Apply lookup only to the standalone test driver/worker, after discovery.
        # The successful old site is used as an import source and never prepared again.
        env['BLENDER_USER_EXTENSIONS'] = str(previous_job / 'extensions')
        env['LD_LIBRARY_PATH'] = private_library_path(job / 'lib', env.get('LD_LIBRARY_PATH', ''))
        with (job / 'driver.log').open('w') as log:
            p = subprocess.run([runtime['python'], '-I', '-B', str(bundle / 'RUN_CURSOR_TEST.py'), '--driver'],
                cwd=job, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=90)
        report['driver_exit_code'] = p.returncode
        if (job / 'cursor-result.json').is_file():
            report['cursor_result'] = json.loads((job / 'cursor-result.json').read_text())
        if (job / 'native.json').is_file():
            report['native'] = json.loads((job / 'native.json').read_text())
        assert p.returncode == 0, 'Native follow-up failed; see diagnostics'
    except Exception as exc:
        report['error'] = type(exc).__name__ + ': ' + str(exc)
    finally:
        report['normal_preferences_unchanged'] = prefs_before == helper.snapshot(helper.normal_preferences())
        report['checked_previous_site_files_unchanged'] = old_site == snapshot_site(site)
        report['checked_previous_site_files'] = len(old_site)
        if metadata_before is not None:
            after = helper.snapshot([p for root in roots for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD') for p in root.glob(pattern)])
            report['blender_metadata_unchanged'] = metadata_before == after
        try:
            verify(qt, manifest['qt_manifest_sha256']); verify(base, qt_manifest['base_manifest_sha256'])
            report['prior_bundles_unchanged'] = True
        except Exception:
            report['prior_bundles_unchanged'] = False
    report['passed'] = bool(not report.get('error') and report.get('cursor_result',{}).get('passed') and
        report.get('normal_preferences_unchanged') and report.get('blender_metadata_unchanged') and
        report.get('checked_previous_site_files_unchanged') and report.get('prior_bundles_unchanged'))
    text = 'FRELLED PRIVATE CURSOR FOLLOW-UP REPORT\n\n' + json.dumps(report,indent=2,ensure_ascii=True)
    for p in sorted(job.glob('*.log')):
        text += '\n\nLOG: '+p.name+'\n\n'+p.read_text(encoding='utf-8',errors='replace')
    destination = job / 'LINUX_STAGE3D_CURSOR_REPORT.txt'
    destination.write_bytes(text.encode('ascii',errors='backslashreplace'))
    print('Report to return:\n'+str(destination),flush=True)
    print('Native Qt check passed.' if report['passed'] else 'Check incomplete/failed. Return the report anyway.')
    return destination, report['passed']


def main():
    if '--driver' in sys.argv:
        return driver()
    bundle = Path(__file__).resolve().parent
    if len(sys.argv) not in (2,3,4):
        raise SystemExit('Usage: python3 RUN_CURSOR_TEST.py /path/to/blender [Qt-folder [Stage3C-folder]]')
    qt = Path(sys.argv[2]).expanduser() if len(sys.argv) >= 3 else bundle.parent / 'FRELLED_Linux_Stage3D_Qt'
    base = Path(sys.argv[3]).expanduser() if len(sys.argv) == 4 else qt.parent / 'FRELLED_Linux_Stage3C'
    try:
        _, okay = run(bundle, Path(sys.argv[1]).expanduser(), qt, base)
    except (ValueError, FileNotFoundError) as exc:
        raise SystemExit(str(exc))
    return 0 if okay else 1


if __name__ == '__main__':
    raise SystemExit(main())
