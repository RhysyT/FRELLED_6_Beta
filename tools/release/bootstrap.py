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
import zipfile

HERE = Path(__file__).resolve().parent
MODULE = 'bl_ext.frelled_local.frelled'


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


def installation(profile):
    return profile / 'resources/extensions/frelled_local/frelled'


def validate_profile(profile, blender):
    # Installation may only mutate a dedicated profile, never an input tree.
    for protected in (HERE, blender.parent):
        if profile == protected or profile.is_relative_to(protected) or protected.is_relative_to(profile):
            raise ValueError('Choose a separate FRELLED profile outside the setup and Blender folders.')
    marker = profile / 'frelled-profile.json'
    if profile.exists() and any(profile.iterdir()) and not marker.is_file():
        raise ValueError('This nonempty folder is not an owned FRELLED release profile: ' + str(profile))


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
    python = blender.parent / '5.2/python/bin' / ('python.exe' if os.name == 'nt' else 'python3.13')
    if not python.is_file() or Path(sys.executable).resolve() != python.resolve():
        raise ValueError('Use the Python supplied with the selected Blender 5.2.1 installation.')
    expression = ("import bpy,sys; assert bpy.app.version == (5,2,1), 'Blender 5.2.1 is required'; "
                  "assert sys.version_info[:3] == (3,13,13), 'Unexpected Blender Python version'; "
                  "import numpy,OpenImageIO; assert numpy.__version__ == '2.3.4'; "
                  "assert OpenImageIO.VERSION_STRING == '3.1.13.1'")
    return invoke(blender, env, 'baseline', ['--python-expr', expression])


def main(argv=None):
    parser = argparse.ArgumentParser(description='Install or start FRELLED in its separate profile.')
    parser.add_argument('action', choices=('install', 'start', 'remove', 'prepare-dev', 'start-dev', 'verify'))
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
    developer = args.action in ('prepare-dev', 'start-dev')
    profile = profile_path(args.profile, developer)
    validate_profile(profile, blender)
    helper = load(HERE / 'profile_runtime.py')
    if args.action in ('start', 'start-dev'):
        if not (profile / 'frelled-profile.json').is_file():
            raise ValueError('This FRELLED profile is not installed. Run Install_FRELLED first.')
        code = installation(profile)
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
            helper.atomic_json(marker, dict(schema=1, family='FRELLED6', channel='beta', developer=developer))
        env = helper.environment(profile)
        validate_blender(blender, env, record)
        env['FRELLED_SETUP_PROFILE'] = str(profile)
        invoke(blender, env, 'repository', ['--python', str(HERE / 'blender_setup.py')])
        if args.action == 'remove':
            if installation(profile).exists():
                invoke(blender, env, 'remove', ['--command', 'extension', 'remove', 'frelled_local.frelled'])
                # Fresh process also completes deferred Windows wheel cleanup.
                invoke(blender, env, 'removed', ['--python', str(HERE / 'blender_setup.py'), '--', 'removed'])
            print('FRELLED removed. Projects, working files and profile settings were retained.')
            return 0
        archive = (HERE / record['extension']).resolve(strict=True)
        # No --enable: the dedicated start route activates the installed runtime.
        invoke(blender, env, 'install', ['--command', 'extension', 'install-file',
                                       '-r', 'frelled_local', str(archive)])
        installed = installation(profile)
        if json.loads((installed / 'release.json').read_text())['version'] != record['version']:
            raise RuntimeError('The installed FRELLED version did not match the setup download.')
        configured = load(installed / 'launch_profile.py')
        if args.workspace and not (profile / 'workspace.json').exists():
            configured.choose_workspace(profile, args.workspace)
        helper.atomic_json(profile / 'installation.json', dict(version=record['version'],
            source_revision=record['source_revision'], blender=str(blender), platform=record['platform']))
        print('FRELLED ' + record['version'] + ' installed in ' + str(profile))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print('FRELLED: ' + str(exc), file=sys.stderr)
        raise SystemExit(1)
