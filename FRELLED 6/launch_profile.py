"""Isolated source-viewer profile and working-folder contract. Standard library only."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

SOURCE = Path(__file__).resolve().parent


@contextmanager
def profile_operation(profile):
    """Serialize setup and running viewers, including generated project launchers."""
    profile = Path(profile)
    profile.mkdir(parents=True, exist_ok=True)
    with (profile / '.operation.lock').open('a+b') as stream:
        stream.seek(0, 2)
        if not stream.tell():
            stream.write(b'\0')
            stream.flush()
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError('This FRELLED profile is already running or being installed. Close it before retrying.') from exc
        try:
            yield
        finally:
            if os.name == 'nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def canonical(value):
    path = os.path.realpath(Path(value).expanduser())
    if path.startswith('\\\\?\\UNC\\'):
        path = '\\\\'+path[8:]
    elif path.startswith('\\\\?\\'):
        path = path[4:]
    return Path(path)


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    try:
        temporary.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8', newline='\n')
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def profile_directory(override=None, *, installed=False):
    value = override or os.environ.get('FRELLED_PROFILE_DIR')
    if value:
        path = canonical(value)
    else:
        root = (Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData/Local')) if os.name == 'nt' else
                Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config')))
        identity = hashlib.sha256(str(SOURCE).encode('utf-8')).hexdigest()[:12]
        path = (root / 'FRELLED6/profiles' / identity).resolve()
    managed = installed and SOURCE.is_relative_to(path / 'resources/extensions')
    if not managed and (path == SOURCE.parent or path.is_relative_to(SOURCE.parent) or SOURCE.parent.is_relative_to(path)):
        raise ValueError('The launch profile must be outside the FRELLED source installation.')
    return path


def workspace_layout(value, profile):
    if not str(value).strip():
        raise ValueError('Choose a working folder.')
    root = canonical(value)
    for protected in (SOURCE.parent, canonical(profile)):
        if root == protected or root.is_relative_to(protected) or protected.is_relative_to(root):
            raise ValueError('Choose a working folder separate from the FRELLED source and launch profile.')
    paths = dict(root=root, images=root / 'Image Repository', work=root / 'Work',
                 jobs=root / 'Work/Jobs', logs=root / 'Work/Logs')
    for path in paths.values():
        if not path.resolve().is_relative_to(root):
            raise ValueError('A working subfolder points outside the chosen folder.')
        if path.exists() and not path.is_dir():
            raise ValueError('A required working subfolder is already a file: '+str(path))
    return paths


def choose_workspace(profile, value):
    paths = workspace_layout(value, profile)
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    atomic_json(Path(profile) / 'workspace.json', dict(schema=1, workspace=str(paths['root'])))
    return paths


def configured_workspace(profile):
    config = Path(profile) / 'workspace.json'
    if not config.exists():
        return None
    value = json.loads(config.read_text(encoding='utf-8'))
    if value.get('schema') != 1 or not isinstance(value.get('workspace'), str):
        raise ValueError('The working-folder setting could not be read.')
    paths = workspace_layout(value['workspace'], profile)
    if not paths['root'].is_dir():
        raise ValueError('The saved working folder is not available.')
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def apply_workspace(env, paths):
    repository = paths['images']
    management = env.get('FRELLED_MANAGEMENT_SETTINGS')
    if management and Path(management).is_file():
        # Preserve an explicit central-repository choice made in Project management.
        settings = json.loads(Path(management).read_text(encoding='utf-8'))
        if settings.get('repository'):
            repository = canonical(settings['repository'])
            if repository.is_relative_to(SOURCE.parent):
                raise ValueError('The central image repository points inside the FRELLED source installation.')
    env.update(FRELLED_WORK_DIR=str(paths['work']), FRELLED_IMAGE_REPOSITORY=str(repository))


def environment(profile, inherited=None):
    parent = dict(os.environ if inherited is None else inherited)
    hint = parent.get('FRELLED_WORKSPACE_SUGGESTION')
    env = {k:v for k,v in parent.items() if not k.startswith(('BLENDER_', 'FRELLED_', 'PYTHON', 'QT_', 'QML'))}
    for key, folder in {
        'BLENDER_USER_RESOURCES':'resources', 'BLENDER_USER_CONFIG':'resources/config',
        'BLENDER_USER_SCRIPTS':'resources/scripts', 'BLENDER_USER_DATAFILES':'resources/datafiles',
        'BLENDER_USER_EXTENSIONS':'resources/extensions', 'MPLCONFIGDIR':'matplotlib',
        'ASTROPY_CONFIG_DIR':'astropy/config', 'ASTROPY_CACHE_DIR':'astropy/cache',
        'XDG_CONFIG_HOME':'xdg-config', 'XDG_CACHE_HOME':'xdg-cache', 'XDG_DATA_HOME':'xdg-data',
        'APPDATA':'appdata/roaming', 'LOCALAPPDATA':'appdata/local',
        'TMPDIR':'temp', 'TMP':'temp', 'TEMP':'temp',
    }.items():
        path = Path(profile) / folder
        if not path.resolve().is_relative_to(profile):
            raise ValueError('A profile subfolder points outside the launch profile.')
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    if os.name == 'nt':
        env['BLENDER_USER_EXTENSIONS'] = '\\\\?\\'+env['BLENDER_USER_EXTENSIONS']
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg',
               FRELLED_ISOLATED='1', FRELLED_PROFILE_DIR=str(profile),
               FRELLED_MANAGEMENT_SETTINGS=str(Path(profile) / 'management.json'))
    if hint:
        env['FRELLED_WORKSPACE_SUGGESTION'] = hint
    return env


def run(blender, filepath=None, profile=None, extension_module=None):
    profile = profile_directory(profile, installed=bool(extension_module))
    if not extension_module and not (profile / 'frelled-profile.json').is_file():
        return _run(blender, filepath, profile, extension_module)
    with profile_operation(profile):
        return _run(blender, filepath, profile, extension_module)


def _run(blender, filepath=None, profile=None, extension_module=None):
    blender = Path(blender).expanduser().resolve(strict=True)
    target = (Path(filepath).expanduser() if filepath else SOURCE / 'FRELLED_v6.0.0_dev.blend').resolve(strict=True)
    profile = profile_directory(profile, installed=bool(extension_module))
    env = environment(profile)
    env.update(FRELLED_LAUNCH_FILE=str(target), FRELLED_LAUNCH_SOURCE=str(SOURCE), FRELLED_BLENDER=str(blender))
    if extension_module:
        env['FRELLED_EXTENSION_MODULE'] = extension_module
    try:
        paths = configured_workspace(profile)
    except (OSError, ValueError) as exc:
        print('FRELLED: '+str(exc), flush=True)
        paths = None  # The chooser must confirm a replacement. No fallback to old data roots.
    if paths:
        apply_workspace(env, paths)
    log_root = paths['logs'] if paths else profile / 'Logs'
    log_root.mkdir(parents=True, exist_ok=True)
    log = log_root / ('launch-'+uuid4().hex+'.json')
    startup_result = log.with_suffix('.startup.json')
    env['FRELLED_STARTUP_RESULT'] = str(startup_result)
    record = dict(schema=1, started_utc=datetime.now(timezone.utc).isoformat(),
                  profile=str(profile), file=str(target), status='starting')
    atomic_json(log, record)
    argv = [str(blender)]
    if os.name == 'nt':
        argv.append('--start-console')
    argv.extend(('--enable-autoexec', '--python', str(SOURCE / 'viewer/profile_bootstrap.py')))
    try:
        if extension_module:
            python=Path(sys.executable)
            version=f'python{sys.version_info.major}.{sys.version_info.minor}'
            managed=Path(env['BLENDER_USER_EXTENSIONS'])/'.local/lib'/version/'site-packages'
            if not managed.is_dir():
                raise RuntimeError('FRELLED\'s installed scientific packages are missing. Run Install_FRELLED in this profile to restore them.')
            command=[str(python),'-I','-B',str(SOURCE/'viewer/worker_bootstrap.py'),
                '--site',str(managed),'--',str(SOURCE/'installed_dependencies.py'),str(SOURCE/'dependency_pins.json')]
            probe=subprocess.run(command,env=env,cwd=SOURCE,capture_output=True,text=True,timeout=45)
            if probe.returncode:
                detail=(probe.stdout or probe.stderr).strip()
                try:
                    detail=json.loads(probe.stdout)['error']
                except (ValueError,KeyError,TypeError):
                    pass
                raise RuntimeError('FRELLED could not start because its scientific packages are missing or incompatible. '
                    'Reinstalling the FRELLED extension in this profile should restore them. Details: '+detail)
            record['dependency_check']=json.loads(probe.stdout)
        if not (profile / 'resources/config/userpref.blend').is_file():
            subprocess.check_call([str(blender), '--background', '--factory-startup', '--disable-autoexec',
                '--python-exit-code', '1', '--python', str(SOURCE / 'viewer/profile_bootstrap.py'),
                '--', '--prepare-profile'], env=env, cwd=SOURCE)
        code = subprocess.call(argv, env=env, cwd=SOURCE)
        if startup_result.is_file():
            startup = json.loads(startup_result.read_text(encoding='utf-8'))
            record['startup'] = startup
            if not startup.get('opened'):
                record.update(status='failed', error=startup.get('error', 'Viewer activation did not complete.'),
                              exit_code=code or 1)
                return code or 1
        record.update(status='exited', exit_code=code)
        return code
    except BaseException as exc:
        record.update(status='failed', error=type(exc).__name__+': '+str(exc))
        raise
    finally:
        record['finished_utc'] = datetime.now(timezone.utc).isoformat()
        atomic_json(log, record)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Start FRELLED using a separate source-viewer profile.')
    parser.add_argument('--blender', required=True)
    parser.add_argument('--profile')
    parser.add_argument('--extension-module')
    parser.add_argument('blend', nargs='?')
    args = parser.parse_args()
    try:
        raise SystemExit(run(args.blender, args.blend, args.profile, args.extension_module))
    except RuntimeError as exc:
        print(str(exc),file=sys.stderr)
        raise SystemExit(1)
