"""Prepare a documentation-only replacement of existing public release assets."""
import argparse
import copy
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tarfile
import zipfile

from prepare_public_release import ROOT, TESTING, changelog_page, load


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False)+'\n').encode('utf-8')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def members(z):
    names = z.namelist()
    assert len(names) == len(set(names)) and z.testzip() is None
    assert all(not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts
               and ':' not in n and '\\' not in n for n in names)
    result = {}
    for name in names:
        h = hashlib.sha256()
        with z.open(name) as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                h.update(block)
        result[name] = h.hexdigest()
    return result


def rewrite(source, destination, replacements, removed):
    with zipfile.ZipFile(source) as old:
        before = members(old)
        expected = {n:h for n,h in before.items() if not removed(n) and n not in replacements}
        expected.update({n:digest(data) for n,data in replacements.items()})
        with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as new:
            for info in old.infolist():
                if removed(info.filename) or info.filename in replacements:
                    continue
                with old.open(info) as src, new.open(copy.copy(info), 'w', force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, 1024 * 1024)
            for name, data in replacements.items():
                info = copy.copy(old.getinfo(name)) if name in before else zipfile.ZipInfo(name, (2026,1,1,0,0,0))
                if name not in before:
                    info.create_system = 3
                    info.external_attr = 0o100644 << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                new.writestr(info, data)
    with zipfile.ZipFile(destination) as checked:
        assert members(checked) == expected, destination
    unchanged = [n for n in before if not removed(n) and n not in replacements]
    assert all(expected[n] == before[n] for n in unchanged)
    return expected, len(unchanged)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--publication', type=Path, required=True)
    parser.add_argument('--manual', type=Path, required=True)
    parser.add_argument('--changelog', type=Path, required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--job', required=True)
    args = parser.parse_args()
    assert args.job.isalnum() and len(args.job) <= 8
    original = args.publication.resolve(strict=True)
    assert original.is_relative_to(TESTING.resolve())
    prior = json.loads(original.read_text(encoding='utf-8'))
    builder = load('refresh_builder', ROOT / 'tools/build_release.py')
    os.environ['FRELLED_WORK_DIR'] = str(TESTING / 'R49')
    paths = load('refresh_paths', ROOT / 'FRELLED 6/viewer/work_paths.py')
    out = paths.directory(args.job)
    assert not list(out.iterdir()), 'Preserve the previous refresh'
    revision = subprocess.check_output(['git', 'rev-parse', args.revision+'^{commit}'], cwd=ROOT, text=True).strip()
    inputs = builder.delivery_inputs(args.manual, None, args.changelog)
    extra_hashes = {n:r['sha256'] for n,r in inputs.items()}
    manual = {n:r['path'].read_bytes() for n,r in inputs.items() if n.startswith('HTML_Manual/')}
    changelog = inputs['Changelog.txt']['path'].read_bytes()
    assert digest(changelog) == extra_hashes['Changelog.txt']
    source_tar = subprocess.check_output(['git','archive',revision,'--','FRELLED 6/docs/manual'],cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(source_tar),mode='r:') as tar:
        sources = {m.name:tar.extractfile(m).read() for m in tar if m.isfile()}
    assert sources and not any(n.endswith('.backup') for n in sources)
    removed_guides = ['install_windows','install_linux','install_mac']
    assert all('FRELLED 6/docs/manual/'+n+'.md' not in sources and
               'HTML_Manual/manual/'+n+'.html' not in manual for n in removed_guides)
    assets, audits = [], {}
    for row in prior['assets']:
        old = Path(row['path'])
        assert builder.sha(old) == row['sha256'] and old.stat().st_size == row['bytes']
        destination = out / row['filename']
        if old.name.startswith('frelled-'):
            with zipfile.ZipFile(old) as z:
                before = members(z)
                indexed = json.loads(z.read('package-files.json'))
                assert before == dict(indexed, **{'package-files.json':digest(z.read('package-files.json'))})
                release = json.loads(z.read('release.json'))
            assert release['source_revision'] == prior['source_revision'] and release['version'] == prior['version']
            release.update(documentation_revision=revision, delivery_inputs=extra_hashes,
                           documentation_refresh_recipe_sha256=builder.sha(__file__))
            replacements = dict(manual, **{'Changelog.txt':changelog, 'release.json':encoded(release)})
            removed = lambda n: n.startswith('HTML_Manual/')
            indexed = {n:h for n,h in indexed.items() if not removed(n)}
            indexed.update({n:digest(data) for n,data in replacements.items()})
            replacements['package-files.json'] = encoded(indexed)
            expected, unchanged = rewrite(old,destination,replacements,removed)
            assert expected['blender_manifest.toml'] == before['blender_manifest.toml']
            audits[old.name] = dict(unchanged_non_document_members=unchanged, files=len(expected),
                                    inventory_exact=True, runtime_and_dependencies_unchanged=True)
        elif old.name.endswith('-developer.zip'):
            root = old.stem + '/'
            metadata = root + 'developer-release.json'
            with zipfile.ZipFile(old) as z:
                before = members(z)
                release = json.loads(z.read(metadata))
            assert release['source_revision'] == prior['source_revision'] and release['version'] == prior['version']
            assert before == {root+n:h for n,h in release['files'].items()} | {metadata:before[metadata]}
            removed = lambda n: n.startswith((root+'HTML_Manual/',root+'FRELLED 6/docs/manual/'))
            replacements = {root+n:data for n,data in (manual | sources).items()}
            replacements[root+'Changelog.txt'] = changelog
            indexed = {n[len(root):]:h for n,h in before.items() if not removed(n) and n != metadata}
            indexed.update({n[len(root):]:digest(data) for n,data in replacements.items()})
            release.update(documentation_revision=revision, files=indexed)
            replacements[metadata] = encoded(release)
            expected, unchanged = rewrite(old,destination,replacements,removed)
            audits[old.name] = dict(unchanged_non_document_members=unchanged, files=len(expected), inventory_exact=True)
        elif old.name.endswith('-manual.zip'):
            folder = out / old.stem
            folder.mkdir()
            for name,data in manual.items():
                target = folder / name.removeprefix('HTML_Manual/')
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(data)
            builder.archive(folder,destination)
        elif old.name == 'Changelog.txt':
            destination.write_bytes(changelog)
        else:
            shutil.copyfile(old,destination)
        updated = dict(row,path=str(destination),bytes=destination.stat().st_size,sha256=builder.sha(destination))
        if destination.suffix == '.zip':
            with zipfile.ZipFile(destination) as z:
                updated['files'] = len(z.namelist())
        assets.append(updated)
    site = out / 'site'
    site.mkdir()
    for name,data in manual.items():
        target = site / name.removeprefix('HTML_Manual/')
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    (site / '.nojekyll').write_bytes(b'')
    (site / 'Changelog.txt').write_bytes(changelog)
    (site / 'changelog.html').write_bytes(changelog_page(changelog))
    sums = out / 'SHA256SUMS.txt'
    sums.write_text(''.join(r['sha256']+'  '+r['filename']+'\n' for r in assets),encoding='ascii',newline='\n')
    notes = Path(prior['release_notes']).read_text(encoding='utf-8')
    notes = notes.replace('https://github.com/RhysyT/FRELLED_6_Beta/releases/download/'+prior['tag']+'/Changelog.txt',
                          'https://RhysyT.github.io/FRELLED_6_Beta/changelog.html')
    notes += ('\n## Documentation correction\n\nThe manual and developer/manual downloads were refreshed after publication '
              'to correct Markdown links and headings and remove superseded installation guides. '
              'The application code, dependencies, version and release tag are unchanged. '
              'Fresh checksums are provided. Existing installations can receive the corrected offline manual '
              'by installing the replacement ZIP. Documentation source: ['+revision+']('
              'https://github.com/RhysyT/FRELLED_6_Beta/commit/'+revision+').\n')
    (out / 'release-notes.md').write_text(notes,encoding='utf-8',newline='\n')
    record = dict(prior,documentation_revision=revision,assets=assets,checksum_file=str(sums),
                  release_notes=str(out/'release-notes.md'),site=str(site),site_files=builder.inventory(site),
                  removed_site_files=sorted(set(prior['site_files'])-set(builder.inventory(site))))
    builder.write(out/'publication.json',record)
    builder.write(out/'refresh-audit.json',dict(passed=True,source_revision=prior['source_revision'],
        documentation_revision=revision,version=prior['version'],archives=audits,
        delivery_inputs=extra_hashes,removed_guides=removed_guides,
        original_publication=str(original),original_archives_preserved=True,
        original_changelog_unchanged=builder.sha(inputs['Changelog.txt']['path']) == digest(changelog)))
    print(json.dumps(dict(output=str(out),version=prior['version'],archives=audits,site_files=len(record['site_files']))))


if __name__ == '__main__':
    main()
