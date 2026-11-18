"""Offline Stage 3E controller. Previous bundles and installations are read-only."""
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
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(folder, expected=None):
    if expected and sha(folder / 'manifest.json') != expected:
        raise ValueError('Unexpected manifest: '+str(folder))
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='ascii'))
    for name, record in manifest['files'].items():
        path = (folder / name).resolve()
        if folder not in path.parents or not path.is_file() or sha(path) != record['sha256']:
            raise ValueError('Missing or changed bundle file: '+str(path))
    return manifest


def run(bundle, blender, base, qt, cursor=None):
    bundle, blender, base, qt = [Path(p).resolve(strict=True) for p in (bundle, blender, base, qt)]
    if bundle == blender.parent or blender.parent in bundle.parents:
        raise ValueError('Extract the test outside Blender.')
    manifest = verify(bundle)
    target = 'windows-x64' if os.name == 'nt' else 'linux-x64'
    if manifest['target'] != target or platform.machine().lower() not in ('x86_64', 'amd64'):
        raise ValueError('OS/architecture mismatch.')
    verify(base, manifest['base_manifest_sha256'])
    verify(qt, manifest['qt_manifest_sha256'])
    if target == 'linux-x64':
        cursor = Path(cursor).resolve(strict=True)
        verify(cursor, manifest['cursor_manifest_sha256'])
        if not os.environ.get('DISPLAY'):
            raise ValueError('This experimental native xcb probe needs the Mint desktop DISPLAY.')
    helper = load('stage3c_controller', base / 'RUN_SCIENCE_TESTS.py')
    prefs = helper.snapshot(helper.normal_preferences())
    # Avoid adding two verbose bundle-directory names to Windows science paths.
    # This is a harness location, not a production long-path fix or OS change.
    output = bundle.parent / 'Jobs' if os.name == 'nt' else bundle / 'Beta Release Testing'
    output.mkdir(exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='e-' if os.name == 'nt' else 'stage3e-viewer-', dir=str(output))).resolve()
    env = helper.environment(job, base)
    env = {k:v for k,v in env.items() if not k.startswith(('QT_', 'QML'))}
    env.update(FRELLED_STAGE3D_BUNDLE=str(qt), FRELLED_STAGE3E_BUNDLE=str(bundle),
               FRELLED_IMAGE_REPOSITORY=str(job / 'Image Repository'), QT_API='pyside6')
    if cursor:
        (job / 'lib').mkdir()
        shutil.copyfile(cursor / 'lib/libxcb-cursor.so.0', job / 'lib/libxcb-cursor.so.0')
    report = dict(passed=False, job=str(job), target=target, scope=manifest['scope'],
                  manifest_sha256=sha(bundle / 'manifest.json'), candidate_qt=manifest['candidate_qt'],
                  accepted_qt_unchanged=manifest['accepted_qt'])
    metadata, roots = None, []

    def command(name, argv, timeout):
        with (job / (name+'.log')).open('w', encoding='utf-8') as log:
            p = subprocess.run(argv, cwd=job, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        report[name+'_exit_code'] = p.returncode
        if p.returncode:
            raise RuntimeError(name+' exited '+str(p.returncode))

    def metadata_paths():
        return [p for root in roots for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD') for p in root.glob(pattern)]

    try:
        command('discovery', [str(blender), '--background', '--factory-startup', '--offline-mode',
            '--disable-autoexec', '--python-exit-code', '1', '--python', str(base / 'checks.py'), '--', '--discover'], 90)
        runtime = json.loads((job / 'runtime.json').read_text())
        report['runtime'] = runtime
        prefix = Path(runtime['prefix'])
        roots = [prefix / 'Lib/site-packages', prefix / 'lib/python3.13/site-packages']
        metadata = helper.snapshot(metadata_paths())
        # Fresh private extraction only. Do not rerun previous import/science/Qt suites.
        extension_root = env['BLENDER_USER_EXTENSIONS']
        private_root = job / 'private-dependencies'
        private_root.mkdir()
        env['BLENDER_USER_EXTENSIONS'] = ('\\\\?\\' if os.name == 'nt' else '')+str(private_root)
        command('private-wheels', [runtime['python'], '-I', '-B', str(qt / 'qt_checks.py'), '--prepare'], 240)
        env['FRELLED_STAGE3E_SITE'] = str(Path(env['BLENDER_USER_EXTENSIONS']) / '.local/lib/python3.13/site-packages')
        env['BLENDER_USER_EXTENSIONS'] = extension_root
        # Suppress the splash in the asserted disposable config, never normal preferences.
        command('private-preferences', [str(blender), '--background', '--factory-startup', '--offline-mode',
            '--disable-autoexec', '--python-exit-code', '1', '--python', str(bundle / 'viewer_checks.py'), '--', '--preferences'], 90)
        # Run ownership in bundled Python: Linux's supervisor discovers its
        # interpreter from sys.prefix, which must not be the system Python.
        command('viewer-driver', [runtime['python'], '-I', '-B', str(bundle / 'viewer_checks.py'), '--driver', str(blender)], 330)
        report.update(json.loads((job / 'outer-tree.json').read_text()))
        assert report['viewer_exit_code'] == 0, 'Viewer exited unsuccessfully'
        report['integration'] = json.loads((job / 'integration.json').read_text())
        assert report['integration']['passed'], 'Integrated checks failed'
    except Exception as exc:
        report['error'] = type(exc).__name__+': '+str(exc)
    finally:
        report['normal_preferences_unchanged'] = prefs == helper.snapshot(helper.normal_preferences())
        if metadata is not None:
            report['blender_metadata_unchanged'] = metadata == helper.snapshot(metadata_paths())
            report['checked_metadata_files'] = len(metadata)
        try:
            verify(bundle, report['manifest_sha256'])
            verify(base, manifest['base_manifest_sha256'])
            verify(qt, manifest['qt_manifest_sha256'])
            if cursor:
                verify(cursor, manifest['cursor_manifest_sha256'])
            report['bundles_and_input_unchanged'] = True
        except Exception:
            report['bundles_and_input_unchanged'] = False
    for name in ('integration', 'normal-close', 'blender-close'):
        path = job / (name+'.json')
        if path.is_file():
            report[name] = json.loads(path.read_text())
    report['passed'] = bool(not report.get('error') and report.get('integration', {}).get('passed') and
        all(report.get(k) for k in ('normal_preferences_unchanged', 'blender_metadata_unchanged',
                                    'bundles_and_input_unchanged', 'outer_tree_empty')))
    (job / 'receipt.json').write_text(json.dumps(report, indent=2)+'\n', encoding='ascii')
    text = 'FRELLED EXPERIMENTAL STAGE 3E FULL VIEWER REPORT\n\n'+json.dumps(report, indent=2, ensure_ascii=True)
    for path in sorted(job.rglob('*.log')):
        text += '\n\nLOG: '+str(path.relative_to(job))+'\n\n'+path.read_text(encoding='utf-8', errors='replace')
    dest = job / ('LINUX_STAGE3E_VIEWER_REPORT.txt' if os.name != 'nt' else 'WINDOWS_STAGE3E_VIEWER_REPORT.txt')
    dest.write_bytes(text.encode('ascii', errors='backslashreplace'))
    print('Report to return:\n'+str(dest), flush=True)
    print('Integration checks passed.' if report['passed'] else 'Check incomplete/failed. Return the report anyway.')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    bundle = Path(__file__).resolve().parent
    if not 2 <= len(sys.argv) <= 5:
        raise SystemExit('Usage: python3 RUN_VIEWER_TEST.py /path/to/blender [Stage3C-folder [Qt-folder [Cursor-folder]]]')
    sibling = bundle.parent
    windows = os.name == 'nt'
    base = Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else sibling / ('FRELLED_Windows_Stage3C_Harness' if windows else 'FRELLED_Linux_Stage3C')
    qt = Path(sys.argv[3]).expanduser() if len(sys.argv) > 3 else sibling / ('FRELLED_Windows_Stage3D_Qt_Harness' if windows else 'FRELLED_Linux_Stage3D_Qt')
    cursor = Path(sys.argv[4]).expanduser() if len(sys.argv) > 4 else (None if windows else sibling / 'FRELLED_Linux_Stage3D_Cursor')
    raise SystemExit(run(bundle, Path(sys.argv[1]).expanduser(), base, qt, cursor))
