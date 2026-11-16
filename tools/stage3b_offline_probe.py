"""Email-safe offline lifecycle handoff. The builder embeds maintained sources.

Run on Linux: python3 FRELLED_Linux_Stage3B.txt /path/to/blender
The controller supports Mint's system Python 3.8. Tests use bundled Python 3.13.
"""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import subprocess
import sys
import tempfile
import zlib

PAYLOAD = ''  # Replaced by build_stage3b_handoff.py in the delivery copy only.


def environment(job):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('BLENDER_', 'FRELLED_', 'PYTHON'))}
    for key, folder in {
        'BLENDER_USER_RESOURCES': 'resources', 'BLENDER_USER_CONFIG': 'config',
        'BLENDER_USER_SCRIPTS': 'scripts', 'BLENDER_USER_DATAFILES': 'datafiles',
        'BLENDER_USER_EXTENSIONS': 'extensions', 'MPLCONFIGDIR': 'matplotlib',
        'XDG_CONFIG_HOME': 'xdg-config', 'XDG_CACHE_HOME': 'xdg-cache', 'XDG_DATA_HOME': 'xdg-data',
        'TMPDIR': 'temp', 'TMP': 'temp', 'TEMP': 'temp',
    }.items():
        path = job / folder
        path.mkdir(exist_ok=True)
        env[key] = str(path)
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1',
               FRELLED_PROBE_JOB=str(job), FRELLED_WORK_DIR=str(job / 'work'))
    return env


def extract(job):
    if not PAYLOAD:
        raise ValueError('Use the built FRELLED_Linux_Stage3B.txt delivery file.')
    envelope = json.loads(zlib.decompress(base64.b64decode(PAYLOAD)).decode('utf-8'))
    # Mirror the checkout depth so the unchanged work_paths installation guard
    # continues to separate source from sibling result/work directories.
    root = job / 'source' / 'FRELLED 6'
    for name, entry in envelope['files'].items():
        relative = PurePosixPath(name)
        if relative.is_absolute() or '..' in relative.parts or '\\' in name:
            raise ValueError('Unsafe bundled path: ' + name)
        data = entry['source'].encode('utf-8')
        if hashlib.sha256(data).hexdigest() != entry['sha256']:
            raise ValueError('Source checksum mismatch: ' + name)
        path = root.joinpath(*relative.parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return root, {k: v['sha256'] for k, v in envelope['files'].items()}


def run(blender, work_root):
    blender, work_root = Path(blender).resolve(), Path(work_root).resolve()
    if work_root == blender.parent or blender.parent in work_root.parents:
        raise ValueError('Move this test file outside the Blender installation before running it.')
    work_root.mkdir(parents=True, exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='stage3b-', dir=str(work_root))).resolve()
    env = environment(job)
    report = dict(platform=platform.platform(), system=platform.system(),
                  controller_python=sys.version, job=str(job),
                  scope='Standard-library lifecycle tests. No FITS, Qt, GPU or full viewer validation.')
    try:
        root, hashes = extract(job)
        report['source_hashes'] = hashes
        discovery = job / 'discover.py'
        discovery.write_text('''import bpy,json,os,sys
from pathlib import Path
out=Path(os.environ['FRELLED_PROBE_JOB'])
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==out/'config'
bpy.context.preferences.use_preferences_save=False
sys.path.insert(0, str(out/'source/FRELLED 6/viewer'))
from runtime_locations import python_executable
assert sys.version_info[:2]==(3,13),sys.version
(out/'python.json').write_text(json.dumps(dict(python=str(python_executable()),
    blender=bpy.app.version_string, prefix=sys.prefix, version=sys.version)))
''', encoding='ascii')
        with (job / 'discovery.log').open('w') as log:
            p = subprocess.run([str(blender), '--background', '--factory-startup', '--disable-autoexec',
                '--python-exit-code', '1', '--python', str(discovery)], cwd=job, env=env,
                stdout=log, stderr=subprocess.STDOUT, timeout=90)
        if p.returncode:
            raise RuntimeError('Bundled interpreter discovery failed. See discovery log.')
        report['runtime'] = json.loads((job / 'python.json').read_text())
        with (job / 'lifecycle.log').open('w') as log:
            p = subprocess.run([report['runtime']['python'], '-I', '-B',
                str(root / 'tools/check_stage3b_lifecycle.py'), '--root', str(root),
                '--out', str(job / 'results'), '--blender', str(blender)], cwd=job, env=env,
                stdout=log, stderr=subprocess.STDOUT, timeout=300)
        report['returncode'] = p.returncode
        if (job / 'results/checks.json').is_file():
            report['tests'] = json.loads((job / 'results/checks.json').read_text())
    except Exception as exc:
        report['error'] = type(exc).__name__ + ': ' + str(exc)
    text = 'FRELLED OFFLINE STAGE 3B REPORT\n\n' + json.dumps(report, indent=2, ensure_ascii=True)
    for path in sorted(job.rglob('*.log')):
        text += '\n\nLOG: ' + str(path.relative_to(job)) + '\n\n'
        text += path.read_text(encoding='utf-8', errors='replace')
    destination = job / 'LINUX_STAGE3B_REPORT.txt'
    destination.write_bytes(text.encode('ascii', errors='backslashreplace'))
    print('Report to return:\n' + str(destination), flush=True)
    okay = report.get('returncode') == 0 and 'tests' in report and not report.get('error')
    print('Checks passed.' if okay else 'Checks incomplete or failed. Please return the report anyway.')
    return destination, okay


def main():
    if platform.system() != 'Linux':
        raise SystemExit('Run this offline handoff on Linux.')
    if len(sys.argv) > 2:
        raise SystemExit('Usage: python3 FRELLED_Linux_Stage3B.txt /path/to/blender')
    value = sys.argv[1] if len(sys.argv) == 2 else shutil.which('blender')
    if not value:
        raise SystemExit('Add the full Blender executable path after the test filename.')
    blender = Path(value).expanduser().resolve()
    if not blender.is_file():
        raise SystemExit('Blender executable not found: ' + str(blender))
    try:
        _, okay = run(blender, Path(__file__).resolve().parent / 'Beta Release Testing')
    except ValueError as exc:
        raise SystemExit(str(exc))
    return 0 if okay else 1


if __name__ == '__main__':
    raise SystemExit(main())
