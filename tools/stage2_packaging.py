"""Stage 2 disposable Windows packaging experiment, never the release installer.

All mutable products live under ../Beta Release Testing. Downloaded inputs are
hash checked. The established Blender and runtime source are read-only inputs.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent / 'Beta Release Testing'
STOCK = ROOT / 'Blender' / 'blender-5.2.1-windows-x64'
PYTHON = STOCK / '5.2/python/bin/python.exe'
BLENDER = STOCK / 'blender.exe'
PROTOTYPE = REPO / 'tools/stage2_extension'
PKG = 'frelled_stage2_probe'


def owned(path):
    def canonical(value):
        value = os.path.realpath(value)
        if value.startswith('\\\\?\\UNC\\'):
            value = '\\\\' + value[8:]
        elif value.startswith('\\\\?\\'):
            value = value[4:]
        return Path(value)
    path = canonical(path)
    if not path.is_relative_to(canonical(ROOT)):
        raise ValueError(f'Outside beta testing root: {path}')
    return path


def write(path, value):
    path = owned(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def environment(name='extended'):
    base = owned(ROOT / 'Profiles' / name)
    locations = {key: base / folder for key, folder in {
        'BLENDER_USER_RESOURCES': 'resources', 'BLENDER_USER_CONFIG': 'resources/config',
        'BLENDER_USER_SCRIPTS': 'resources/scripts', 'BLENDER_USER_DATAFILES': 'resources/datafiles',
        'BLENDER_USER_EXTENSIONS': 'resources/extensions', 'MPLCONFIGDIR': 'matplotlib-cache',
        'APPDATA': 'appdata/roaming', 'LOCALAPPDATA': 'appdata/local',
        'TEMP': 'temp', 'TMP': 'temp', 'TMPDIR': 'temp',
    }.items()}
    for directory in locations.values():
        directory.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(('BLENDER_', 'FRELLED_', 'PYTHON'))}
    env.update({key: str(path) for key, path in locations.items()})
    # Qt's unmodified wheel contains paths beyond MAX_PATH at this project depth.
    # Scope extended-path addressing to this test's dependency installation root.
    env['BLENDER_USER_EXTENSIONS'] = '\\\\?\\' + str(locations['BLENDER_USER_EXTENSIONS'])
    env.update(PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1',
               FRELLED_WORK_DIR=str(ROOT / 'Work'), FRELLED_STAGE2_ROOT=str(ROOT),
               MPLBACKEND='Agg', QT_API='pyside6')
    return env


def download(url, target, expected):
    target = owned(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and sha(target) == expected:
        return dict(file=target.name, sha256=expected, reused=True, size=target.stat().st_size)
    partial = owned(target.with_suffix(target.suffix + '.partial'))
    request = urllib.request.Request(url, headers={'User-Agent': 'FRELLED-stage2-packaging/1'})
    with urllib.request.urlopen(request, timeout=60) as source, partial.open('wb') as destination:
        shutil.copyfileobj(source, destination, length=1024 * 1024)
    actual = sha(partial)
    if actual != expected:
        raise ValueError(f'Checksum mismatch for {target.name}: {actual}')
    partial.replace(target)
    return dict(file=target.name, sha256=actual, reused=False, size=target.stat().st_size)


def fetch_blender():
    url = 'https://download.blender.org/release/Blender5.2/'
    filename = 'blender-5.2.1-windows-x64.zip'
    with urllib.request.urlopen(url + 'blender-5.2.1.sha256', timeout=40) as source:
        checksums = source.read().decode('utf-8')
    entries = {line.split()[-1].lstrip('*'): line.split()[0] for line in checksums.splitlines() if line.strip()}
    expected = entries[filename]
    result = download(url + filename, ROOT / 'Downloads' / filename, expected)
    write(ROOT / 'Results/blender_download.json', dict(url=url + filename, **result))
    (ROOT / 'Downloads/blender-5.2.1.sha256').write_text(checksums, encoding='utf-8')
    if not BLENDER.exists():
        target = owned(ROOT / 'Blender')
        with zipfile.ZipFile(ROOT / 'Downloads' / filename) as archive:
            for item in archive.infolist():
                owned(target / item.filename)
            archive.extractall(target)
    print('Clean Blender download/extraction verified:', result, flush=True)


def protected_snapshot():
    paths = [REPO / 'FRELLED 6/FRELLED_v6.0.0_dev.blend', REPO / 'Roadmap.md']
    paths += list((REPO / 'FRELLED 6/viewer').glob('*'))
    paths += list((REPO / 'FRELLED 6/frelled_animation').glob('*.py'))
    development = REPO.parent / 'blender-5.2.1-windows-x64'
    paths += list((development / '5.2/python/Lib/site-packages').glob('*.dist-info/METADATA'))
    paths += list((development / '5.2/python/Lib/site-packages').glob('*.dist-info/RECORD'))
    preferences = Path(os.environ['APPDATA']) / 'Blender Foundation/Blender/5.2/config'
    paths += list(preferences.glob('*'))
    return {str(path): sha(path) for path in paths if path.is_file()}


def baseline():
    before = ROOT / 'Results/protected_before.json'
    if not before.exists():
        write(before, protected_snapshot())
    code = '''import sys,json,importlib.metadata as md,numpy,OpenImageIO
print(json.dumps(dict(python=sys.version,executable=sys.executable,numpy=numpy.__version__,
oiio=OpenImageIO.__version__,numpy_path=numpy.__file__,oiio_path=OpenImageIO.__file__,
distributions={d.metadata['Name']:d.version for d in md.distributions()})))'''
    result = subprocess.run([str(PYTHON), '-I', '-B', '-c', code], env=environment(),
                            text=True, capture_output=True, check=True)
    data = json.loads(result.stdout)
    write(ROOT / 'Results/stock_baseline.json', data)
    assert data['numpy'] == '2.3.4', 'Report stock NumPy discrepancy before changing pins'
    assert data['oiio'] == '3.1.13.1', 'Report stock OpenImageIO discrepancy before changing pins'
    print('Stock baseline:', data, flush=True)


def fetch_wheels():
    report = json.loads((REPO / 'docs/phase6-installation/stage1/wheel_availability.json').read_text())
    targets = report['targets']['windows-x64']
    # The reduced root set uses Essentials, not the full PySide6 metapackage.
    # NumPy remains supplied by the checksum-verified clean Blender distribution.
    packages = {n: p for n, p in targets.items() if n not in ('numpy', 'pyside6', 'pyside6-addons')}
    requests = []
    for name, package in packages.items():
        candidate = min(package['compatible_wheels'], key=lambda x: x['size'])
        with urllib.request.urlopen(f'https://pypi.org/pypi/{name}/{package["version"]}/json', timeout=40) as source:
            release = json.load(source)
        upstream = next(f for f in release['urls'] if f['filename'] == candidate['filename'])
        assert upstream['digests']['sha256'] == candidate['digests']['sha256']
        requests.append((upstream['url'], ROOT / 'Downloads/wheels' / candidate['filename'], candidate['digests']['sha256']))
    results = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        pending = {pool.submit(download, *request): request[1].name for request in requests}
        for future in as_completed(pending):
            item = future.result()
            results.append(item)
            print('Verified wheel:', item['file'], flush=True)
    write(ROOT / 'Results/wheel_downloads.json', sorted(results, key=lambda x: x['file']))
    print('Pinned reduced set:', len(results), 'unmodified wheels', flush=True)


def run_blender(name, args, profile='extended', timeout=180):
    log = owned(ROOT / 'Logs' / f'{name}.log')
    attempt = 1
    while log.exists():
        attempt += 1
        log = owned(ROOT / 'Logs' / f'{name}.{attempt}.log')
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('w', encoding='utf-8') as output:
        process = subprocess.run([str(BLENDER), '--background', '--offline-mode', '--disable-autoexec', *args],
            env=environment(profile), cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, timeout=timeout)
    print(name, 'exit', process.returncode, flush=True)
    if process.returncode:
        print(log.read_text(encoding='utf-8', errors='replace')[-5000:], flush=True)
        raise RuntimeError(f'{name} failed, see {log}')


def build():
    source = owned(ROOT / 'Prototype' / PKG)
    source.mkdir(parents=True, exist_ok=True)
    for path in PROTOTYPE.glob('*.py'):
        shutil.copy2(path, source / path.name)
    fixture = source / 'viewer_fixture'
    fixture.mkdir(exist_ok=True)
    for path in (REPO / 'FRELLED 6/viewer').glob('*.py'):
        shutil.copy2(path, fixture / path.name)
    pins = json.loads((REPO / 'docs/phase6-installation/stage1/environment.json').read_text())['runtime_closures']['windows-x64']['pins']
    pins = {name: version for name, version in pins.items() if name not in ('pyside6', 'pyside6-addons')}
    write(source / 'pins.json', pins)
    wheel_paths = []
    for item in json.loads((ROOT / 'Results/wheel_downloads.json').read_text()):
        wheel = ROOT / 'Downloads/wheels' / item['file']
        target = source / 'wheels' / wheel.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(wheel, target)
        wheel_paths.append('./wheels/' + wheel.name)
    manifest = '''schema_version = "1.0.0"
id = "frelled_stage2_probe"
version = "0.0.1"
name = "FRELLED Stage 2 Packaging Probe"
tagline = "Disposable dependency and worker packaging experiment"
maintainer = "FRELLED development"
type = "add-on"
blender_version_min = "5.2.1"
license = ["SPDX:GPL-3.0-or-later"]
platforms = ["windows-x64"]
[permissions]
files = "Write disposable packaging test results"
'''
    # Wheels must be a top-level manifest field, before [permissions].
    manifest = manifest.replace('[permissions]', 'wheels = ' + json.dumps(wheel_paths, indent=2) + '\n[permissions]')
    (source / 'blender_manifest.toml').write_text(manifest, encoding='utf-8')
    packages = owned(ROOT / 'Packages')
    packages.mkdir(parents=True, exist_ok=True)
    run_blender('build', ['--command', 'extension', 'build', '--source-dir', str(source), '--output-dir', str(packages)])
    archive = next(packages.glob('frelled_stage2_probe-0.0.1*.zip'))
    run_blender('validate', ['--command', 'extension', 'validate', str(archive)])
    write(ROOT / 'Results/package.json', dict(path=str(archive), sha256=sha(archive), size=archive.stat().st_size,
          wheel_count=len(wheel_paths), numpy_from_stock=True))
    print('Prototype package:', archive, archive.stat().st_size, 'bytes', flush=True)


def exercise():
    driver = str(PROTOTYPE / 'blender_probe.py')
    run_blender('setup', ['--factory-startup', '--python-exit-code', '1', '--python', driver, '--', 'setup'])
    archive = json.loads((ROOT / 'Results/package.json').read_text())['path']
    run_blender('install', ['--command', 'extension', 'install-file', '-r', 'frelled_stage2', '-e', archive])
    for mode in ('imports-first', 'imports-restart', 'lifecycle', 'imports-after-cycles', 'qt'):
        run_blender(mode, ['--python-exit-code', '1', '--python', driver, '--', mode])
    run_blender('uninstall', ['--command', 'extension', 'remove', 'frelled_stage2.' + PKG])
    run_blender('removed', ['--python-exit-code', '1', '--python', driver, '--', 'removed'])
    # A second installation checks that removal did not damage the local repository.
    run_blender('reinstall', ['--command', 'extension', 'install-file', '-r', 'frelled_stage2', '-e', archive])
    run_blender('imports-reinstalled', ['--python-exit-code', '1', '--python', driver, '--', 'imports-reinstalled'])
    before = json.loads((ROOT / 'Results/protected_before.json').read_text())
    after = protected_snapshot()
    assert before == after, 'Protected runtime/environment/preferences changed'
    write(ROOT / 'Results/protected_after.json', after)
    write(ROOT / 'Results/isolation.json', dict(protected_files=len(before), all_hashes_unchanged=True,
          only_test_profile_installed=True))
    print('Stage 2 lifecycle/worker/Qt checks complete; protected files unchanged:', len(before), flush=True)


def archive():
    evidence = REPO / 'docs/phase6-installation/stage2/evidence'
    evidence.mkdir(parents=True, exist_ok=True)
    for path in (ROOT / 'Results').glob('*.json'):
        shutil.copy2(path, evidence / path.name)
    logs = evidence / 'logs'
    logs.mkdir(exist_ok=True)
    for path in (ROOT / 'Logs').glob('*.log'):
        # Keep originals verbatim externally. Normalise trailing whitespace only
        # in the retained text copies so Git's documentation checks stay useful.
        (logs / path.name).write_text('\n'.join(line.rstrip() for line in
            path.read_text(encoding='utf-8', errors='replace').splitlines())+'\n', encoding='utf-8')
    for filename in ('result.json', 'spectrum-window.png', 'spectrum-export.png'):
        shutil.copy2(ROOT / 'Work/qt' / filename, evidence / ('qt-' + filename))
    shutil.copy2(ROOT / 'Prototype' / PKG / 'blender_manifest.toml', evidence / 'blender_manifest.toml')
    receipt = json.loads((ROOT / 'Results/package.json').read_text())
    before = json.loads((ROOT / 'Results/protected_before.json').read_text())
    assert protected_snapshot() == before
    summary = dict(package=receipt, stock=json.loads((ROOT / 'Results/stock_baseline.json').read_text()),
        protected_files_unchanged=len(before),
        passes=['build', 'validate', 'install', 'imports-first', 'imports-restart', 'lifecycle',
                'imports-after-cycles', 'qt', 'uninstall', 'removed', 'reinstall', 'imports-reinstalled',
                'project-save', 'project-reopen'],
        prior_failure='Unmodified Qt wheel exceeded MAX_PATH in the initial normal-path profile',
        solution='Extended-path BLENDER_USER_EXTENSIONS, isolated extended profile',
        limitations=['Dependency/lifecycle prototype only, not the full FRELLED viewer',
                     'Windows x64 only', 'Non-native Qt file chooser tested, native OS chooser not automated'])
    (evidence.parent / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    (ROOT / 'README.md').write_text('''# Beta Release Testing

Disposable FRELLED Phase 6 installation experiments. This folder is separate
from FRELLED-dev, the established Blender installation and User Stuff.

## Stage 2 contents

- Blender/: checksum-verified stock Blender 5.2.1, with its Python unchanged.
- Downloads/: official Blender ZIP/checksum and 24 pinned upstream wheel files.
- Profiles/extended/: successful isolated test configuration, extensions and caches.
- Profiles/main/: retained first attempt, which exposed a Windows MAX_PATH failure.
- Prototype/: build sources and a read-only snapshot of plotting code used as a fixture.
- Packages/: validated dependency-probe extension ZIP, not an installable full FRELLED.
- Work/: small worker outputs, Qt spectrum screenshot/export and private Qt settings.
- Results/ and Logs/: receipts, protected-file hashes and successful/failed runs.

The successful profile requires Windows extended-path addressing for the
BLENDER_USER_EXTENSIONS environment variable. Merely opening this Blender
executable without the isolated environment does not select that profile.
Use FRELLED-dev/tools/stage2_packaging.py to reproduce the controlled checks.
Do not install this dependency probe into a normal Blender profile.

The prototype is left installed in Profiles/extended after removal/reinstall
testing. No test process needs to remain running. Retained evidence and source
are in FRELLED-dev/docs/phase6-installation/stage2 and tools/stage2_extension.
These reports remain available if this disposable folder is later removed.
Only clean this folder after closing its task-owned Blender/Python processes.
It contains no central image repository, user science projects or FITS inputs.
''', encoding='utf-8')
    print('Retained Stage 2 evidence:', evidence, flush=True)


def project_check():
    driver = str(PROTOTYPE / 'blender_probe.py')
    for mode in ('project-save', 'project-reopen'):
        run_blender(mode, ['--python-exit-code', '1', '--python', driver, '--', mode])
    assert json.loads((ROOT / 'Results/protected_before.json').read_text()) == protected_snapshot()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['fetch-blender', 'baseline', 'wheels', 'build', 'exercise', 'project', 'archive'])
    options = parser.parse_args()
    ROOT.mkdir(parents=True, exist_ok=True)
    {'fetch-blender': fetch_blender, 'baseline': baseline, 'wheels': fetch_wheels,
     'build': build, 'exercise': exercise, 'project': project_check, 'archive': archive}[options.phase]()
