"""Audit a direct-install package and its existing source companions."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TESTING = ROOT.parent / 'Beta Release Testing'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load('direct_builder', ROOT / 'tools/build_release.py')
support = load('direct_preservation', ROOT / 'tools/stage3c_runner.py')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--prepare', action='store_true')
    parser.add_argument('--job', default='delivery')
    parser.add_argument('--target', choices=('windows-x64', 'linux-x64'), default='windows-x64')
    parser.add_argument('--version', default='6.0.0-beta.20261130.1', help='Expected version for the pre-build path check')
    args = parser.parse_args()
    assert args.job.isalnum() and len(args.job) <= 12
    os.environ['FRELLED_WORK_DIR'] = str(TESTING / ('S48' if args.target == 'linux-x64' else 'S45'))
    paths = load('direct_paths', ROOT / 'FRELLED 6/viewer/work_paths.py')
    out = paths.directory(args.job)
    build = args.build.resolve()
    assert build.is_relative_to(TESTING.resolve())
    if args.prepare:
        assert not (out / 'before.json').exists(), 'Preserve the earlier snapshot'
        protected = support.normal_preferences()
        protected += [ROOT / 'FRELLED 6/FRELLED_v6.0.0_dev.blend', ROOT / 'AGENTS.md', ROOT / 'Roadmap.md',
                      ROOT.parent.parent / '.codex/TechGuide.md']
        protected += [p for p in (ROOT / 'FRELLED 6/docs').rglob('*') if p.is_file()]
        for folder in (TESTING / 'Blender/blender-5.2.1-windows-x64', ROOT.parent / 'blender-5.2.1-windows-x64'):
            for pattern in ('*.dist-info/METADATA', '*.dist-info/RECORD'):
                protected += list((folder / '5.2/python/Lib/site-packages').glob(pattern))
        tracked = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', 'HEAD', '--', *builder.SOURCE_GROUPS], cwd=ROOT, text=True).splitlines()
        longest = max(len(str(build / ('FRELLED-' + args.version + '-developer/' + p))) for p in tracked)
        assert longest < 240, longest
        builder.write(out / 'before.json', support.snapshot(protected))
        builder.write(out / 'normal-preferences.json', support.snapshot(support.normal_preferences()))
        builder.write(out / 'paths.json', dict(longest_expected_path=longest))
        print(json.dumps(dict(snapshot=len(support.snapshot(protected)), longest_expected_path=longest)))
        return
    checks = []

    def check(name, value):
        assert value, name
        checks.append(name)

    receipt = json.loads((build / 'build.json').read_text())
    revision, version = receipt['source_revision'], receipt['version']
    check('builder matches recorded Git source', hashlib.sha256(subprocess.check_output(
        ['git', 'show', revision + ':tools/build_release.py'], cwd=ROOT)).hexdigest() == receipt['build_recipe_sha256'])
    known_targets = ('windows-x64', 'linux-x64')
    delivered_targets = {target for target in known_targets if any(
        r['filename'].startswith('frelled-') and r['filename'].endswith('-' + target + '.zip') for r in receipt['artifacts'])}
    check('staged platforms match directly delivered platforms', args.target in delivered_targets and
          {p.name for p in build.glob('extension-*')} == {'extension-' + target for target in delivered_targets})
    direct = [r for r in receipt['artifacts'] if r['filename'].startswith('frelled-') and r['filename'].endswith('-' + args.target + '.zip')]
    check('one directly installable target ZIP delivered', len(direct) == 1 and direct[0]['filename'].endswith('-' + args.target + '.zip'))
    for row in receipt['artifacts']:
        archive = build / 'packages' / row['filename']
        check('artifact checksum and size: ' + archive.name, builder.sha(archive) == row['sha256'] and archive.stat().st_size == row['bytes'])
        with zipfile.ZipFile(archive) as z:
            names = z.namelist()
            check('safe unique paths and CRCs: ' + archive.name, len(names) == len(set(names)) and z.testzip() is None and all(
                not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts and ':' not in n and '\\' not in n for n in names))
            if row is direct[0]:
                manifest = tomllib.loads(z.read('blender_manifest.toml').decode())
                check('manifest platform, date version and licence', manifest['version'] == version and manifest['platforms'] == [args.target]
                      and manifest['license'] == ['SPDX:GPL-3.0-or-later'])
                indexed = json.loads(z.read('package-files.json'))
                check('exact root-level extension inventory', set(names) == set(indexed) | {'package-files.json'})
                check('all installed member hashes match inventory', all(hashlib.sha256(z.read(n)).hexdigest() == h for n,h in indexed.items()))
                check('no nested setup ZIP or installation scripts', '__init__.py' in names and 'extension_entry.py' in names and not any(n.endswith('.zip') for n in names)
                      and 'Install_FRELLED.cmd' not in names)
                release = json.loads(z.read('release.json'))
                check('release metadata identifies exact committed source', release['source_revision'] == revision and release['version'] == version and release['platform'] == args.target)
                target_lock = json.loads((build / 'source/docs/phase6-installation/stage4a/candidate-dependencies.json').read_text())['targets'][args.target]
                lock = target_lock['packages']
                check('all 24 unchanged locked dependency wheels', len(manifest['wheels']) == len(lock) == 24 and all(
                    indexed.get('wheels/' + p['filename']) == p['sha256'] for p in lock.values()))
                check('manifest wheels exactly match locked filenames', set(manifest['wheels']) == {'./wheels/' + p['filename'] for p in lock.values()})
                manual = {n:h for n,h in receipt['delivery_inputs'].items() if n.startswith('HTML_Manual/')}
                if 'Changelog.txt' in receipt['delivery_inputs']:
                    check('changelog matches the explicit release input', indexed.get('Changelog.txt') == receipt['delivery_inputs']['Changelog.txt'])
                if manual:
                    check('approved offline manual files match exactly', all(indexed.get(n) == h for n,h in manual.items()) and
                          {n for n in indexed if n.startswith('HTML_Manual/')} == set(manual))
                    check('offline manual entry and installation guide included', 'HTML_Manual/index.html' in manual and
                          'HTML_Manual/manual/install-general.html' in manual)
                    check('M33 remains a separate optional download', not any(n.lower().endswith('.fits') for n in names))
                if args.target == 'linux-x64':
                    cursor = target_lock['native_cursor']
                    check('Linux cursor library and notice match locked hashes', all(
                        indexed.get(dest) == cursor['files'][original]['sha256'] for dest, original in (
                            ('native/linux-x64/libxcb-cursor.so.0', 'lib/libxcb-cursor.so.0'),
                            ('licenses/libxcb-cursor0/copyright', 'licenses/libxcb-cursor0/copyright'))))
                    check('Linux cursor provenance matches lock', json.loads(z.read('licenses/libxcb-cursor0/provenance.json')) == cursor['package'])
                source = build / 'source/FRELLED 6'
                files = [p for package in ('viewer', 'frelled_animation', 'docs/help') for p in (source / package).rglob('*') if p.is_file()]
                files += [source / n for n in ('extension_entry.py', 'launch_profile.py', 'installed_dependencies.py')]
                check('all authoritative runtime and panel help files included', all(indexed.get(p.relative_to(source).as_posix()) == builder.sha(p) for p in files))
                wrapper = (build / 'source/tools/stage3h_extension/__init__.py').read_text().replace(
                    'Experimental installed-viewer lifecycle wrapper, without release launchers.', 'FRELLED installed viewer lifecycle.').replace('installed prototype', 'installed viewer')
                check('production lifecycle wrapper matches source with platform line endings',
                      z.read('__init__.py').decode().replace('\r\n', '\n') == wrapper)
            elif archive.name.endswith('-developer.zip'):
                root = archive.stem + '/'
                record = json.loads(z.read(root + 'developer-release.json'))
                check('developer archive matches committed source', record['source_revision'] == revision and record['version'] == version)
                check('developer inventory hashes', all(hashlib.sha256(z.read(root+n)).hexdigest() == h for n,h in record['files'].items()))
                check('developer includes direct-install implementation', root + 'FRELLED 6/extension_entry.py' in names)
            elif archive.name.endswith('-third-party-sources.zip'):
                check('third-party source archives retained', len([n for n in names if n.endswith('.tar.xz')]) == 2)
    check('all package checksums recorded', (build / 'packages/SHA256SUMS.txt').read_text() == ''.join(r['sha256']+'  '+r['filename']+'\n' for r in receipt['artifacts']))
    template = json.loads((build / ('template-' + args.target + '.json')).read_text())
    check('empty layout is script free with no external references', template == dict(script_free=True, external_paths=[], scenes=1, objects=0))
    before = json.loads((out / 'before.json').read_text())
    changed = [p for p,h in before.items() if not Path(p).is_file() or builder.sha(p) != h]
    check('normal Blender configuration inventory unchanged', support.snapshot(support.normal_preferences()) == json.loads((out / 'normal-preferences.json').read_text()))
    if not changed:
        check('protected files unchanged', True)
    builder.write(out / 'result.json', dict(passed=not changed, archive_checks_passed=True, checks=checks,
                  protected_files=len(before), protected_unchanged=len(before)-len(changed), protected_changes=changed, source_revision=revision,
                  version=version, build=str(build), direct=direct[0], checker_sha256=builder.sha(__file__)))
    print(json.dumps(dict(passed=not changed, archive_checks_passed=True, checks=len(checks), protected=len(before),
                         protected_changes=changed, direct=direct[0]['filename'])))
    assert not changed, 'Protected files changed. See result.json for the completed archive audit and affected paths.'


if __name__ == '__main__':
    main()
