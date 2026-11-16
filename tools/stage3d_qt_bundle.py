"""Audit Qt wheel candidates and build an isolated compatibility experiment."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import urllib.request
import zipfile

from packaging.specifiers import SpecifierSet

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent / 'Beta Release Testing'
NAMES = ('pyside6-essentials', 'shiboken6')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def get(url):
    with urllib.request.urlopen(url, timeout=45) as stream:
        return json.load(stream)


def audit():
    index = get('https://pypi.org/pypi/pyside6-essentials/json')
    minors = {}
    for version in index['releases']:
        match = re.fullmatch(r'6\.(\d+)\.(\d+)', version)
        if match and int(match[1]) >= 8:
            minor, patch = map(int, match.groups())
            minors[minor] = max(minors.get(minor, -1), patch)
    versions = {f'6.{minor}.{patch}' for minor, patch in minors.items()} | {'6.11.2', '6.8.3'}

    def one(version):
        row = dict(version=version, packages={}, compatible=True)
        for name in NAMES:
            url = 'https://pypi.org/pypi/%s/%s/json' % (name, version)
            data = get(url)
            linux = [f for f in data['urls'] if 'manylinux' in f['filename'] and
                     f['filename'].endswith('_x86_64.whl') and not f['yanked']]
            windows = [f for f in data['urls'] if f['filename'].endswith('-win_amd64.whl') and not f['yanked']]
            py = SpecifierSet(data['info']['requires_python']).contains('3.13.13')
            compatible = []
            for wheel in linux:
                floors = [tuple(map(int, x)) for x in re.findall(r'manylinux_(\d+)_(\d+)', wheel['filename'])]
                if floors and min(floors) <= (2, 31) and '-abi3-' in wheel['filename']:
                    compatible.append(wheel)
            row['packages'][name] = dict(metadata_url=url, requires_python=data['info']['requires_python'],
                python313=py, requires_dist=data['info']['requires_dist'], vulnerabilities=data.get('vulnerabilities', []),
                linux=linux, windows=windows, compatible_linux=compatible)
            row['compatible'] &= bool(py and compatible and windows)
        return row

    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(one, sorted(versions, key=lambda v: tuple(map(int, v.split('.'))))))
    suitable = [row for row in rows if row['compatible']]
    assert suitable, 'No matching pair found; do not change accepted pins'
    selected = max(suitable, key=lambda r: tuple(map(int, r['version'].split('.'))))
    assert selected['packages']['pyside6-essentials']['requires_dist'] == ['shiboken6==' + selected['version']]
    result = dict(scope='Metadata audit only. Candidate is not an adopted release pin.',
        python='3.13.13', glibc='2.31', accepted_qt='6.11.2',
        selected_version=selected['version'], rows=rows)
    out = ROOT / 'Stage3D/Results'
    out.mkdir(parents=True, exist_ok=True)
    (out / 'qt-audit.json').write_text(json.dumps(result, indent=2) + '\n', encoding='ascii')
    print('Audited:', ', '.join(r['version'] for r in rows), 'candidate:', selected['version'])
    return result


def build(target, fetch=False):
    result_path = ROOT / 'Stage3D/Results/qt-audit.json'
    result = audit() if fetch or not result_path.exists() else json.loads(result_path.read_text())
    selected = next(r for r in result['rows'] if r['version'] == result['selected_version'])
    helper_spec = importlib.util.spec_from_file_location('packaging_helper', REPO / 'tools/stage2_packaging.py')
    helper = importlib.util.module_from_spec(helper_spec); helper_spec.loader.exec_module(helper)
    packages = {}
    for name in NAMES:
        key = 'compatible_linux' if target == 'linux-x64' else 'windows'
        wheel = min(selected['packages'][name][key], key=lambda w: w['size'])
        path = ROOT / 'Downloads/wheels' / wheel['filename']
        if fetch:
            helper.download(wheel['url'], path, wheel['digests']['sha256'])
        assert path.is_file() and sha(path) == wheel['digests']['sha256'], name
        packages[name] = dict(version=selected['version'], filename=wheel['filename'],
            sha256=wheel['digests']['sha256'], size=wheel['size'], url=wheel['url'])
    name = 'FRELLED_Linux_Stage3D_Qt' if target == 'linux-x64' else 'FRELLED_Windows_Stage3D_Qt_Harness'
    folder = ROOT / 'Stage3D' / name
    folder.mkdir(parents=True, exist_ok=True)
    files = {}

    def copy(source, relative):
        destination = folder / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        files[relative] = dict(sha256=sha(destination), size=destination.stat().st_size)

    copy(REPO / 'tools/stage3d_qt_runner.py', 'RUN_QT_TESTS.py')
    copy(REPO / 'tools/stage3d_qt_checks.py', 'qt_checks.py')
    copy(REPO / 'docs/phase6-installation/stage3d/INSTRUCTIONS.txt', 'README.txt')
    for item in packages.values():
        copy(ROOT / 'Downloads/wheels' / item['filename'], 'wheels/' + item['filename'])
    base_receipt = json.loads((REPO / 'docs/phase6-installation/stage3c/evidence' / (target + '-bundle.json')).read_text())
    manifest = dict(schema=1, target=target, candidate_qt=selected['version'], accepted_qt='6.11.2',
        base_manifest_sha256=base_receipt['manifest_sha256'], files=files, packages=packages,
        scope='Experimental Qt candidate only. Accepted pins and previous installations remain unchanged.')
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='ascii')
    output = ROOT / 'Packages' / (name + '.zip')
    with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in [*files, 'manifest.json']:
            archive.write(folder / relative, name + '/' + relative,
                compress_type=zipfile.ZIP_STORED if relative.endswith('.whl') else zipfile.ZIP_DEFLATED)
    receipt = dict(path=str(output), bytes=output.stat().st_size, sha256=sha(output),
        manifest_sha256=sha(folder / 'manifest.json'), candidate_qt=selected['version'], target=target)
    out = ROOT / 'Stage3D/Results'
    (out / (target + '-manifest.json')).write_text(json.dumps(manifest, indent=2) + '\n', encoding='ascii')
    (out / (target + '-bundle.json')).write_text(json.dumps(receipt, indent=2) + '\n', encoding='ascii')
    print(json.dumps(receipt, indent=2))
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', choices=('linux-x64', 'windows-x64'), default='linux-x64')
    parser.add_argument('--fetch', action='store_true')
    args = parser.parse_args(); build(args.target, args.fetch)
