"""Offline non-Qt science-worker controller. Uses only the standard library."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def snapshot(paths):
    return {str(p): sha(p) for p in paths if p.is_file()}


def normal_preferences():
    if os.name == 'nt':
        root = Path(os.environ['APPDATA']) / 'Blender Foundation/Blender/5.2/config'
    else:
        root = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'blender/5.2/config'
    return list(root.glob('*'))


def environment(job, bundle):
    env = {k: v for k, v in os.environ.items() if not k.startswith(('BLENDER_', 'FRELLED_', 'PYTHON'))}
    for key, folder in {
        'BLENDER_USER_RESOURCES': 'resources', 'BLENDER_USER_CONFIG': 'config',
        'BLENDER_USER_SCRIPTS': 'scripts', 'BLENDER_USER_DATAFILES': 'datafiles',
        'BLENDER_USER_EXTENSIONS': 'extensions', 'MPLCONFIGDIR': 'matplotlib',
        'ASTROPY_CONFIG_DIR': 'astropy/config', 'ASTROPY_CACHE_DIR': 'astropy/cache',
        'XDG_CONFIG_HOME': 'xdg-config', 'XDG_CACHE_HOME': 'xdg-cache', 'XDG_DATA_HOME': 'xdg-data',
        'APPDATA': 'appdata/roaming', 'LOCALAPPDATA': 'appdata/local',
        'TMPDIR': 'temp', 'TMP': 'temp', 'TEMP': 'temp',
    }.items():
        path = job / folder
        path.mkdir(parents=True, exist_ok=True)
        env[key] = str(path)
    if os.name == 'nt':
        env['BLENDER_USER_EXTENSIONS'] = '\\\\?\\' + env['BLENDER_USER_EXTENSIONS']
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1', MPLBACKEND='Agg',
        FRELLED_PROBE_JOB=str(job), FRELLED_WORK_DIR=str(job / 'Work'),
        FRELLED_STAGE3C_BUNDLE=str(bundle))
    return env


def run(bundle, blender):
    bundle, blender = Path(bundle).resolve(), Path(blender).resolve()
    if bundle == blender.parent or blender.parent in bundle.parents:
        raise ValueError('Extract the test bundle outside the Blender installation.')
    manifest = json.loads((bundle / 'manifest.json').read_text(encoding='ascii'))
    expected = 'windows-x64' if os.name == 'nt' else 'linux-x64'
    if manifest['target'] != expected or platform.machine().lower() not in ('amd64', 'x86_64'):
        raise ValueError('This bundle does not match the current OS/architecture.')
    for name, record in manifest['files'].items():
        path = (bundle / name).resolve()
        if bundle not in path.parents or not path.is_file() or sha(path) != record['sha256']:
            raise ValueError('Missing or changed bundle file: ' + name)
    output = bundle / 'Beta Release Testing'
    output.mkdir(exist_ok=True)
    job = Path(tempfile.mkdtemp(prefix='stage3c-', dir=str(output))).resolve()
    env = environment(job, bundle)
    report = dict(platform=platform.platform(), controller_python=sys.version,
        target=manifest['target'], job=str(job), bundle_files_verified=len(manifest['files']),
        manifest_sha256=sha(bundle / 'manifest.json'),
        scope=manifest['scope'])
    before_preferences = snapshot(normal_preferences())
    before_metadata = None
    metadata_roots = []

    def command(name, argv, timeout):
        with (job / (name + '.log')).open('w', encoding='utf-8') as log:
            p = subprocess.run(argv, env=env, cwd=job, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
        if p.returncode:
            raise RuntimeError(name + ' failed with exit ' + str(p.returncode))

    try:
        checks = str(bundle / 'checks.py')
        command('discovery', [str(blender), '--background', '--factory-startup', '--offline-mode',
            '--disable-autoexec', '--python-exit-code', '1', '--python', checks, '--', '--discover'], 90)
        report['runtime'] = json.loads((job / 'runtime.json').read_text())
        prefix = Path(report['runtime']['prefix'])
        for base in (prefix / 'Lib/site-packages', prefix / 'lib/python3.13/site-packages'):
            metadata_roots.append(base)
        def metadata_paths():
            return [p for base in metadata_roots for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD')
                    for p in base.glob(pattern)]
        before_metadata = snapshot(metadata_paths())
        command('private-wheels', [report['runtime']['python'], '-I', '-B', checks, '--prepare'], 150)
        command('science-workers', [str(blender), '--background', '--factory-startup', '--offline-mode',
            '--disable-autoexec', '--python-exit-code', '1', '--python', checks, '--', '--driver'], 420)
    except Exception as exc:
        report['error'] = type(exc).__name__ + ': ' + str(exc)
    finally:
        after_preferences = snapshot(normal_preferences())
        report['normal_preferences_unchanged'] = before_preferences == after_preferences
        if before_metadata is not None:
            after_metadata = snapshot([p for base in metadata_roots
                for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD') for p in base.glob(pattern)])
            report['blender_metadata_unchanged'] = before_metadata == after_metadata
            report['protected_metadata_files'] = len(before_metadata)
        (job / 'preservation.json').write_text(json.dumps(dict(
            preferences_before=before_preferences, preferences_after=after_preferences,
            metadata_before=before_metadata, metadata_after=locals().get('after_metadata')), indent=2), encoding='ascii')
    if (job / 'checks.json').is_file():
        report['checks'] = json.loads((job / 'checks.json').read_text())
    for name in ('wheel-extraction.json', 'library-checks.json', 'verify-checks.json'):
        if (job / name).is_file():
            report[name] = json.loads((job / name).read_text())
    okay = (not report.get('error') and report.get('checks', {}).get('passed') is True and
            report['normal_preferences_unchanged'] and report.get('blender_metadata_unchanged') is True)
    report['passed'] = okay
    text = 'FRELLED OFFLINE STAGE 3C REPORT\n\n' + json.dumps(report, indent=2, ensure_ascii=True)
    for path in sorted(job.rglob('*.log')):
        text += '\n\nLOG: ' + str(path.relative_to(job)) + '\n\n'
        text += path.read_text(encoding='utf-8', errors='replace')
    name = 'LINUX_STAGE3C_REPORT.txt' if expected == 'linux-x64' else 'WINDOWS_STAGE3C_REPORT.txt'
    destination = job / name
    destination.write_bytes(text.encode('ascii', errors='backslashreplace'))
    print('Report to return:\n' + str(destination), flush=True)
    print('Checks passed.' if okay else 'Checks incomplete or failed. Please return the report anyway.')
    return destination, okay


def main():
    if len(sys.argv) > 2:
        raise SystemExit('Usage: python3 RUN_SCIENCE_TESTS.py /path/to/blender')
    value = sys.argv[1] if len(sys.argv) == 2 else shutil.which('blender')
    if not value or not Path(value).expanduser().is_file():
        raise SystemExit('Supply the full path to the Blender 5.2.1 executable.')
    try:
        _, okay = run(Path(__file__).resolve().parent, Path(value).expanduser())
    except ValueError as exc:
        raise SystemExit(str(exc))
    return 0 if okay else 1


if __name__ == '__main__':
    raise SystemExit(main())
