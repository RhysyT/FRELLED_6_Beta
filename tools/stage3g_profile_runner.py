"""Offline dedicated-profile test, reusing the verified Stage 3F dependency site."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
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
    if expected and sha(folder / 'manifest.json') != expected:
        raise ValueError('Unexpected manifest: '+str(folder))
    manifest = json.loads((folder / 'manifest.json').read_text())
    for name, record in manifest['files'].items():
        path = (folder / name).resolve()
        if folder not in path.parents or sha(path) != record['sha256']:
            raise ValueError('Missing or changed bundle file: '+str(path))
    return manifest


def driver():
    job = Path(os.environ['FRELLED_PROBE_JOB'])
    bundle = Path(os.environ['FRELLED_STAGE3G_BUNDLE'])
    source = bundle / 'source/FRELLED 6'
    profile_dir = job / 'Profile'
    setup = load('launch_profile', source / 'launch_profile.py')
    setup.environment(profile_dir)
    sys.path.insert(0, str(source / 'viewer'))
    from process_tree import ProcessTree
    context = dict(job=str(job), bundle=str(bundle), source=str(source), profile=str(profile_dir),
                   workspace=str(job / 'Working folder'), site=os.environ['FRELLED_STAGE3G_SITE'],
                   api_confirm=os.name == 'nt')
    startup = profile_dir / 'resources/scripts/startup'
    startup.mkdir(parents=True, exist_ok=True)
    startup_code = ('import importlib.util\n'
        'def register():\n'
        '    s=importlib.util.spec_from_file_location("stage3g_observer", '+repr(str(bundle / 'profile_observer.py'))+')\n'
        '    m=importlib.util.module_from_spec(s); s.loader.exec_module(m)\n'
        '    m.register('+repr(str(job / 'context.json'))+')\n'
        'def unregister():\n'
        '    pass\n')
    (startup / 'frelled_stage3g_probe.py').write_text(startup_code, encoding='utf-8')
    results = {}
    for phase in ('first', 'reopen'):
        context['phase'] = phase
        (job / 'context.json').write_text(json.dumps(context)+'\n', encoding='ascii')
        if phase == 'first':
            entry = source.parent / ('Start_FRELLED.cmd' if os.name == 'nt' else 'Start_FRELLED.sh')
        else:
            entry = Path(json.loads((job / 'first.json').read_text())['launcher'])
        env = dict(os.environ, FRELLED_PROFILE_DIR=str(profile_dir), FRELLED_BLENDER=os.environ['FRELLED_STAGE3G_BLENDER'])
        # Use a small contained Python wrapper so --contained never reaches the
        # user entry point. It then runs the actual .cmd/.sh chain unchanged.
        command = [sys.executable, '-I', '-B', str(bundle / 'RUN_PROFILE_TEST.py'), '--entry', str(entry)]
        tree = ProcessTree(8)
        with (job / (phase+'.log')).open('w', encoding='utf-8') as log:
            try:
                process = tree.start(command, log, env=env)
                code = process.wait(timeout=600 if phase == 'first' else 100)
                tree.stop()
                result = json.loads((job / (phase+'.json')).read_text())
                result.update(exit_code=code, tree_empty=tree.counts()[0] == 0)
                results[phase] = result
                assert code == 0 and result['passed'] and result['tree_empty'], result
            finally:
                tree.close()
    (job / 'driver.json').write_text(json.dumps(dict(passed=True, phases=results), indent=2)+'\n', encoding='ascii')
    return 0


def run(bundle, blender, previous, earlier, base):
    bundle, blender, previous, earlier, base = [Path(p).resolve(strict=True) for p in (bundle, blender, previous, earlier, base)]
    manifest = verify(bundle)
    assert manifest['target'] == ('windows-x64' if os.name == 'nt' else 'linux-x64')
    prior = verify(previous, manifest['previous_manifest_sha256'])
    e_manifest = verify(earlier, prior['previous_manifest_sha256'])
    verify(base, e_manifest['base_manifest_sha256'])
    candidates = (previous.parent / 'Jobs').glob('f-*') if os.name == 'nt' else (previous / 'Beta Release Testing').glob('stage3f-*')
    selected = None
    for old in sorted(candidates, key=lambda p:p.stat().st_mtime, reverse=True):
        try:
            r = json.loads((old / 'receipt.json').read_text())
            if r['passed'] and r['manifest_sha256'] == manifest['previous_manifest_sha256']:
                selected = r; break
        except (OSError, ValueError, KeyError):
            pass
    if selected is None:
        raise ValueError('Keep the passing Stage 3F job and the earlier private dependencies.')
    site = Path(selected['site']).resolve(strict=True)
    site_owner = earlier.parent / 'Jobs' if os.name == 'nt' else earlier / 'Beta Release Testing'
    assert site_owner in site.parents
    e_job = site.parents[4]
    e_result = json.loads((e_job / 'receipt.json').read_text())
    assert e_result['passed'] and e_result['manifest_sha256'] == prior['previous_manifest_sha256']
    runtime = e_result['runtime']
    assert blender.parent == Path(runtime['prefix']).parents[1]
    helper = load('stage3c_controller', base / 'RUN_SCIENCE_TESTS.py')
    output = bundle.parent / 'Jobs' if os.name == 'nt' else bundle / 'Beta Release Testing'
    output.mkdir(exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='g-' if os.name == 'nt' else 'stage3g-', dir=output)).resolve()
    env = helper.environment(job, base)
    env.update(FRELLED_STAGE3G_BUNDLE=str(bundle), FRELLED_STAGE3G_SITE=str(site), FRELLED_STAGE3G_BLENDER=str(blender))
    prefs_before = helper.snapshot(helper.normal_preferences())
    metadata_paths = lambda: [p for root in (Path(runtime['prefix'])/'Lib/site-packages', Path(runtime['prefix'])/'lib/python3.13/site-packages', site)
                             for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD') for p in root.glob(pattern)]
    before = helper.snapshot(metadata_paths())
    report = dict(passed=False, job=str(job), manifest_sha256=sha(bundle / 'manifest.json'), previous_job=selected['job'], scope=manifest['scope'])
    print('New test job:\n'+str(job), flush=True)
    print('Windows uses pre-dialog API confirmation.' if os.name == 'nt' else
          'The first window asks for a working folder. Confirm the pre-filled test path with "Use this folder".', flush=True)
    try:
        with (job / 'driver.log').open('w', encoding='utf-8') as log:
            p = subprocess.run([runtime['python'], '-I','-B', str(bundle / 'RUN_PROFILE_TEST.py'), '--driver'],
                env=env, cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=740)
        report['driver_exit_code'] = p.returncode
        assert p.returncode == 0, 'Profile check failed. See logs.'
        report['driver'] = json.loads((job / 'driver.json').read_text())
    except Exception as exc:
        report['error'] = type(exc).__name__+': '+str(exc)
    finally:
        report['normal_preferences_unchanged'] = prefs_before == helper.snapshot(helper.normal_preferences())
        report['checked_metadata_unchanged'] = before == helper.snapshot(metadata_paths())
        report['checked_metadata_files'] = len(before)
        try:
            verify(bundle, report['manifest_sha256']); verify(previous, manifest['previous_manifest_sha256'])
            verify(earlier, prior['previous_manifest_sha256']); verify(base, e_manifest['base_manifest_sha256'])
            report['bundles_unchanged'] = True
        except Exception:
            report['bundles_unchanged'] = False
    report['passed'] = bool(not report.get('error') and report.get('driver',{}).get('passed') and all(report[k] for k in
        ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged')))
    (job / 'receipt.json').write_text(json.dumps(report, indent=2)+'\n', encoding='ascii')
    text = 'FRELLED STAGE 3G PROFILE REPORT\n\n'+json.dumps(report, indent=2, ensure_ascii=True)
    for path in sorted(job.glob('*.log')):
        text += '\n\nLOG: '+path.name+'\n\n'+path.read_text(encoding='utf-8', errors='replace')
    name = 'WINDOWS_STAGE3G_PROFILE_REPORT.txt' if os.name == 'nt' else 'LINUX_STAGE3G_PROFILE_REPORT.txt'
    destination = job / name; destination.write_bytes(text.encode('ascii', errors='backslashreplace'))
    print('Report to return:\n'+str(destination), flush=True)
    print('Checks passed.' if report['passed'] else 'Check incomplete/failed. Return the report anyway.')
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    if '--entry' in sys.argv:
        source = Path(os.environ['FRELLED_STAGE3G_BUNDLE']) / 'source/FRELLED 6/viewer'
        sys.path.insert(0, str(source))
        from worker_bootstrap import wait_for_start
        if '--contained' in sys.argv and not wait_for_start():
            raise RuntimeError('Missing ownership handshake')
        entry = sys.argv[sys.argv.index('--entry')+1]
        # cmd.exe reparses /c differently from ordinary executable argv. Its
        # outer quote pair is required when the batch filename contains '&'.
        command = 'cmd.exe /d /s /c ""'+entry+'""' if os.name == 'nt' else ['sh',entry]
        raise SystemExit(subprocess.call(command))
    if '--driver' in sys.argv:
        raise SystemExit(driver())
    if not 2 <= len(sys.argv) <= 5:
        raise SystemExit('Usage: python3 RUN_PROFILE_TEST.py BLENDER [Stage3F [Stage3E [Stage3C]]]')
    bundle = Path(__file__).resolve().parent
    previous = Path(sys.argv[2]).expanduser() if len(sys.argv)>2 else bundle.parent/'FRELLED_Linux_Stage3F_Launchers'
    earlier = Path(sys.argv[3]).expanduser() if len(sys.argv)>3 else bundle.parent/'FRELLED_Linux_Stage3E_Viewer_r2'
    base = Path(sys.argv[4]).expanduser() if len(sys.argv)>4 else bundle.parent/'FRELLED_Linux_Stage3C'
    raise SystemExit(run(bundle, Path(sys.argv[1]).expanduser(), previous, earlier, base))
