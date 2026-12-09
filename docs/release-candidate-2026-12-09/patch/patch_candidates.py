"""One-off verified shutdown patch for the existing r68 candidate archives."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tomllib
import zipfile

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO/'tools'))
import build_release as builder
from refresh_release_docs import digest, encoded, members, rewrite
import stage3c_runner as preservation


def git(*args):
    return subprocess.check_output(['git', *args], cwd=REPO)


def git_file(revision, name):
    return git('show', revision+':'+name)


def source_tree(revision):
    result = {}
    for row in git('ls-tree', '-r', '-z', revision, '--', *builder.SOURCE_GROUPS).split(b'\0'):
        if not row:
            continue
        fields, name = row.split(b'\t', 1)
        mode, kind, oid = fields.decode().split()
        name = name.decode()
        if name == 'docs/TechGuide.md':
            continue
        assert kind == 'blob' and mode in ('100644', '100755'), name
        result[name] = oid
    return result


def exported_files(revision, names):
    # Git archive applies the repository's export/line-ending rules.
    with tarfile.open(fileobj=io.BytesIO(git('archive', revision, '--', *names)), mode='r:') as tar:
        return {m.name: tar.extractfile(m).read() for m in tar if m.isfile() and m.name in names}


def verify_index(path, prefix, metadata):
    with zipfile.ZipFile(path) as z:
        hashes = members(z)
        record = json.loads(z.read(prefix+metadata))
        key = 'files' if prefix else None
        indexed = record[key] if key else record
        expected = {prefix+n: h for n, h in indexed.items()}
        assert hashes == expected | {prefix+metadata: hashes[prefix+metadata]}
    return hashes


def main():
    revision = git('rev-parse', sys.argv[1]+'^{commit}').decode().strip()
    testing = REPO.parent/'Beta Release Testing'
    old_build = testing/'B4/r68'
    old_pub = testing/'R49/r68'
    out = testing/'B4/p70'
    public = testing/'R49/p70'
    assert not out.exists() and not public.exists(), 'Preserve earlier patch attempts'
    receipt = json.loads((old_build/'build.json').read_text())
    publication = json.loads((old_pub/'publication.json').read_text())
    base = receipt['source_revision']
    version = receipt['version']
    assert publication['source_revision'] == base and publication['version'] == version
    runtime = 'FRELLED 6/viewer/__init__.py'
    runtime_groups = ['FRELLED 6/viewer', 'FRELLED 6/frelled_animation', 'FRELLED 6/docs/help',
                      'FRELLED 6/extension_entry.py', 'FRELLED 6/launch_profile.py',
                      'FRELLED 6/installed_dependencies.py']
    assert git('diff', '--name-only', base, revision, '--', *runtime_groups).decode().splitlines() == [runtime]
    assert git_file(revision, runtime) == (REPO/runtime).read_bytes().replace(b'\r\n', b'\n')
    recipe = dict(base_source_revision=base, revision=revision,
                  recipe_sha256=builder.sha(__file__), runtime_files=['viewer/__init__.py'])
    originals = [old_build/'packages'/r['filename'] for r in receipt['artifacts']]
    originals += [Path(r['path']) for r in publication['assets']]
    protected = originals + preservation.normal_preferences()
    protected += [REPO/'AGENTS.md', REPO/'Roadmap.md', REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend',
                  REPO/'FRELLED 6/docs/manual/index.md.backup', REPO.parent/'User Stuff/Notes/Changelog.txt']
    before = preservation.snapshot(protected)
    for row in receipt['artifacts']:
        path = old_build/'packages'/row['filename']
        assert path.stat().st_size == row['bytes'] and builder.sha(path) == row['sha256']
    for row in publication['assets']:
        assert builder.sha(row['path']) == row['sha256']
    out.mkdir()
    public.mkdir()
    packages = out/'packages'
    packages.mkdir()
    builder.write(out/'protected-before.json', before)
    audits = {}
    direct = {}
    for target in ('windows-x64', 'linux-x64'):
        name = 'frelled-'+version+'-'+target+'.zip'
        old = old_build/'packages'/name
        with zipfile.ZipFile(old) as z:
            original = members(z)
            index = json.loads(z.read('package-files.json'))
            assert original == index | {'package-files.json': original['package-files.json']}
            assert z.read('viewer/__init__.py') == git_file(base, runtime)
            release = json.loads(z.read('release.json'))
            assert release['source_revision'] == base
        release.update(source_revision=revision, archive_patch=recipe)
        replacements = {'viewer/__init__.py': git_file(revision, runtime), 'release.json': encoded(release)}
        index.update({n: digest(data) for n, data in replacements.items()})
        replacements['package-files.json'] = encoded(index)
        path = packages/name
        hashes, unchanged = rewrite(old, path, replacements, lambda n: False)
        assert verify_index(path, '', 'package-files.json') == hashes
        assert {n for n in original if original[n] != hashes[n]} == set(replacements)
        with zipfile.ZipFile(path) as z:
            manifest = tomllib.loads(z.read('blender_manifest.toml').decode())
            assert manifest['version'] == version and manifest['platforms'] == [target]
            lock = json.loads(git_file(revision, 'docs/phase6-installation/stage4a/candidate-dependencies.json'))['targets'][target]['packages']
            assert len(lock) == 24 and all(hashes['wheels/'+r['filename']] == r['sha256'] for r in lock.values())
        audits[name] = dict(changed=sorted(replacements), unchanged_members=unchanged,
                            exact_inventory=True, dependencies_manifest_layout_manual_unchanged=True)
        direct[target] = path
        print('PATCHED', name, flush=True)

    old_tree, tree = source_tree(base), source_tree(revision)
    name = 'FRELLED-'+version+'-developer.zip'
    prefix = name[:-4]+'/'
    old = old_build/'packages'/name
    with zipfile.ZipFile(old) as z:
        original = members(z)
        metadata = prefix+'developer-release.json'
        record = json.loads(z.read(metadata))
        assert original == {prefix+n: h for n, h in record['files'].items()} | {metadata: original[metadata]}
        readme = z.read(prefix+'README.md').replace(base.encode(), revision.encode())
    changed_source = [n for n in tree if tree[n] != old_tree.get(n)]
    changes = {prefix+n: data for n, data in exported_files(revision, changed_source).items()}
    assert len(changes) == len(changed_source)
    removed = {prefix+n for n in old_tree if n not in tree}
    changes[prefix+'README.md'] = readme
    index = {n: h for n, h in record['files'].items() if prefix+n not in removed}
    index.update({n.removeprefix(prefix): digest(data) for n, data in changes.items()})
    record.update(source_revision=revision, archive_patch=recipe, files=index)
    changes[metadata] = encoded(record)
    path = packages/name
    hashes, unchanged = rewrite(old, path, changes, lambda n: n in removed)
    assert verify_index(path, prefix, 'developer-release.json') == hashes
    # Stream a fresh Git export for independent, exact source-byte verification.
    with (out/'git-export.log').open('wb') as log:
        process = subprocess.Popen(['git', 'archive', revision, '--', *builder.SOURCE_GROUPS],
                                   cwd=REPO, stdout=subprocess.PIPE, stderr=log)
        verified = set()
        try:
            with tarfile.open(fileobj=process.stdout, mode='r|') as tar:
                for member in tar:
                    if not member.isfile() or member.name == 'docs/TechGuide.md':
                        continue
                    h = hashlib.sha256()
                    with tar.extractfile(member) as stream:
                        for block in iter(lambda: stream.read(1024*1024), b''):
                            h.update(block)
                    assert hashes[prefix+member.name] == h.hexdigest(), member.name
                    verified.add(member.name)
            assert process.wait(timeout=60) == 0
            assert verified == set(tree)
        finally:
            process.stdout.close()
            if process.poll() is None:
                process.kill()
                process.wait()
    audits[name] = dict(changed=sorted(changes), removed=sorted(removed), unchanged_members=unchanged,
                        exact_inventory=True, all_committed_source_members_match=True, source_members=len(tree))
    print('PATCHED', name, flush=True)

    for target, extension in direct.items():
        name = 'FRELLED-'+version+'-'+target+'-setup.zip'
        prefix = name[:-4]+'/'
        old = old_build/'packages'/name
        with zipfile.ZipFile(old) as z:
            original = members(z)
            record = json.loads(z.read(prefix+'kit.json'))
            assert original == {prefix+n: h for n, h in record['files'].items()} | {prefix+'kit.json': original[prefix+'kit.json']}
        record['files'][record['extension']] = builder.sha(extension)
        record.update(source_revision=revision, archive_patch=recipe)
        replacements = {prefix+record['extension']: extension.read_bytes(), prefix+'kit.json': encoded(record)}
        hashes, unchanged = rewrite(old, packages/name, replacements, lambda n: False)
        assert verify_index(packages/name, prefix, 'kit.json') == hashes
        assert hashes[prefix+record['extension']] == builder.sha(extension)
        audits[name] = dict(changed=sorted(replacements), unchanged_members=unchanged,
                            exact_inventory=True, inner_extension_matches_direct=True)
        print('PATCHED', name, flush=True)

    artifacts = []
    for row in receipt['artifacts']:
        path = packages/row['filename']
        if not path.exists():
            shutil.copyfile(old_build/'packages'/path.name, path)
            assert builder.sha(path) == row['sha256']
        with zipfile.ZipFile(path) as z:
            count = len(z.namelist())
        artifacts.append(dict(row, bytes=path.stat().st_size, sha256=builder.sha(path), files=count))
    (packages/'SHA256SUMS.txt').write_text(''.join(r['sha256']+'  '+r['filename']+'\n' for r in artifacts), encoding='ascii', newline='\n')
    builder.write(out/'build.json', dict(receipt, source_revision=revision, source_files=len(tree),
                  output=str(out), artifacts=artifacts, archive_patch=recipe, patched_from=str(old_build)))
    updated = []
    for row in publication['assets']:
        path = packages/row['filename']
        if not path.exists():
            path = public/row['filename']
            shutil.copyfile(row['path'], path)
            assert builder.sha(path) == row['sha256']
        value = dict(row, path=str(path), bytes=path.stat().st_size, sha256=builder.sha(path))
        if path.suffix == '.zip':
            with zipfile.ZipFile(path) as z:
                value['files'] = len(z.namelist())
        updated.append(value)
    sums = public/'SHA256SUMS.txt'
    sums.write_text(''.join(r['sha256']+'  '+r['filename']+'\n' for r in updated), encoding='ascii', newline='\n')
    site = public/'site'
    shutil.copytree(publication['site'], site)
    assert builder.inventory(site) == publication['site_files']
    notes = Path(publication['release_notes']).read_text(encoding='utf-8').replace(base, revision)
    notes += ('\n## Candidate patch\n\nIncludes the tested native-panel shutdown guard. Existing dependency, '
              'layout, manifest, manual and changelog payloads are unchanged. The version is unchanged.\n')
    (public/'release-notes.md').write_text(notes, encoding='utf-8', newline='\n')
    builder.write(public/'publication.json', dict(publication, source_revision=revision, archive_patch=recipe,
                  assets=updated, checksum_file=str(sums), release_notes=str(public/'release-notes.md'), site=str(site)))
    spec = importlib.util.spec_from_file_location('patch_profile', REPO/'FRELLED 6/launch_profile.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    blender = REPO.parent/'blender-5.2.1-windows-x64/blender.exe'
    for target, path in direct.items():
        builder.run_blender(blender, helper, out/'profile', out, 'validate-'+target,
                            ['--command', 'extension', 'validate', str(path)])
    after = preservation.snapshot(protected)
    assert before == after, 'A protected input changed'
    builder.write(out/'protected-after.json', after)
    builder.write(out/'patch-audit.json', dict(passed=True, version=version, source_revision=revision,
                  archive_patch=recipe, archives=audits, protected_inputs_unchanged=len(before),
                  originals_preserved=True, blender_extension_validation=['windows-x64', 'linux-x64'],
                  public_assets=len(updated), site_unchanged=True, changelog_unchanged=True,
                  full_rebuild_performed=False))
    print(json.dumps(dict(output=str(out), public=str(public), patched_archives=len(audits), passed=True)), flush=True)


if __name__ == '__main__':
    main()
