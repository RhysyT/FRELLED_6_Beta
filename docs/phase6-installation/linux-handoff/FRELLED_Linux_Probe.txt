"""Offline baseline probe. Run with: python3 FRELLED_Linux_Probe.txt /path/to/blender

This file is self-contained ASCII and may be emailed with a .txt extension.
No network, package installation, FRELLED checkout or sudo is needed.
"""
import ast
import datetime
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


BLENDER_PROBE = r'''
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import bpy

out = Path(os.environ['FRELLED_PROBE_JOB']).resolve()
expected = out / 'config'
actual = Path(bpy.utils.user_resource('CONFIG')).resolve()
assert actual == expected, ('Unexpected configuration path', str(actual), str(expected))
bpy.context.preferences.use_preferences_save = False
assert not bpy.context.preferences.use_preferences_save
prefix = Path(sys.prefix)
names = ('python.exe',) if os.name == 'nt' else (
    'python%d.%d' % sys.version_info[:2], 'python3', 'python')
python = next((prefix / 'bin' / n for n in names if (prefix / 'bin' / n).is_file()), None)
report = dict(blender_version=bpy.app.version_string,
    blender_build=bpy.app.build_hash.decode('ascii', errors='replace'),
    blender_binary=bpy.app.binary_path, python_version=sys.version,
    python_prefix=sys.prefix, bundled_python=str(python) if python else None,
    platform=platform.platform(), architecture=platform.machine(),
    libc=platform.libc_ver(), background=bpy.app.background,
    user_resources={key:bpy.utils.user_resource(key) for key in
                    ('CONFIG', 'SCRIPTS', 'DATAFILES', 'EXTENSIONS')},
    imports={}, child=None)
for name in ('numpy', 'OpenImageIO', 'astropy', 'astropy_healpix', 'scipy',
             'skimage', 'PIL', 'matplotlib', 'parmap', 'PySide6', 'shiboken6'):
    try:
        module = importlib.import_module(name)
        report['imports'][name] = dict(available=True,
            version=str(getattr(module, '__version__', 'not exposed')),
            path=getattr(module, '__file__', None))
    except Exception as exc:
        report['imports'][name] = dict(available=False,
            error=type(exc).__name__ + ': ' + str(exc))
if python:
    code = "import json,sys,platform; print(json.dumps(dict(version=sys.version, executable=sys.executable, prefix=sys.prefix, isolated=sys.flags.isolated, architecture=platform.machine())))"
    child = subprocess.run([str(python), '-I', '-B', '-c', code],
        capture_output=True, text=True, timeout=30)
    report['child'] = dict(returncode=child.returncode,
        stdout=child.stdout, stderr=child.stderr)
(out / 'blender-result.json').write_text(json.dumps(report, indent=2), encoding='ascii')
print('FRELLED_BASELINE_PROBE_FINISHED', flush=True)
'''


def environment(job):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('BLENDER_', 'FRELLED_', 'PYTHON'))}
    folders = {
        'BLENDER_USER_RESOURCES': 'resources',
        'BLENDER_USER_CONFIG': 'config',
        'BLENDER_USER_SCRIPTS': 'scripts',
        'BLENDER_USER_DATAFILES': 'datafiles',
        'BLENDER_USER_EXTENSIONS': 'extensions',
        'MPLCONFIGDIR': 'matplotlib',
        'XDG_CONFIG_HOME': 'xdg-config',
        'XDG_CACHE_HOME': 'xdg-cache',
        'XDG_DATA_HOME': 'xdg-data',
        'TEMP': 'temp', 'TMP': 'temp', 'TMPDIR': 'temp',
    }
    for key, folder in folders.items():
        path = job / folder
        path.mkdir(exist_ok=True)
        env[key] = str(path)
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1',
               FRELLED_PROBE_JOB=str(job), FRELLED_WORK_DIR=str(job),
               MPLBACKEND='Agg', QT_QPA_PLATFORM='offscreen')
    return env


def run(blender, work_root):
    blender = Path(blender).resolve()
    work_root = Path(work_root).resolve()
    if work_root == blender.parent or blender.parent in work_root.parents:
        raise ValueError('Keep test outputs outside the Blender installation. '
                         'Move this probe to a separate folder, then run it again.')
    work_root.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='linux-baseline-', dir=str(work_root))).resolve()
    env = environment(job)
    probe = job / 'probe.py'
    probe.write_text(BLENDER_PROBE, encoding='ascii')
    report = dict(probe_version=1,
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        system=platform.system(), platform=platform.platform(),
        architecture=platform.machine(), libc=platform.libc_ver(),
        os_release={}, blender_requested=str(blender), job=str(job),
        scope='Offline background baseline only. No GPU, GUI or FRELLED worker validation.')
    os_release = Path('/etc/os-release')
    if os_release.is_file():
        for line in os_release.read_text(encoding='utf-8').splitlines():
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                if key in ('NAME', 'VERSION', 'VERSION_ID', 'ID', 'ID_LIKE', 'PRETTY_NAME'):
                    report['os_release'][key] = value.strip('"')
    log = job / 'blender.log'
    try:
        with log.open('w', encoding='utf-8') as output:
            process = subprocess.run([str(blender), '--background', '--factory-startup',
                '--disable-autoexec', '--python-exit-code', '1', '--python', str(probe)],
                cwd=job, env=env, stdout=output, stderr=subprocess.STDOUT, timeout=120)
        report['returncode'] = process.returncode
    except Exception as exc:
        report['launch_error'] = type(exc).__name__ + ': ' + str(exc)
    result = job / 'blender-result.json'
    if result.is_file():
        report['blender'] = json.loads(result.read_text(encoding='ascii'))
    text = 'FRELLED OFFLINE LINUX BASELINE REPORT\n\n'
    text += json.dumps(report, indent=2, ensure_ascii=True)
    text += '\n\nBLENDER LOG\n\n'
    if log.is_file():
        text += log.read_text(encoding='utf-8', errors='replace')
    target = job / 'LINUX_BASELINE_REPORT.txt'
    # Plain ASCII survives mail clients and includes any failure information.
    target.write_text(text.encode('ascii', errors='backslashreplace').decode('ascii'), encoding='ascii')
    print('Report to return:\n' + str(target), flush=True)
    complete = report.get('returncode') == 0 and 'blender' in report
    print('Probe completed.' if complete else 'Probe incomplete. Please return the report anyway.')
    return target, complete


def main():
    # Validate both pieces before creating output directories.
    ast.parse(BLENDER_PROBE)
    if platform.system() != 'Linux':
        raise SystemExit('Run this emailed probe on the Linux workstation.')
    if len(sys.argv) > 2:
        raise SystemExit('Usage: python3 FRELLED_Linux_Probe.txt /path/to/blender')
    value = sys.argv[1] if len(sys.argv) == 2 else shutil.which('blender')
    if not value:
        raise SystemExit('Blender was not found on PATH. Add its full executable path after the probe filename.')
    blender = Path(value).expanduser().resolve()
    if not blender.is_file():
        raise SystemExit('Blender executable not found: ' + str(blender))
    try:
        _, complete = run(blender, Path(__file__).resolve().parent / 'Beta Release Testing')
    except ValueError as exc:
        raise SystemExit(str(exc))
    return 0 if complete else 1


if __name__ == '__main__':
    raise SystemExit(main())
