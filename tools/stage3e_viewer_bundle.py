"""Build the offline, experimental full-viewer integration probe. No downloads."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent / 'Beta Release Testing'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def build(target, suffix=''):
    name = 'FRELLED_Linux_Stage3E_Viewer' if target == 'linux-x64' else 'FRELLED_Windows_Stage3E_Harness'
    if suffix and (not suffix.isalnum()):
        raise ValueError('Attempt suffix must be alphanumeric.')
    name += ('_'+suffix if suffix else '')
    folder = ROOT / 'Stage3E' / name
    if folder.exists():
        raise ValueError('Preserve existing bundles. Choose a new destination before rebuilding: '+str(folder))
    folder.mkdir(parents=True)
    files = {}

    def copy(source, relative):
        dest = folder / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        files[relative] = dict(sha256=sha(dest), size=dest.stat().st_size)

    for source in sorted((REPO / 'FRELLED 6/viewer').glob('*.py')):
        copy(source, 'source/FRELLED 6/viewer/'+source.name)
    # Full viewer registration imports the animation recipe/client package even
    # though this probe does not run an animation.
    for source in sorted((REPO / 'FRELLED 6/frelled_animation').glob('*.py')):
        copy(source, 'source/FRELLED 6/frelled_animation/'+source.name)
    for source in sorted((REPO / 'FRELLED 6/docs/help').rglob('*')):
        if source.is_file():
            copy(source, 'source/FRELLED 6/docs/help/'+source.relative_to(REPO / 'FRELLED 6/docs/help').as_posix())
    copy(REPO / 'FRELLED 6/FRELLED_v6.0.0_dev.blend', 'source/FRELLED 6/FRELLED_v6.0.0_dev.blend')
    copy(REPO.parent / 'User Stuff/FITS Files/M33.fits', 'inputs/M33.fits')
    copy(REPO / 'tools/stage3e_viewer_runner.py', 'RUN_VIEWER_TEST.py')
    copy(REPO / 'tools/stage3e_viewer_checks.py', 'viewer_checks.py')
    copy(REPO / 'docs/phase6-installation/stage3e/INSTRUCTIONS.txt', 'README.txt')
    evidence = REPO / 'docs/phase6-installation'
    # Receipts retain the original transfer hashes across Git newline conversion.
    def manifest_hash(stage, filename):
        return json.loads((evidence / stage / 'evidence' / filename).read_text())['manifest_sha256']

    manifest = dict(schema=1, target=target, candidate_qt='6.9.3', accepted_qt='6.11.2', files=files,
        base_manifest_sha256=manifest_hash('stage3c', target+'-bundle.json'),
        qt_manifest_sha256=manifest_hash('stage3d', target+'-bundle.json'),
        cursor_manifest_sha256=manifest_hash('stage3d', 'cursor-bundle.json') if target == 'linux-x64' else None,
        scope='Experimental source-viewer startup, M33 preview and real FITS-to-Qt integration. Not an installed extension or release policy.')
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='ascii')
    output = ROOT / 'Packages' / (name+'.zip')
    if output.exists():
        raise ValueError('Refusing to overwrite '+str(output))
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        for relative in [*files, 'manifest.json']:
            archive.write(folder / relative, name+'/'+relative)
    with zipfile.ZipFile(output) as archive:
        assert archive.testzip() is None
        for relative, record in files.items():
            assert hashlib.sha256(archive.read(name+'/'+relative)).hexdigest() == record['sha256']
    result = dict(path=str(output), bytes=output.stat().st_size, sha256=sha(output),
                  manifest_sha256=sha(folder / 'manifest.json'), target=target, zip_members_verified=len(files)+1)
    results = ROOT / 'Stage3E/Results'
    results.mkdir(exist_ok=True)
    for suffix, data in (('manifest', manifest), ('bundle', result)):
        (results / (target+'-'+suffix+'.json')).write_text(json.dumps(data, indent=2)+'\n', encoding='ascii')
    print(json.dumps(result, indent=2))
    return folder


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', choices=('linux-x64', 'windows-x64'), default='linux-x64')
    parser.add_argument('--suffix', default='')
    args = parser.parse_args()
    build(args.target, args.suffix)
