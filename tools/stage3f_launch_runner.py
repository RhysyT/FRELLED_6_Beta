"""Offline launcher check. Reuses a passing Stage 3E private site read-only."""
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def select_job(previous):
    candidates = list((previous / 'Beta Release Testing').glob('stage3e-viewer-*')) if os.name != 'nt' else list((previous.parent / 'Jobs').glob('e-*'))
    for job in sorted(candidates, key=lambda p:p.stat().st_mtime, reverse=True):
        try:
            result = json.loads((job / 'receipt.json').read_text())
            site = job / 'private-dependencies/.local/lib/python3.13/site-packages'
            if result['passed'] and result['manifest_sha256'] == os.environ['FRELLED_EXPECTED_STAGE3E'] and (site / 'astropy/__init__.py').is_file():
                return job.resolve(), site.resolve(), result['runtime']
        except (OSError, ValueError, KeyError):
            continue
    raise ValueError('No passing Stage 3E job with its private dependencies was found. Keep that job.')


def driver():
    job = Path(os.environ['FRELLED_PROBE_JOB'])
    source = Path(os.environ['FRELLED_STAGE3F_SOURCE'])
    checks = Path(__file__).with_name('launch_checks.py')
    sys.path.insert(0, str(source / 'viewer'))
    from process_tree import ProcessTree
    results = {}
    for phase in ('save', 'reopen'):
        env = dict(os.environ, FRELLED_STAGE3F_PHASE=phase)
        if os.name == 'nt':
            target = source / 'FRELLED_v6.0.0_dev.blend' if phase == 'save' else Path(json.loads((job / 'save.json').read_text())['target'])
            argv = [os.environ['FRELLED_STAGE3F_BLENDER'], '--background', '--offline-mode', '--enable-autoexec',
                    '--python-exit-code', '1', '--python', str(checks), str(target),
                    '--python', str(source / 'viewer/launch_keymap.py'), '--python', str(checks), '--']
        else:
            script = source.parent / 'Open_FRELLED.sh' if phase == 'save' else Path(json.loads((job / 'save.json').read_text())['launcher'])
            # ProcessTree's --contained argument becomes an unused second shell
            # positional argument. It must not be forwarded to the user launcher.
            argv = ['sh', '-c', 'exec sh "$1"', 'frelled-stage3f', str(script)]
        tree = ProcessTree(6)
        with (job / (phase+'.log')).open('w', encoding='utf-8') as log:
            try:
                p = tree.start(argv, log, env=env)
                code = p.wait(timeout=90)
                tree.stop()
                result = json.loads((job / (phase+'.json')).read_text())
                result.update(exit_code=code, tree_empty=tree.counts()[0] == 0)
                results[phase] = result
                assert code == 0 and result['passed'] and result['tree_empty'], result
            finally:
                tree.close()
    (job / 'driver.json').write_text(json.dumps(dict(passed=True, phases=results), indent=2)+'\n', encoding='ascii')
    return 0


