"""Read-only runtime discovery shared by source and installed viewers.

Do not install packages or modify Blender's import state here. Managed wheel
paths are passed explicitly to the isolated child interpreter instead.
"""
from pathlib import Path
import os
import sys


def installation():
    return Path(__file__).resolve().parents[1]


def resource(*parts):
    path = installation().joinpath(*parts).resolve()
    if not path.is_relative_to(installation()):
        raise ValueError('Resource path escaped the FRELLED installation.')
    return path


def python_executable():
    """Use the running Blender's Python prefix, never Python from PATH."""
    names = ('python.exe',) if sys.platform == 'win32' else (
        f'python{sys.version_info.major}.{sys.version_info.minor}', 'python3', 'python')
    for name in names:
        path = Path(sys.prefix) / 'bin' / name
        if path.is_file():
            return path.resolve()
    raise FileNotFoundError('Blender’s standalone Python executable was not found in ' + sys.prefix)


def dependency_sites():
    """Blender 5.2's managed wheel location, if present (development needs none)."""
    bpy = sys.modules.get('bpy')
    if bpy is None:
        # A standalone coordinator may launch another contained interpreter.
        # Carry only the explicit sites prepared by its own private bootstrap.
        bootstrap = sys.modules.get('worker_bootstrap')
        return getattr(bootstrap, 'site_paths', ())
    root = bpy.utils.user_resource('EXTENSIONS')
    if not root:
        return ()
    version = f'python{sys.version_info.major}.{sys.version_info.minor}'
    path = Path(root) / '.local' / 'lib' / version / 'site-packages'
    return (path,) if path.is_dir() else ()


def worker_command(script, *arguments, unbuffered=False):
    """Build argv only. The caller retains process ownership and cancellation."""
    script = Path(script)
    if not script.is_absolute():
        script = resource('viewer', script)
    if not script.is_file():
        raise FileNotFoundError('Worker script was not found: ' + str(script))
    command = [str(python_executable()), '-I', '-B']
    if unbuffered:
        command.append('-u')
    command.append(str(resource('viewer', 'worker_bootstrap.py')))
    for path in dependency_sites():
        command.extend(('--site', str(path)))
    command.extend(('--', str(script), *(str(value) for value in arguments)))
    return command


def spectrum_environment():
    """Prepare native plotting libraries only for the spectrum child process."""
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('QT_', 'QML'))}
    env['QT_API'] = 'pyside6'
    if sys.platform.startswith('linux'):
        import ctypes.util
        private = resource('native', 'linux-x64', 'libxcb-cursor.so.0')
        if private.is_file() and not ctypes.util.find_library('xcb-cursor'):
            previous = env.get('LD_LIBRARY_PATH', '')
            env['LD_LIBRARY_PATH'] = str(private.parent) + (':' + previous if previous else '')
    return env
