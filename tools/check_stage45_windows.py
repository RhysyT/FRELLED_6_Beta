"""Isolated stock-Windows direct-install exercise. Outputs stay outside Git."""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TESTING = ROOT.parent / 'Beta Release Testing'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job', required=True)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--phases', nargs='+', default=['install', 'reopen', 'lifecycle', 'source', 'legacy',
        'update', 'verify-update', 'remove', 'verify-remove', 'reinstall'])
    args = parser.parse_args()
    assert args.job.isalnum() and len(args.job) <= 4
    os.environ['FRELLED_WORK_DIR'] = str(TESTING / 'S45')
    paths = load('stage45_paths', ROOT / 'FRELLED 6/viewer/work_paths.py')
    job = paths.directory(args.job)
    assert not (job / 'report.json').exists(), 'Preserve the earlier job. Choose another short name.'
    profile = load('stage45_profile', ROOT / 'FRELLED 6/launch_profile.py')
    support = load('stage45_preservation', ROOT / 'tools/stage3c_runner.py')
    blender = TESTING / 'Blender/blender-5.2.1-windows-x64/blender.exe'
    protected = support.normal_preferences()
    protected += [ROOT / 'FRELLED 6/FRELLED_v6.0.0_dev.blend', ROOT / 'Roadmap.md', ROOT / 'AGENTS.md']
    protected += list((ROOT / 'FRELLED 6/docs').rglob('*'))
    for installation in (blender.parent, ROOT.parent / 'blender-5.2.1-windows-x64'):
        for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD'):
            protected += list((installation / '5.2/python/Lib/site-packages').glob(pattern))
    before = support.snapshot(protected)
    (job / 'protected-before.json').write_text(json.dumps(before, indent=2), encoding='utf-8')
    env = profile.environment(job / 'p')
    # Exercise an ordinary Windows path, without the launcher's namespace prefix.
    extension_root = job / 'plain-extensions'
    extension_root.mkdir(exist_ok=True)
    env['BLENDER_USER_EXTENSIONS'] = str(extension_root)
    for key in list(env):
        if key.startswith('FRELLED_'):
            del env[key]
    env['FRELLED_STAGE45_JOB'] = str(job)
    report = dict(passed=False, job=str(job), phases={})
    science_path = job / 'w/Work/Jobs/display-animation' / ('a'*32) / 'transient' / ('images-'+'a'*32) / 'XY/channel_000001.png'
    report['longest_expected_science_path'] = len(str(science_path))
    assert report['longest_expected_science_path'] < 240

    def run(name, arguments, gui=False, timeout=300):
        with (job / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run([str(blender), *([] if gui else ['--background']),
                '--enable-autoexec', '--python-exit-code', '1',
                *(['--enable-event-simulate', '--window-geometry', '40', '40', '1400', '1000'] if gui else []),
                *arguments], env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        assert result.returncode == 0, name + ' failed: ' + str(job / (name + '.log'))

    try:
        if args.archive:
            archive = args.archive.resolve(strict=True)
        else:
            # A labelled development fixture lets us test before committing/building.
            original = TESTING / 'B4/n23/packages/FRELLED-6.0.0-beta.4-windows-x64-setup.zip'
            with zipfile.ZipFile(original) as kit:
                inner = next(n for n in kit.namelist() if n.endswith('/frelled-6.0.0-beta.4-windows-x64.zip'))
                content = kit.read(inner)
            archive = job / 'prototype.zip'
            with zipfile.ZipFile(io.BytesIO(content)) as old, zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_STORED) as new:
                for name in old.namelist():
                    if name.startswith(('viewer/', 'frelled_animation/')) and name.endswith('.py'):
                        continue
                    if name in ('__init__.py', 'launch_profile.py', 'installed_dependencies.py', 'package-files.json'):
                        continue
                    data = old.read(name)
                    if name == 'blender_manifest.toml':
                        data = data.replace(b'6.0.0-beta.4', b'6.0.0-beta.20261130.1')
                    new.writestr(name, data)
                for package in ('viewer', 'frelled_animation'):
                    for path in (ROOT / 'FRELLED 6' / package).glob('*.py'):
                        new.write(path, package + '/' + path.name)
                for name in ('launch_profile.py', 'installed_dependencies.py', 'extension_entry.py'):
                    new.write(ROOT / 'FRELLED 6' / name, name)
                new.write(ROOT / 'tools/stage3h_extension/__init__.py', '__init__.py')
            report['controlled_development_fixture'] = True
        env['FRELLED_STAGE45_ARCHIVE'] = str(archive)
        report.update(archive=str(archive), archive_sha256=sha(archive))
        updated_archive = job / 'update.zip'
        with zipfile.ZipFile(archive) as original, zipfile.ZipFile(updated_archive, 'x', compression=zipfile.ZIP_STORED) as updated:
            import tomllib
            version = tomllib.loads(original.read('blender_manifest.toml').decode())['version']
            prefix, last = version.rsplit('.', 1)
            next_version = prefix + '.' + str(int(last)+1)
            updated_inventory = {}
            for name in original.namelist():
                if name == 'package-files.json':
                    continue
                data = original.read(name)
                if name == 'blender_manifest.toml':
                    data = data.replace(('version = ' + json.dumps(version)).encode(), ('version = ' + json.dumps(next_version)).encode())
                elif name == 'release.json':
                    record = json.loads(data)
                    record.update(version=next_version, controlled_update_fixture=True)
                    data = (json.dumps(record, indent=2)+'\n').encode()
                updated.writestr(name, data)
                updated_inventory[name] = hashlib.sha256(data).hexdigest()
            updated.writestr('package-files.json', json.dumps(updated_inventory, indent=2)+'\n')
        env['FRELLED_STAGE45_UPDATE'] = str(updated_archive)
        env['FRELLED_STAGE45_NEXT_VERSION'] = next_version
        probe = str(ROOT / 'tools/stage45_windows_probe.py')
        run('setup', ['--factory-startup', '--python', probe, '--', 'setup'])
        for phase in args.phases:
            if phase in ('source', 'legacy'):
                env.update(FRELLED_WORK_DIR=str(job / 'w/Work'), FRELLED_IMAGE_REPOSITORY=str(job / 'w/Image Repository'),
                           FRELLED_MANAGEMENT_SETTINGS=str(job / 'compatibility-management.json'))
            if phase == 'legacy':
                env['FRELLED_EXTENSION_MODULE'] = 'bl_ext.user_default.frelled'
            arguments = ([str(ROOT / 'FRELLED 6/FRELLED_v6.0.0_dev.blend')] if phase == 'source' else [])
            run(phase, [*arguments, '--python', probe, '--', phase], gui=True, timeout=480)
            for key in list(env):
                if key.startswith('FRELLED_') and not key.startswith('FRELLED_STAGE45_'):
                    del env[key]
            result = json.loads((job / (phase + '.json')).read_text())
            report['phases'][phase] = result
            assert result['passed'], phase + ': ' + str(result.get('error'))
            print(phase + ': ' + str(len(result['checks'])) + ' checks passed', flush=True)
        report['passed'] = True
    finally:
        report['protected_files'] = len(before)
        report['changed_protected_files'] = [p for p,h in before.items() if not Path(p).is_file() or sha(p) != h]
        report['passed'] = report['passed'] and not report['changed_protected_files']
        (job / 'report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        print(json.dumps(dict(job=str(job), passed=report['passed'], protected=len(before),
                             changed=report['changed_protected_files'])), flush=True)


if __name__ == '__main__':
    main()
