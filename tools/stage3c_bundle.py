"""Build an offline, pinned non-Qt science-worker test bundle, not a release."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import urllib.request
import zipfile

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent / 'Beta Release Testing'
EXCLUDE = {'numpy', 'pyside6', 'pyside6-addons', 'pyside6-essentials', 'shiboken6'}


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def selection(target):
    audit = json.loads((REPO / 'docs/phase6-installation/stage1/wheel_availability.json').read_text())
    selected = {}
    for name, package in audit['targets'][target].items():
        if name in EXCLUDE:
            continue
        candidates = []
        for item in package['compatible_wheels']:
            floors = [tuple(map(int, m)) for m in re.findall(r'manylinux_(\d+)_(\d+)', item['filename'])]
            if target != 'linux-x64' or not floors or min(floors) <= (2, 31):
                candidates.append(item)
        if not candidates:
            raise ValueError('No recorded glibc-2.31 candidate for ' + name)
        candidate = min(candidates, key=lambda x: x['size'])
        selected[name] = dict(version=package['version'], filename=candidate['filename'],
            sha256=candidate['digests']['sha256'], size=candidate['size'])
    assert len(selected) == 22
    return selected


def fetch(selected):
    spec = importlib.util.spec_from_file_location('stage2_packaging', REPO / 'tools/stage2_packaging.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)

    def one(name, item):
        path = ROOT / 'Downloads/wheels' / item['filename']
        if path.is_file() and sha(path) == item['sha256']:
            return dict(package=name, reused=True, **item)
        with urllib.request.urlopen('https://pypi.org/pypi/%s/%s/json' % (name, item['version']), timeout=45) as source:
            release = json.load(source)
        upstream = next(f for f in release['urls'] if f['filename'] == item['filename'])
        assert upstream['digests']['sha256'] == item['sha256'], name
        assert upstream['size'] == item['size'], name
        result = helper.download(upstream['url'], path, item['sha256'])
        print('Verified:', name, item['version'], flush=True)
        return dict(package=name, url=upstream['url'], reused=False, **item)

    with ThreadPoolExecutor(max_workers=4) as pool:
        pending = [pool.submit(one, name, item) for name, item in selected.items()]
        return [future.result() for future in as_completed(pending)]


def build(target, download=False):
    selected = selection(target)
    receipts = fetch(selected) if download else []
    name = 'FRELLED_Linux_Stage3C' if target == 'linux-x64' else 'FRELLED_Windows_Stage3C_Harness'
    folder = ROOT / 'Stage3C' / name
    folder.mkdir(parents=True, exist_ok=True)
    entries = {}

    def copy(source, relative):
        destination = folder / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        entries[relative.replace('\\', '/')] = dict(sha256=sha(destination), size=destination.stat().st_size)

    for source in sorted((REPO / 'FRELLED 6/viewer').glob('*.py')):
        copy(source, 'source/FRELLED 6/viewer/' + source.name)
    copy(REPO / 'tools/stage3c_runner.py', 'RUN_SCIENCE_TESTS.py')
    copy(REPO / 'tools/stage3c_checks.py', 'checks.py')
    copy(REPO / 'docs/phase6-installation/stage3c/INSTRUCTIONS.txt', 'README.txt')
    for name_, item in selected.items():
        source = ROOT / 'Downloads/wheels' / item['filename']
        if not source.is_file() or sha(source) != item['sha256']:
            raise ValueError('Missing or unverified wheel: ' + str(source))
        copy(source, 'wheels/' + item['filename'])
    manifest = dict(schema=1, target=target, probe_glibc_baseline='2.31' if target == 'linux-x64' else None,
        stock=dict(numpy='2.3.4', OpenImageIO='3.1.13.1'),
        packages=selected, files=entries,
        scope='Private wheel extraction and science-worker checks. No Qt or full viewer installation.')
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='ascii')
    results = ROOT / 'Stage3C/Results'
    results.mkdir(parents=True, exist_ok=True)
    (results / (target + '-manifest.json')).write_text(json.dumps(manifest, indent=2) + '\n', encoding='ascii')
    if receipts:
        (results / (target + '-downloads.json')).write_text(json.dumps(receipts, indent=2) + '\n', encoding='ascii')
    packages = ROOT / 'Packages'
    packages.mkdir(exist_ok=True)
    archive = packages / (name + '.zip')
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as output:
        for relative in sorted([*entries, 'manifest.json']):
            source = folder / relative
            output.write(source, name + '/' + relative,
                         compress_type=zipfile.ZIP_STORED if relative.endswith('.whl') else zipfile.ZIP_DEFLATED)
    receipt = dict(path=str(archive), sha256=sha(archive), bytes=archive.stat().st_size,
        manifest_sha256=sha(folder / 'manifest.json'), wheels=len(selected), target=target,
        source_files=sum(p.startswith('source/') for p in entries))
    (results / (target + '-bundle.json')).write_text(json.dumps(receipt, indent=2) + '\n', encoding='ascii')
    print(json.dumps(receipt, indent=2))
    return folder, archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', choices=('linux-x64', 'windows-x64'), default='linux-x64')
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args()
    build(args.target, args.fetch)
