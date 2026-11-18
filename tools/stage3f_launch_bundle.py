"""Build a small source-launcher handoff, without wheels or FITS data."""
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
    assert not suffix or suffix.isalnum()
    name = ('FRELLED_Linux_Stage3F_Launchers' if target == 'linux-x64' else 'FRELLED_Windows_Stage3F_Harness')+('_'+suffix if suffix else '')
    folder = ROOT / 'Stage3F' / name
    archive = ROOT / 'Packages' / (name+'.zip')
    if folder.exists() or archive.exists():
        raise ValueError('Preserve previous attempts. Choose a new suffix.')
    folder.mkdir(parents=True)
    files = {}

    def copy(source, relative):
        path = folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, path)
        files[relative] = dict(sha256=sha(path), size=path.stat().st_size)

    for package in ('viewer', 'frelled_animation'):
        for source in sorted((REPO / 'FRELLED 6' / package).glob('*.py')):
            copy(source, 'source/FRELLED 6/'+package+'/'+source.name)
    for source in sorted((REPO / 'FRELLED 6/docs/help').rglob('*')):
        if source.is_file():
            copy(source, 'source/FRELLED 6/docs/help/'+source.relative_to(REPO / 'FRELLED 6/docs/help').as_posix())
    for name_ in ('Open_FRELLED_v6.0.0_dev.sh', 'Open_FRELLED_v6.0.0_dev.cmd', 'FRELLED_v6.0.0_dev.blend'):
        copy(REPO / 'FRELLED 6' / name_, 'source/FRELLED 6/'+name_)
    copy(REPO / 'Open_FRELLED.sh', 'source/Open_FRELLED.sh')
    copy(REPO / 'tools/stage3f_launch_runner.py', 'RUN_LAUNCH_TEST.py')
    copy(REPO / 'tools/stage3f_launch_checks.py', 'launch_checks.py')
    copy(REPO / 'docs/phase6-installation/stage3f/INSTRUCTIONS.txt', 'README.txt')
    previous = json.loads((REPO / 'docs/phase6-installation/stage3e/evidence' / (target+'-bundle.json')).read_text())
    manifest = dict(target=target, schema=1, files=files, previous_manifest_sha256=previous['manifest_sha256'],
        scope='Source-viewer launcher and supported save/reopen integration. Explicit private-site test preparation, not installed extension or first-run folders.')
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='ascii')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for relative in [*files, 'manifest.json']:
            z.write(folder / relative, name+'/'+relative)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert all(hashlib.sha256(z.read(name+'/'+p)).hexdigest() == r['sha256'] for p,r in files.items())
    receipt = dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive),
                   manifest_sha256=sha(folder / 'manifest.json'), members_verified=len(files)+1)
    results = ROOT / 'Stage3F/Results'
    results.mkdir(exist_ok=True)
    for tag, data in (('manifest', manifest), ('bundle', receipt)):
        (results / (target+'-'+tag+'.json')).write_text(json.dumps(data, indent=2)+'\n', encoding='ascii')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', choices=('linux-x64', 'windows-x64'), default='linux-x64')
    parser.add_argument('--suffix', default='')
    args = parser.parse_args()
    build(args.target, args.suffix)
