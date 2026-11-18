"""Offline installed-viewer test. Reuses the passing Stage 3G private dependencies."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify(folder, expected=None):
    if expected:
        assert sha(folder/'manifest.json') == expected, 'Unexpected predecessor bundle'
    manifest = json.loads((folder/'manifest.json').read_text())
    for name, row in manifest['files'].items():
        path = (folder/name).resolve(strict=True)
        assert path.is_relative_to(folder) and sha(path) == row['sha256'], name
    return manifest


def run(bundle, blender, previous, ui_only=False):
    manifest = verify(bundle)
    verify(previous, manifest['previous_manifest_sha256'])
    candidates = (previous.parent/'Jobs').glob('g-*') if os.name == 'nt' else (previous/'Beta Release Testing').glob('stage3g-*')
    selected = None
    for old in sorted(candidates, key=lambda p:p.stat().st_mtime, reverse=True):
        try:
            row = json.loads((old/'receipt.json').read_text())
            if row['passed'] and row['manifest_sha256'] == manifest['previous_manifest_sha256']:
                selected = row; break
        except (OSError, ValueError, KeyError):
            pass
    assert selected, 'Keep the passing Stage 3G job and its private dependencies.'
    old_job = Path(selected['job']).resolve(strict=True)
    context = json.loads((old_job/'context.json').read_text())
    site = Path(context['site']).resolve(strict=True)
    assert site.name == 'site-packages' and site.parent.name == 'python3.13'
    profile = load('profile', bundle/'launch_profile.py')
    helper = load('preservation', bundle/'preservation.py')
    output = bundle.parent/'Jobs' if os.name == 'nt' else bundle/'Beta Release Testing'
    output.mkdir(exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='h-', dir=output)).resolve()
    # No science products in this batch. Still budget the longest expected
    # installed module path and one future work_paths job filename explicitly.
    expected_paths = [job/'p/resources/extensions/frelled_h/frelled_stage3h/viewer/display_animation_worker.py',
        job/'w/Work/Jobs/installation'/('0'*32)/'result.json']
    if os.name == 'nt':
        assert max(map(lambda p:len(str(p)), expected_paths)) < 240
    env = profile.environment(job/'p')
    for folder in ('Work','Image Repository'):
        (job/'w'/folder).mkdir(parents=True)
    env.update(FRELLED_WORK_DIR=str(job/'w/Work'), FRELLED_IMAGE_REPOSITORY=str(job/'w/Image Repository'))
    env.update(FRELLED_H_JOB=str(job), FRELLED_H_BUNDLE=str(bundle), FRELLED_H_SITE=str(site))
    before_prefs = helper.snapshot(helper.normal_preferences())
    prefix = blender.parent/'5.2/python'
    metadata = lambda: [p for root in (site, prefix/'Lib/site-packages', prefix/'lib/python3.13/site-packages')
        for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD') for p in root.glob(pattern)]
    before_metadata = helper.snapshot(metadata())
    report = dict(passed=False, job=str(job), previous_job=str(old_job), site=str(site),
        manifest_sha256=sha(bundle/'manifest.json'), ui_only=ui_only,
        scope='Installed viewer registration and load lifecycle with test-supplied dependencies. No release startup or installed project launchers.',
        longest_expected_path=max(len(str(p)) for p in expected_paths), phases={})
    print('New isolated job:\n'+str(job), flush=True)
    def invoke(name, arguments, gui=False):
        command = [str(blender)] + ([] if gui else ['--background']) + ['--enable-autoexec','--python-exit-code','1'] + arguments
        with (job/(name+'.log')).open('w',encoding='utf-8') as log:
            process = subprocess.Popen(command, env=env, cwd=job, stdout=log, stderr=subprocess.STDOUT)
            try:
                code = process.wait(timeout=120)
            except subprocess.TimeoutExpired:
                process.kill(); process.wait()
                raise RuntimeError('Timed out: '+name)
        assert code == 0, name+' failed. See '+str(job/(name+'.log'))
    def check(mode, gui=False):
        invoke(mode, ['--python',str(bundle/'checks.py'),'--',mode], gui=gui)
        result = json.loads((job/(mode+'.json')).read_text())
        report['phases'][mode] = result
        assert result['passed'], result
    try:
        packages = job/'packages'; packages.mkdir()
        invoke('build', ['--command','extension','build','--source-dir',str(bundle/'extension_source'),'--output-dir',str(packages)])
        archive = next(packages.glob('*.zip'))
        invoke('validate', ['--command','extension','validate',str(archive)])
        report['extension_sha256'] = sha(archive)
        check('setup')
        invoke('install', ['--command','extension','install-file','-r','frelled_h',str(archive)])
        if not ui_only:
            check('prepare-layout')
            check('background')
            check('visible', gui=True)
        check('timer', gui=True)
        check('chooser', gui=True)
        invoke('remove', ['--command','extension','remove','frelled_h.frelled_stage3h'])
        check('removed')
    except Exception as exc:
        report['error'] = type(exc).__name__+': '+str(exc)
    finally:
        report['normal_preferences_unchanged'] = before_prefs == helper.snapshot(helper.normal_preferences())
        report['checked_metadata_unchanged'] = before_metadata == helper.snapshot(metadata())
        report['checked_metadata_files'] = len(before_metadata)
        try:
            verify(bundle, report['manifest_sha256']); verify(previous, manifest['previous_manifest_sha256'])
            report['bundles_unchanged'] = True
        except Exception:
            report['bundles_unchanged'] = False
    report['passed'] = not report.get('error') and all(report[k] for k in ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'))
    (job/'receipt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='ascii')
    text = 'FRELLED STAGE 3H INSTALLED VIEWER REPORT\n\n'+json.dumps(report,indent=2)
    for path in sorted(job.glob('*.log')):
        text += '\n\nLOG: '+path.name+'\n\n'+path.read_text(encoding='utf-8',errors='replace')
    destination = job/('WINDOWS' if os.name=='nt' else 'LINUX')
    destination = destination.with_name(destination.name+'_STAGE3H_INSTALLED_REPORT.txt')
    destination.write_bytes(text.encode('ascii',errors='backslashreplace'))
    print('Report to return:\n'+str(destination), flush=True)
    print('Passed.' if report['passed'] else report.get('error', 'Preservation check failed.'))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    # Mint's system python3 may be older than the viewer's Python 3.13. Keep
    # the entry point standard-library-only and move all work to Blender's Python.
    arguments = sys.argv[1:]
    positional = [a for a in arguments if a != '--ui-only']
    if len(positional) not in (1,2):
        raise SystemExit('Usage: python3 RUN_INSTALLED_TEST.py BLENDER [Stage3G folder]')
    blender = Path(positional[0]).expanduser().resolve(strict=True)
    python = blender.parent/'5.2/python/bin'/('python.exe' if os.name == 'nt' else 'python3.13')
    if Path(sys.executable).resolve() != python.resolve(strict=True):
        raise SystemExit(subprocess.call([str(python), '-I', '-B', str(Path(__file__).resolve()), *arguments]))
    ui_only = '--ui-only' in sys.argv
    if ui_only:
        sys.argv.remove('--ui-only')
    if len(sys.argv) not in (2,3):
        raise SystemExit('Usage: python3 RUN_INSTALLED_TEST.py BLENDER [Stage3G folder]')
    bundle = Path(__file__).resolve().parent
    previous = Path(sys.argv[2]).expanduser() if len(sys.argv)==3 else bundle.parent/'FRELLED_Linux_Stage3G_Profile'
    raise SystemExit(run(bundle, blender, previous.resolve(strict=True), ui_only=ui_only))
