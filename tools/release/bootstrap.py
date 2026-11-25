"""Offline FRELLED setup/start service. Uses only the selected Blender's Python."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
MODULE = 'bl_ext.frelled_local.frelled'
DEVELOPER_ID = 'frelled_dev_dependencies'


def load(path):
    spec = importlib.util.spec_from_file_location('_frelled_profile', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def verify(folder):
    folder = Path(folder).resolve()
    record = json.loads((folder / 'kit.json').read_text(encoding='utf-8'))
    for name, digest in record['files'].items():
        path = (folder / name).resolve()
        if not path.is_relative_to(folder) or not path.is_file() or sha(path) != digest:
            raise ValueError('The setup download is incomplete or changed: ' + name)
    return record


def profile_path(override=None, developer=False):
    value = override or os.environ.get('FRELLED_PROFILE_DIR')
    if value:
        return Path(value).expanduser().resolve()
    root = (Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData/Local')) if os.name == 'nt'
            else Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')))
    return (root / 'FRELLED6/profiles' / ('developer-5.2' if developer else 'beta-5.2')).resolve()


def installation(profile, developer=False):
    return profile / 'resources/extensions/frelled_local' / (DEVELOPER_ID if developer else 'frelled')


def developer_carrier(archive, profile):
    """An enabled no-op extension lets Blender manage source-development wheels."""
    folder = profile / 'Packages'
    folder.mkdir(exist_ok=True)
    destination = folder / 'development-dependencies.zip'
    with zipfile.ZipFile(archive) as original, zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_STORED) as result:
        for name in original.namelist():
            if name.startswith(('wheels/', 'licenses/')) or name in ('LICENSE', 'SOURCES.md', 'THIRD_PARTY_NOTICES.md', 'redistribution.json', 'dependency_pins.json', 'release.json', 'launch_profile.py'):
                result.writestr(name, original.read(name))
        manifest = original.read('blender_manifest.toml').decode('utf-8')
        manifest = manifest.replace('id = "frelled"', 'id = "' + DEVELOPER_ID + '"')
        manifest = manifest.replace('name = "FRELLED"', 'name = "FRELLED development dependencies"')
        result.writestr('blender_manifest.toml', manifest)
        result.writestr('__init__.py', '# SPDX-License-Identifier: GPL-3.0-or-later\ndef register():\n    pass\ndef unregister():\n    pass\n')
    return destination


def validate_profile(profile, blender):
    # Installation may only mutate a dedicated profile, never an input tree.
    for protected in (HERE, blender.parent):
        if profile == protected or profile.is_relative_to(protected) or protected.is_relative_to(profile):
            raise ValueError('Choose a separate FRELLED profile outside the setup and Blender folders.')
    marker = profile / 'frelled-profile.json'
    if profile.exists() and any(profile.iterdir()) and not marker.is_file():
        raise ValueError('This nonempty folder is not an owned FRELLED release profile: ' + str(profile))
    if marker.is_file():
        ownership = json.loads(marker.read_text(encoding='utf-8'))
        if ownership.get('schema') != 1 or ownership.get('family') != 'FRELLED6':
            raise ValueError('This folder does not have a valid FRELLED release-profile marker.')


def invoke(blender, env, label, args):
    logs = Path(env['FRELLED_PROFILE_DIR']) / 'SetupLogs'
    logs.mkdir(exist_ok=True)
    from uuid import uuid4
    log = logs / (label + '-' + uuid4().hex[:12] + '.log')
    with log.open('w', encoding='utf-8') as stream:
        p = subprocess.run([str(blender), '--background', '--disable-autoexec',
                            '--python-exit-code', '1', *args], env=env, cwd=HERE,
                           stdout=stream, stderr=subprocess.STDOUT, timeout=240)
    if p.returncode:
        raise RuntimeError(label + ' failed. Details: ' + str(log))
    return str(log)


def validate_blender(blender, env, record):
    target = 'windows-x64' if sys.platform == 'win32' else 'linux-x64' if sys.platform.startswith('linux') else None
    if target != record['platform'] or platform.machine().lower() not in ('amd64', 'x86_64'):
        raise ValueError('This setup download does not match this operating system/processor.')
    if not Path(sys.executable).resolve().is_relative_to(blender.parent):
        raise ValueError('Use the Python supplied with the selected Blender installation.')
    expression = ("import bpy,sys,json,numpy,OpenImageIO; "
                  "print('FRELLED_BASELINE='+json.dumps(dict(blender=list(bpy.app.version), "
                  "python=list(sys.version_info[:3]), python_prefix=sys.prefix, "
                  "numpy=numpy.__version__, OpenImageIO=OpenImageIO.VERSION_STRING)))")
    log = invoke(blender, env, 'baseline', ['--python-expr', expression])
    rows = [line.removeprefix('FRELLED_BASELINE=') for line in Path(log).read_text(encoding='utf-8').splitlines()
            if line.startswith('FRELLED_BASELINE=')]
    if len(rows) != 1:
        raise ValueError('Could not read the selected Blender versions. Details: ' + log)
    actual = json.loads(rows[0])
    if Path(actual['python_prefix']).resolve() != Path(sys.prefix).resolve():
        raise ValueError('Use the Python supplied with the selected Blender installation.')
    tested = dict(blender=[5, 2, 1], python=[3, 13, 13], numpy='2.3.4', OpenImageIO='3.1.13.1')
    differences = []
    for name, expected in tested.items():
        found = actual[name]
        if found != expected:
            text = lambda value: '.'.join(map(str, value)) if isinstance(value, list) else value
            differences.append(f'  {name}: {text(found)} (tested: {text(expected)})')
    if differences:
        print('Warning: these versions differ from the tested FRELLED installation:\n' + '\n'.join(differences), flush=True)
        print('Installation may still work, but incompatible dependencies can prevent it from completing.', flush=True)
        try:
            answer = input('Continue anyway? [y/N] ')
        except (EOFError, KeyboardInterrupt):
            answer = ''
        if answer.strip().lower() not in ('y', 'yes'):
            raise ValueError('Setup cancelled.')
    return log


def main(argv=None):
    parser = argparse.ArgumentParser(description='Install or start FRELLED in its separate profile.')
    parser.add_argument('action', choices=('install', 'start', 'remove', 'prepare-dev', 'start-dev', 'remove-dev', 'verify'))
    parser.add_argument('--blender', default=os.environ.get('FRELLED_BLENDER'))
    parser.add_argument('--profile')
    parser.add_argument('--source-root')
    parser.add_argument('--workspace', help='Explicit first working folder. Existing choices are preserved.')
    parser.add_argument('blend', nargs='?')
    args = parser.parse_args(argv)
    record = verify(HERE)
    if args.action == 'verify':
        print(json.dumps(dict(version=record['version'], platform=record['platform'], verified=True)))
        return 0
    if not args.blender:
        raise ValueError('To select Blender, set FRELLED_BLENDER to its full executable path.')
    blender = Path(args.blender).expanduser().resolve(strict=True)
    developer = args.action in ('prepare-dev', 'start-dev', 'remove-dev')
    profile = profile_path(args.profile, developer)
    validate_profile(profile, blender)
    helper = load(HERE / 'profile_runtime.py')
    if args.action in ('start', 'start-dev'):
        if not (profile / 'frelled-profile.json').is_file():
            raise ValueError('This FRELLED profile is not installed. Run Install_FRELLED first.')
        code = installation(profile, developer)
        if not (code / 'release.json').is_file():
            raise ValueError('FRELLED is missing from this profile. Run Install_FRELLED to restore it.')
        if developer:
            if not args.source_root:
                raise ValueError('To start editable source, provide --source-root.')
            source = Path(args.source_root).expanduser().resolve(strict=True)
            if not (source / 'viewer/__init__.py').is_file():
                raise ValueError('--source-root must name the FRELLED 6 source folder.')
            return load(source / 'launch_profile.py').run(blender, args.blend, profile)
        return load(code / 'launch_profile.py').run(blender, args.blend, profile, MODULE)
    profile.mkdir(parents=True, exist_ok=True)
    with helper.profile_operation(profile):
        marker = profile / 'frelled-profile.json'
        if not marker.exists():
            from uuid import uuid4
            helper.atomic_json(marker, dict(schema=1, family='FRELLED6', channel='beta', developer=developer,
                                            profile=str(profile), id=uuid4().hex))
        ownership = json.loads(marker.read_text(encoding='utf-8'))
        env = helper.environment(profile)
        validate_blender(blender, env, record)
        env['FRELLED_SETUP_PROFILE'] = str(profile)
        env['FRELLED_SETUP_PREVIOUS_PROFILE'] = ownership.get('profile', str(profile))
        invoke(blender, env, 'repository', ['--python', str(HERE / 'blender_setup.py')])
        if args.action in ('remove', 'remove-dev'):
            if installation(profile, developer).exists():
                identity = DEVELOPER_ID if developer else 'frelled'
                invoke(blender, env, 'remove', ['--command', 'extension', 'remove', 'frelled_local.' + identity])
                # Fresh process also completes deferred Windows wheel cleanup.
                invoke(blender, env, 'removed', ['--python', str(HERE / 'blender_setup.py'), '--', 'removed'])
            print('FRELLED removed. Projects, working files and profile settings were retained.')
            return 0
        archive = (HERE / record['extension']).resolve(strict=True)
        if developer:
            archive = developer_carrier(archive, profile)
        # Enabling is required for Blender to prepare the managed wheel site.
        # The source-development carrier registers no viewer classes or handlers.
        installed = installation(profile, developer)
        verification_root = Path(env['BLENDER_USER_EXTENSIONS']) / 'frelled_local' / (DEVELOPER_ID if developer else 'frelled')
        with zipfile.ZipFile(archive) as z:
            expected = {name:hashlib.sha256(z.read(name)).hexdigest() for name in z.namelist() if not name.endswith('/')}
        def installed_matches():
            try:
                return all((verification_root / name).is_file() and sha(verification_root / name) == digest
                           for name, digest in expected.items())
            except OSError:
                return False
        failure = None
        for attempt in range(3):
            try:
                invoke(blender, env, 'install-' + str(attempt + 1), ['--command', 'extension', 'install-file',
                    '-r', 'frelled_local', '-e', str(archive)])
                if installed_matches():
                    break
                failure = 'Blender did not finish installing all expected files.'
            except RuntimeError as exc:
                failure = str(exc)
            if attempt < 2:
                time.sleep(attempt + 1)
        else:
            raise RuntimeError(str(failure) + ' Details are in ' + str(profile / 'SetupLogs'))
        if json.loads((installed / 'release.json').read_text())['version'] != record['version']:
            raise RuntimeError('The installed FRELLED version did not match the setup download.')
        configured = load(installed / 'launch_profile.py')
        if args.workspace and not (profile / 'workspace.json').exists():
            configured.choose_workspace(profile, args.workspace)
        helper.atomic_json(profile / 'installation.json', dict(version=record['version'],
            source_revision=record['source_revision'], blender=str(blender), platform=record['platform']))
        ownership['profile'] = str(profile)
        helper.atomic_json(marker, ownership)
        print('FRELLED ' + record['version'] + ' installed in ' + str(profile))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print('FRELLED: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