def run(bundle, blender, previous, base):
    bundle, blender, previous, base = [Path(p).resolve(strict=True) for p in (bundle, blender, previous, base)]
    helper = load('verified_stage3e_runner', previous / 'RUN_VIEWER_TEST.py')
    # The expected predecessor hash is carried in our own verified manifest.
    manifest = json.loads((bundle / 'manifest.json').read_text())
    helper.verify(bundle)
    target = 'windows-x64' if os.name == 'nt' else 'linux-x64'
    assert manifest['target'] == target
    helper.verify(previous, manifest['previous_manifest_sha256'])
    old_manifest = json.loads((previous / 'manifest.json').read_text())
    helper.verify(base, old_manifest['base_manifest_sha256'])
    os.environ['FRELLED_EXPECTED_STAGE3E'] = manifest['previous_manifest_sha256']
    previous_job, site, runtime = select_job(previous)
    assert blender.parent == Path(runtime['prefix']).parents[1], 'Use the same stock Blender as Stage 3E.'
    controller = helper.load('stage3c_controller', base / 'RUN_SCIENCE_TESTS.py')
    output = bundle.parent / 'Jobs' if os.name == 'nt' else bundle / 'Beta Release Testing'
    output.mkdir(exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='f-' if os.name == 'nt' else 'stage3f-', dir=str(output))).resolve()
    env = controller.environment(job, base)
    env = {k:v for k,v in env.items() if not k.startswith(('QT_', 'QML'))}
    source = bundle / 'source/FRELLED 6'
    env.update(FRELLED_STAGE3F_SOURCE=str(source), FRELLED_STAGE3F_SITE=str(site),
               FRELLED_STAGE3F_BLENDER=str(blender), FRELLED_IMAGE_REPOSITORY=str(job / 'Image Repository'),
               FRELLED_MANAGEMENT_SETTINGS=str(job / 'management.json'))
    if os.name != 'nt':
        # Test-only dependency/resource preparation around the unchanged source
        # launchers. This is not an installed-extension or first-run implementation.
        shim = job / 'blender-shim.sh'
        checks = bundle / 'launch_checks.py'
        shim.write_text('#!/bin/sh\nexec '+shlex.quote(str(blender))+' --offline-mode --python-exit-code 1 --python '+
                        shlex.quote(str(checks))+' "$@" --python '+shlex.quote(str(checks))+'\n', encoding='utf-8', newline='\n')
        shim.chmod(0o700)
        env['FRELLED_BLENDER'] = str(shim)
    prefs_before = controller.snapshot(controller.normal_preferences())
    metadata_paths = lambda: [p for root in (Path(runtime['prefix']) / 'Lib/site-packages', Path(runtime['prefix']) / 'lib/python3.13/site-packages', site)
        for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD') for p in root.glob(pattern)]
    metadata_before = controller.snapshot(metadata_paths())
    report = dict(passed=False, job=str(job), previous_job=str(previous_job), site=str(site),
        manifest_sha256=helper.sha(bundle / 'manifest.json'), scope=manifest['scope'])
    try:
        with (job / 'driver.log').open('w') as log:
            p = subprocess.run([runtime['python'], '-I', '-B', str(bundle / 'RUN_LAUNCH_TEST.py'), '--driver'],
                               cwd=job, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=210)
        report['driver_exit_code'] = p.returncode
        assert p.returncode == 0, 'Launcher check failed. See driver/save/reopen logs.'
        report['driver'] = json.loads((job / 'driver.json').read_text())
    except Exception as exc:
        report['error'] = type(exc).__name__+': '+str(exc)
    finally:
        report['normal_preferences_unchanged'] = prefs_before == controller.snapshot(controller.normal_preferences())
        report['checked_metadata_unchanged'] = metadata_before == controller.snapshot(metadata_paths())
        report['checked_metadata_files'] = len(metadata_before)
        try:
            helper.verify(bundle, report['manifest_sha256'])
            helper.verify(previous, manifest['previous_manifest_sha256'])
            helper.verify(base, old_manifest['base_manifest_sha256'])
            report['bundles_unchanged'] = True
        except Exception:
            report['bundles_unchanged'] = False
    report['passed'] = bool(not report.get('error') and report.get('driver',{}).get('passed') and
        all(report[k] for k in ('normal_preferences_unchanged', 'checked_metadata_unchanged', 'bundles_unchanged')))
    for phase in ('save', 'reopen'):
        path = job / (phase+'.json')
        if path.is_file():
            report[phase] = json.loads(path.read_text())
    (job / 'receipt.json').write_text(json.dumps(report, indent=2)+'\n', encoding='ascii')
    text = 'FRELLED STAGE 3F SOURCE LAUNCHER REPORT\n\n'+json.dumps(report, indent=2, ensure_ascii=True)
    for path in sorted(job.glob('*.log')):
        text += '\n\nLOG: '+path.name+'\n\n'+path.read_text(encoding='utf-8', errors='replace')
    dest = job / ('WINDOWS_STAGE3F_LAUNCH_REPORT.txt' if os.name == 'nt' else 'LINUX_STAGE3F_LAUNCH_REPORT.txt')
    dest.write_bytes(text.encode('ascii', errors='backslashreplace'))
    print('Report to return:\n'+str(dest), flush=True)
    print('Checks passed.' if report['passed'] else 'Checks incomplete/failed. Return the report anyway.')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    if '--driver' in sys.argv:
        raise SystemExit(driver())
    if not 2 <= len(sys.argv) <= 4:
        raise SystemExit('Usage: python3 RUN_LAUNCH_TEST.py /path/to/blender [Stage3E-folder [Stage3C-folder]]')
    bundle = Path(__file__).resolve().parent
    previous = Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else bundle.parent / 'FRELLED_Linux_Stage3E_Viewer_r2'
    base = Path(sys.argv[3]).expanduser() if len(sys.argv) > 3 else bundle.parent / 'FRELLED_Linux_Stage3C'
    raise SystemExit(run(bundle, Path(sys.argv[1]).expanduser(), previous, base))
