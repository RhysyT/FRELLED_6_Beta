"""Snapshot the experimental isolated source profile without dependencies or data."""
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
    name = ('FRELLED_Linux_Stage3G_Profile' if target == 'linux-x64' else 'FRELLED_Windows_Stage3G_Harness')+('_'+suffix if suffix else '')
    folder = ROOT / 'Stage3G' / name
    archive = ROOT / 'Packages' / (name+'.zip')
    if folder.exists() or archive.exists():
        raise ValueError('Keep previous attempts. Choose a new suffix.')
    folder.mkdir(parents=True)
    files = {}
    def copy(source, relative):
        dest = folder / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        files[relative] = dict(sha256=sha(dest), size=dest.stat().st_size)
    for package in ('viewer','frelled_animation'):
        for file in sorted((REPO / 'FRELLED 6' / package).glob('*.py')):
            copy(file, 'source/FRELLED 6/'+package+'/'+file.name)
    for file in sorted((REPO / 'FRELLED 6/docs/help').rglob('*')):
        if file.is_file():
            copy(file, 'source/FRELLED 6/docs/help/'+file.relative_to(REPO / 'FRELLED 6/docs/help').as_posix())
    for file in ('Open_FRELLED_v6.0.0_dev.sh','Open_FRELLED_v6.0.0_dev.cmd','FRELLED_v6.0.0_dev.blend','launch_profile.py'):
        copy(REPO / 'FRELLED 6' / file, 'source/FRELLED 6/'+file)
    for file in ('Open_FRELLED.sh','Open_FRELLED.cmd','Start_FRELLED.sh','Start_FRELLED.cmd'):
        copy(REPO / file, 'source/'+file)
    for tool, name_ in (('runner','RUN_PROFILE_TEST.py'),('observer','profile_observer.py'),('worker','profile_worker.py')):
        copy(REPO / ('tools/stage3g_profile_'+tool+'.py'), name_)
    copy(REPO / 'docs/phase6-installation/stage3g/INSTRUCTIONS.txt', 'README.txt')
    prior = json.loads((REPO / 'docs/phase6-installation/stage3f/evidence' / (target+'-bundle.json')).read_text())
    manifest = dict(target=target, schema=1, files=files, previous_manifest_sha256=prior['manifest_sha256'],
        scope='Isolated source profile, first-run workspace and profile-aware reopen. Not an installed extension or release dependency policy.')
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='ascii')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in [*files,'manifest.json']:
            z.write(folder / p, name+'/'+p)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert all(hashlib.sha256(z.read(name+'/'+p)).hexdigest()==r['sha256'] for p,r in files.items())
    receipt = dict(path=str(archive), bytes=archive.stat().st_size, sha256=sha(archive), manifest_sha256=sha(folder / 'manifest.json'), members_verified=len(files)+1)
    results = ROOT / 'Stage3G/Results'; results.mkdir(exist_ok=True)
    for tag, data in (('manifest',manifest),('bundle',receipt)):
        (results / (target+'-'+tag+'.json')).write_text(json.dumps(data, indent=2)+'\n', encoding='ascii')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target',choices=('linux-x64','windows-x64'),default='linux-x64')
    parser.add_argument('--suffix',default='')
    args=parser.parse_args(); build(args.target,args.suffix)
