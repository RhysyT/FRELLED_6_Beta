"""Self-contained finished-package exercise, reusable on Windows and Mint."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def extract(archive, folder):
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        assert len(names) == len(set(names)) and not z.testzip()
        assert len({PurePosixPath(n).parts[0] for n in names}) == 1
        for name in names:
            path = PurePosixPath(name)
            assert not path.is_absolute() and '..' not in path.parts and '\\' not in name
            destination = folder.joinpath(*path.parts)
            assert destination.resolve().is_relative_to(folder.resolve())
            destination.parent.mkdir(parents=True, exist_ok=True)
            if not name.endswith('/'):
                destination.write_bytes(z.read(name))
    return folder / PurePosixPath(names[0]).parts[0]


def observer(profile, script, context):
    startup = profile / 'resources/scripts/startup'
    startup.mkdir(parents=True, exist_ok=True)
    path = startup / 'frelled_package_check.py'
    path.write_text('import importlib.util\ndef register():\n'
        '    spec=importlib.util.spec_from_file_location("package_check",'+repr(str(script))+')\n'
        '    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)\n'
        '    module.register('+repr(str(context))+')\n'
        'def unregister():\n    pass\n', encoding='utf-8')
    return path


def update_fixture(kit, destination):
    """Controlled newer-version replacement derived from the finished package."""
    shutil.copytree(kit, destination)
    record = json.loads((destination / 'kit.json').read_text())
    original_version = record['version']
    updated = original_version.rsplit('.', 1)
    updated = updated[0] + '.' + str(int(updated[1]) + 1)
    package = destination / record['extension']
    with zipfile.ZipFile(package) as z:
        data = {name:z.read(name) for name in z.namelist()}
    data['blender_manifest.toml'] = data['blender_manifest.toml'].replace(
        ('version = ' + json.dumps(original_version)).encode(), ('version = ' + json.dumps(updated)).encode())
    release = json.loads(data['release.json']); release['version'] = updated
    release['controlled_test_fixture'] = True
    data['release.json'] = (json.dumps(release, indent=2)+'\n').encode()
    files = {name:hashlib.sha256(content).hexdigest() for name,content in data.items() if name != 'package-files.json'}
    data['package-files.json'] = (json.dumps(files, indent=2)+'\n').encode()
    with zipfile.ZipFile(package, 'w', compression=zipfile.ZIP_STORED) as z:
        for name, content in sorted(data.items()):
            z.writestr(name, content)
    record['version'] = updated
    record['files'][record['extension']] = sha(package)
    (destination / 'kit.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    return updated


def run(args):
    blender = Path(args.blender).expanduser().resolve(strict=True)
    python = blender.parent / '5.2/python/bin' / ('python.exe' if os.name == 'nt' else 'python3.13')
    if Path(sys.executable).resolve() != python.resolve():
        return subprocess.call([str(python), '-I', '-B', str(Path(__file__)), *sys.argv[1:]])
    root = Path(args.output).resolve() if args.output else (HERE.parent.parent / 'Beta Release Testing/B4'
        if HERE.name == 'tools' else HERE / 'Beta Release Testing')
    root.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='t-', dir=root)).resolve()
    assert not job.is_relative_to(blender.parent)
    expected = job / 'w/Work/Jobs/display-animation' / ('a'*32) / 'transient' / ('images-'+'a'*32) / 'XY/channel_000001.png'
    if os.name == 'nt':
        assert len(str(expected)) < 240, expected
    support = HERE / 'release' if (HERE / 'release').is_dir() else HERE / 'checks'
    fixture = HERE / 'stage3m_observer.py' if (HERE / 'stage3m_observer.py').exists() else HERE / 'science_fixture.py'
    assert fixture.is_file()
    report = dict(passed=False, job=str(job), phases={}, setup_sha256=sha(args.setup), developer_sha256=sha(args.developer),
                  check_runner_sha256=sha(Path(__file__)), science_fixture_sha256=sha(fixture),
                  support_sha256={p.name:sha(p) for p in support.glob('check_*.py')})
    checks = report['phases']
    if (HERE / 'handoff.json').is_file():
        handoff = json.loads((HERE / 'handoff.json').read_text())
        for name, digest in handoff['files'].items():
            path = (HERE / name).resolve()
            assert path.is_relative_to(HERE) and sha(path) == digest, name
        report['handoff_manifest_sha256'] = sha(HERE / 'handoff.json')
    # Snapshot only normal preferences and stock metadata. Never mutate them.
    config = (Path(os.environ['APPDATA']) / 'Blender Foundation/Blender/5.2/config' if os.name == 'nt'
              else Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')) / 'blender/5.2/config')
    protected_paths = list(config.glob('*'))
    prefix = blender.parent / '5.2/python'
    protected_paths += [p for site in (prefix/'Lib/site-packages', prefix/'lib/python3.13/site-packages')
                        for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD') for p in site.glob(pattern)]
    protected = {str(p):sha(p) for p in protected_paths if p.is_file()}
    kit = extract(args.setup, job / 'kits')
    bootstrap = load('setup', kit / 'bootstrap.py')
    record = bootstrap.verify(kit)
    report.update(version=record['version'], source_revision=record['source_revision'], platform=record['platform'])
    helper = load('profile', kit / 'profile_runtime.py')
    profile = job / 'p'
    installed = bootstrap.installation(profile)
    processes = []

    def command(label, argv, env=None, timeout=240):
        print(label, flush=True)
        with (job / (label + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(argv, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        assert result.returncode == 0, label + ' failed. See ' + str(job / (label + '.log'))

    def setup(label, action, selected_kit=None, selected_profile=None, more=()):
        command(label, [str(python), '-I', '-B', str((selected_kit or kit) / 'bootstrap.py'), action,
            '--blender', str(blender), '--profile', str(selected_profile or profile), *more])

    def gui(label, argv, *, expected=0, timeout=360):
        print(label, flush=True)
        tree_module = load('process_tree', installed / 'viewer/process_tree.py')
        with (job / (label + '.log')).open('w', encoding='utf-8') as log:
            tree = tree_module.ProcessTree(64)
            try:
                process = tree.start([str(python), '-I', '-B', str(Path(__file__)), '--launch-json', json.dumps(argv)], log)
                processes.append(process)
                result = process.wait(timeout=timeout)
                assert expected is None or result == expected, label + ' failed. See log.'
                deadline = time.monotonic() + 5
                while tree.counts()[0] and time.monotonic() < deadline:
                    time.sleep(.05)
                assert tree.counts()[0] == 0, 'Owned GUI descendants remain'
            finally:
                tree.close()
        return result

    def inspect_result(label):
        result = json.loads((job / (label + '.json')).read_text())
        assert result['passed'], result
        checks[label] = result

    try:
        setup('install', 'install', more=('--workspace', str(job / 'w')))
        assert (installed / 'release.json').is_file()
        checks['installed_identity'] = str(installed)
        context = job / 'context.json'
        probe = observer(profile, fixture, context)
        for phase in ('first', 'reopen'):
            context.write_text(json.dumps(dict(job=str(job), installation=str(installed), module=bootstrap.MODULE,
                                              phase=phase)), encoding='utf-8')
            if phase == 'first':
                gui(phase, [str(python), '-I', '-B', str(kit / 'bootstrap.py'), 'start',
                    '--blender', str(blender), '--profile', str(profile)])
            else:
                # Move the extracted kit, checking both resolved endpoints first.
                moved = job / 'moved kit β'
                assert kit.resolve().is_relative_to(job) and moved.resolve().is_relative_to(job)
                kit.rename(moved); kit = moved
                launcher = job / 'Project' / ('Open_Science.cmd' if os.name == 'nt' else 'Open_Science.sh')
                argv = [os.environ.get('COMSPEC', 'cmd.exe'), '/d', '/c', str(launcher)] if os.name == 'nt' else ['sh', str(launcher)]
                gui(phase, argv)
            inspect_result(phase)
        probe.rename(probe.with_suffix('.disabled'))
        env = helper.environment(profile)
        command('resources', [str(blender), '--background', '--enable-autoexec', '--python-exit-code', '1',
            '--python', str(support / 'check_resources.py'), '--', str(job), str(installed)], env)
        inspect_result('resources')
        runtime = load('runtime', installed / 'viewer/runtime_locations.py')
        tree_module = load('tree', installed / 'viewer/process_tree.py')
        site = profile / 'resources/extensions/.local/lib/python3.13/site-packages'
        with (job / 'spectrum.log').open('w', encoding='utf-8') as log:
            tree = tree_module.ProcessTree(1)
            qt_env = runtime.spectrum_environment()
            qt_env.update({k:v for k,v in env.items() if k.startswith(('BLENDER_', 'PYTHON', 'MPL', 'ASTROPY', 'APPDATA', 'LOCALAPPDATA', 'XDG_', 'TMP', 'TEMP'))})
            try:
                process = tree.start([str(python), '-I', '-B', str(installed / 'viewer/worker_bootstrap.py'),
                    '--site', str(site), '--', str(support / 'check_spectrum.py'), '--installation', str(installed),
                    '--job', str(job), '--directory', str(job / 'plot')], log, env=qt_env)
                processes.append(process)
                deadline = time.monotonic() + 90
                while not (job / 'spectrum.json').is_file():
                    assert process.poll() is None and time.monotonic() < deadline, 'Native spectrum failed/timed out. See spectrum.log'
                    time.sleep(.2)
                inspect_result('spectrum')
                tree.stop()
                assert process.poll() is not None and tree.counts()[0] == 0
                checks['owned_qt_cancelled'] = True
            finally:
                tree.close()
        protected_project = {str(p):sha(p) for p in (job / 'Project/Science.blend',
            job / 'Project' / ('Open_Science.cmd' if os.name == 'nt' else 'Open_Science.sh'), profile / 'workspace.json')}
        scipy_metadata = next(site.glob('scipy-*.dist-info/METADATA'))
        hidden = scipy_metadata.with_name('METADATA.stage4b-hidden')
        assert scipy_metadata.resolve().is_relative_to(site.resolve()) and not hidden.exists()
        scipy_metadata.rename(hidden)
        try:
            refusal = gui('dependency-refusal', [str(python), '-I', '-B', str(kit / 'bootstrap.py'), 'start',
                '--blender', str(blender), '--profile', str(profile), str(job / 'Project/Science.blend')], expected=None, timeout=60)
            detail = (job / 'dependency-refusal.log').read_text(encoding='utf-8', errors='replace')
            checks['dependency_refusal'] = dict(returncode=refusal, message=detail)
            assert refusal and 'scipy' in detail.lower(), checks['dependency_refusal']
        finally:
            hidden.rename(scipy_metadata)
        assert all(sha(p) == value for p,value in protected_project.items())
        checks['missing_dependency_refused_preserving_project'] = True
        update = job / 'update kit'
        version = update_fixture(kit, update)
        setup('update', 'install', selected_kit=update)
        assert json.loads((installed / 'release.json').read_text())['version'] == version
        assert all(sha(p) == value for p,value in protected_project.items())
        checks['controlled_newer_version_update'] = version
        setup('remove', 'remove', selected_kit=update)
        assert not installed.exists()
        assert all(sha(p) == value for p,value in protected_project.items())
        setup('reinstall', 'install')
        probe.with_suffix('.disabled').rename(probe)
        context.write_text(json.dumps(dict(job=str(job), installation=str(installed), module=bootstrap.MODULE,
                                          phase='reopen')), encoding='utf-8')
        gui('reinstalled-reopen', [str(python), '-I', '-B', str(kit / 'bootstrap.py'), 'start',
            '--blender', str(blender), '--profile', str(profile), str(job / 'Project/Science.blend')])
        inspect_result('reopen')
        checks['remove_reinstall_preserves_project'] = all(sha(p) == value for p,value in protected_project.items())
        probe.rename(probe.with_suffix('.disabled'))
        previous_profile = profile
        moved_profile = job / 'r'
        assert profile.resolve().is_relative_to(job) and moved_profile.resolve().is_relative_to(job)
        profile.rename(moved_profile)
        profile = moved_profile
        installed = bootstrap.installation(profile)
        if args.relocation_blender:
            alternate = Path(args.relocation_blender).resolve(strict=True)
            assert alternate != blender and sha(alternate) == sha(blender)
            blender = alternate
            python = blender.parent / '5.2/python/bin' / ('python.exe' if os.name == 'nt' else 'python3.13')
        setup('relocation-reinstall', 'install')
        launcher = job / 'Project' / ('Open_Science.cmd' if os.name == 'nt' else 'Open_Science.sh')
        relocation = dict(installation=str(installed), profile=str(profile), blender=str(blender),
            project=str(job / 'Project/Science.blend'), launcher=str(launcher), save=True,
            result=str(job / 'relocation.json'))
        context.write_text(json.dumps(relocation), encoding='utf-8')
        relocation_probe = observer(profile, support / 'check_relocation.py', context)
        gui('relocation-open-save', [str(python), '-I', '-B', str(kit / 'bootstrap.py'), 'start',
            '--blender', str(blender), '--profile', str(profile), str(job / 'Project/Science.blend')])
        inspect_result('relocation')
        relocation.update(save=False, result=str(job / 'relocation-launcher.json'))
        context.write_text(json.dumps(relocation), encoding='utf-8')
        argv = [os.environ.get('COMSPEC', 'cmd.exe'), '/d', '/c', str(launcher)] if os.name == 'nt' else ['sh', str(launcher)]
        gui('relocation-generated-launcher', argv)
        inspect_result('relocation-launcher')
        assert not previous_profile.exists()
        checks['blender_location_changed'] = bool(args.relocation_blender)
        relocation_probe.rename(relocation_probe.with_suffix('.relocation-disabled'))
        developer = extract(args.developer, job / 'dev')
        assert (developer / 'AGENTS.md').is_file() and (developer / 'docs/DEVELOPMENT_WRITING_GUIDE.md').is_file()
        assert not (developer / 'docs/TechGuide.md').exists()
        developer_record = json.loads((developer / 'developer-release.json').read_text())
        assert developer_record['source_revision'] == report['source_revision']
        assert all(sha(developer / p) == h for p,h in developer_record['files'].items())
        dev_profile = job / 'd'
        setup('prepare-developer', 'prepare-dev', selected_profile=dev_profile, more=('--workspace', str(job / 'dw')))
        source = developer / 'FRELLED 6'
        context.write_text(json.dumps(dict(source=str(source), result=str(job / 'developer.json'))), encoding='utf-8')
        observer(dev_profile, support / 'check_developer.py', context)
        gui('editable-source', [str(python), '-I', '-B', str(kit / 'bootstrap.py'), 'start-dev', '--blender', str(blender),
            '--profile', str(dev_profile), '--source-root', str(source)])
        inspect_result('developer')
        after_paths = list(config.glob('*'))
        after_paths += [p for site_root in (prefix/'Lib/site-packages', prefix/'lib/python3.13/site-packages')
                        for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD') for p in site_root.glob(pattern)]
        after = {str(p):sha(p) for p in after_paths if p.is_file()}
        checks['normal_preferences_stock_metadata_preserved'] = protected == after
        assert checks['normal_preferences_stock_metadata_preserved']
        checks['checked_protected_files'] = len(protected)
        checks['owned_controllers_exited'] = all(p.poll() is not None for p in processes)
        assert checks['owned_controllers_exited']
        report['passed'] = True
    except Exception:
        report['error'] = traceback.format_exc()
    finally:
        for p in processes:
            if p.poll() is None:
                p.kill(); p.wait(timeout=10)
        (job / 'result.json').write_text(json.dumps(report, indent=2, ensure_ascii=True)+'\n', encoding='ascii')
        (job / 'REPORT.txt').write_text('FRELLED STAGE 4B PACKAGE CHECK\n' + json.dumps(report, indent=2, ensure_ascii=True)+'\n', encoding='ascii')
        returned = [job / 'REPORT.txt', job / 'result.json', *job.glob('*.png'), *job.glob('*.log'),
                    *(job / 'Project/Movies').glob('*.png')]
        with zipfile.ZipFile(job / 'Return_Results.zip', 'x', compression=zipfile.ZIP_DEFLATED) as z:
            for path in returned:
                if path.is_file():
                    z.write(path, path.relative_to(job).as_posix())
    print(json.dumps(dict(passed=report['passed'], job=str(job), phases=list(checks), error=report.get('error')), indent=2))
    return int(not report['passed'])


if __name__ == '__main__':
    if '--launch-json' in sys.argv:
        assert '--contained' in sys.argv and sys.stdin.buffer.readline() == b'FRELLED_START\n'
        raise SystemExit(subprocess.call(json.loads(sys.argv[sys.argv.index('--launch-json') + 1])))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--blender', required=True)
    parser.add_argument('--setup')
    parser.add_argument('--developer')
    parser.add_argument('--output')
    parser.add_argument('--relocation-blender', help='Optional identical clean Blender at another location for the explicit recovery check.')
    args = parser.parse_args()
    for field, pattern in [('setup', '*-linux-x64-setup.zip' if os.name != 'nt' else '*-windows-x64-setup.zip'),
                           ('developer', '*-developer.zip')]:
        if not getattr(args, field):
            choices = list(HERE.glob(pattern))
            if len(choices) != 1:
                parser.error('Provide --' + field + ' or keep exactly one matching download beside this runner.')
            setattr(args, field, str(choices[0]))
    raise SystemExit(run(args))
