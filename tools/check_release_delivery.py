"""Audit finished release archives without installing or activating the viewer."""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--html-manual', type=Path, required=True)
    parser.add_argument('--sample-fits', type=Path, required=True)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--preservation-reference', type=Path)
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location('_work_paths', ROOT / 'FRELLED 6/viewer/work_paths.py')
    paths = importlib.util.module_from_spec(spec); spec.loader.exec_module(paths)
    output = paths.directory('delivery')
    build = args.build.resolve()
    marker = args.html_manual / '_meta/.frelled-html-export.json'
    if not marker.is_file():
        marker = args.html_manual / '.frelled-html-export.json'
    report = json.loads(marker.read_text(encoding='utf-8'))
    extras = {'HTML_Manual/' + name: sha(args.html_manual / name) for name in report['files']}
    extras['Examples/M33.fits'] = sha(args.sample_fits)
    if args.prepare:
        assert not (output / 'before.json').exists(), 'Preserve the previous snapshot'
        protected = set(json.loads(args.preservation_reference.read_text(encoding='utf-8')))
        protected.update(str(p.resolve()) for p in (ROOT / 'FRELLED 6/docs').rglob('*') if p.is_file())
        protected.update(str(p.resolve()) for p in args.html_manual.rglob('*') if p.is_file())
        protected.update((str(args.sample_fits.resolve()), str(ROOT / 'FRELLED 6/FRELLED_v6.0.0_dev.blend')))
        before = {p: sha(p) for p in sorted(protected)}
        builder_spec = importlib.util.spec_from_file_location('_builder', ROOT / 'tools/build_release.py')
        builder = importlib.util.module_from_spec(builder_spec); builder_spec.loader.exec_module(builder)
        tracked = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', 'HEAD', '--', *builder.SOURCE_GROUPS],
                                          cwd=ROOT, text=True).splitlines()
        longest = max(len(str(build / ('FRELLED-6.0.0-beta.4-developer/' + p))) for p in tracked)
        assert longest < 240, longest
        write(output / 'before.json', before)
        write(output / 'inputs.json', dict(delivery_inputs=extras, longest_expected_path=longest))
        print(json.dumps(dict(protected_files=len(before), longest_expected_path=longest)))
        return
    checks = []

    def check(name, result):
        if not result:
            raise AssertionError(name)
        checks.append(name)

    def members(z, root=''):
        names = z.namelist()
        check('unique safe archive paths', len(names) == len(set(names)) and all(
            not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts
            and '\\' not in n and ':' not in n and n.startswith(root) for n in names))
        check('archive CRCs', z.testzip() is None)

    receipt = json.loads((build / 'build.json').read_text())
    revision, version = receipt['source_revision'], receipt['version']
    check('explicit delivery inputs match approved copies', receipt['delivery_inputs'] == extras)
    check('inputs unchanged since preparation', extras == json.loads((output / 'inputs.json').read_text())['delivery_inputs'])
    check('recorded builder matches source revision', hashlib.sha256(subprocess.check_output(
        ['git', 'show', revision + ':tools/build_release.py'], cwd=ROOT)).hexdigest() == receipt['build_recipe_sha256'])
    lock = json.loads((build / 'source/docs/phase6-installation/stage4a/candidate-dependencies.json').read_text())
    for row in receipt['artifacts']:
        archive = build / 'packages' / row['filename']
        check('artifact hash/size ' + archive.name, sha(archive) == row['sha256'] and archive.stat().st_size == row['bytes'])
        with zipfile.ZipFile(archive) as z:
            root = archive.stem + '/'
            members(z, root)
            if archive.name.endswith('-setup.zip'):
                metadata = json.loads(z.read(root + 'kit.json'))
                target = metadata['platform']
                check(target + ' kit identity', metadata['source_revision'] == revision and metadata['version'] == version)
                check(target + ' exact kit inventory', set(z.namelist()) == {root + n for n in metadata['files']} | {root + 'kit.json'})
                check(target + ' kit hashes', all(hashlib.sha256(z.read(root + n)).hexdigest() == h for n, h in metadata['files'].items()))
                check(target + ' kit manual and sample', all(metadata['files'].get(n) == h for n, h in extras.items()))
                check(target + ' no local export diagnostics', all(root + 'HTML_Manual/' + name not in z.namelist()
                      for name in ('.frelled-html-export.json', '_meta/.frelled-html-export.json')))
                extraction = output / ('w' if target == 'windows-x64' else 'l')
                check(target + ' extraction path lengths', max(len(str(extraction / n)) for n in z.namelist()) < 240)
                z.extractall(extraction)
                check(target + ' extracted hashes', all(sha(extraction / root / n) == h for n, h in metadata['files'].items()))
                for n in metadata['files']:
                    if n.endswith('.cmd'):
                        data = z.read(root + n)
                        check(target + ' CRLF ' + n, b'\r\n' in data and b'\n' not in data.replace(b'\r\n', b''))
                    if n.endswith('.sh'):
                        check(target + ' LF/executable ' + n, b'\r' not in z.read(root + n) and bool((z.getinfo(root + n).external_attr >> 16) & 0o111))
                with zipfile.ZipFile(io.BytesIO(z.read(root + metadata['extension']))) as inner:
                    members(inner)
                    manifest = tomllib.loads(inner.read('blender_manifest.toml').decode())
                    check(target + ' manifest', manifest['version'] == version and manifest['platforms'] == [target])
                    indexed = json.loads(inner.read('package-files.json'))
                    check(target + ' exact extension inventory', set(inner.namelist()) == set(indexed) | {'package-files.json'})
                    check(target + ' extension hashes', all(hashlib.sha256(inner.read(n)).hexdigest() == h for n, h in indexed.items()))
                    check(target + ' extension manual and sample', all(indexed.get(n) == h for n, h in extras.items()))
                    check(target + ' only approved FITS input', [n for n in inner.namelist() if n.lower().endswith('.fits')] == ['Examples/M33.fits'])
                    check(target + ' version testing is not blocked by manifest bounds',
                          manifest['blender_version_min'] == '4.2.0' and 'blender_version_max' not in manifest)
                    wheel_rows = lock['targets'][target]['packages']
                    check(target + ' all 24 locked wheels', len(manifest['wheels']) == len(wheel_rows) == 24 and all(
                        indexed.get('wheels/' + r['filename']) == r['sha256'] for r in wheel_rows.values()))
                    source = build / 'source/FRELLED 6'
                    runtime = [p for package in ('viewer', 'frelled_animation') for p in (source / package).glob('*.py')]
                    runtime += [p for p in (source / 'docs/help').rglob('*') if p.is_file()]
                    runtime += [source / 'viewer' / n for n in ('catalogue_html.html', 'catalogue_display.js')]
                    check(target + ' authoritative runtime/help/resources', all(indexed.get(p.relative_to(source).as_posix()) == sha(p) for p in runtime))
                template = json.loads((build / ('template-' + target + '.json')).read_text())
                check(target + ' empty script-free layout', template == dict(script_free=True, external_paths=[], scenes=1, objects=0))
            elif archive.name.endswith('-developer.zip'):
                metadata = json.loads(z.read(root + 'developer-release.json'))
                check('developer manual and sample', all(metadata['files'].get(n) == h for n, h in extras.items()))
                check('developer full inventory hashes', all(hashlib.sha256(z.read(root + n)).hexdigest() == h for n, h in metadata['files'].items()))
    sums = (build / 'packages/SHA256SUMS.txt').read_text()
    check('all artifact checksums', sums == ''.join(r['sha256'] + '  ' + r['filename'] + '\n' for r in receipt['artifacts']))
    before = json.loads((output / 'before.json').read_text())
    check('protected files unchanged', all(Path(p).is_file() and sha(p) == h for p, h in before.items()))
    total = sum(p.stat().st_size for folder in (build, output.parent) for p in folder.rglob('*') if p.is_file())
    result = dict(passed=True, checks=checks, source_revision=revision, version=version,
                  protected_files=len(before), output_bytes=total, delivery_inputs=extras)
    write(output / 'checks.json', result)
    print(json.dumps(dict(passed=True, checks=len(checks), protected_files=len(before), output_bytes=total)))


if __name__ == '__main__':
    main()
