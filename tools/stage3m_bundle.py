"""Build an offline installed-viewer harness without wheels or science data."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent/'Beta Release Testing'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build(target, suffix):
    assert suffix.isalnum()
    name = ('FRELLED_Linux_Stage3M_Closeout' if target == 'linux-x64' else 'FRELLED_Windows_Stage3M_Harness')+'_'+suffix
    folder = ROOT/'Stage3M'/name
    archive = ROOT/'Packages'/(name+'.zip')
    assert not folder.exists() and not archive.exists(), 'Preserve previous attempts. Use a new suffix.'
    folder.mkdir(parents=True)
    files = {}
    def copy(source, name):
        dest = folder/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
        files[name] = dict(sha256=sha(dest), size=dest.stat().st_size)
    for package in ('viewer','frelled_animation'):
        for path in (REPO/'FRELLED 6'/package).glob('*.py'):
            copy(path, 'extension_source/'+package+'/'+path.name)
    for path in (REPO/'FRELLED 6/docs/help').rglob('*'):
        if path.is_file():
            copy(path, 'extension_source/docs/help/'+path.relative_to(REPO/'FRELLED 6/docs/help').as_posix())
    copy(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend', 'extension_source/FRELLED_v6.0.0_dev.blend')
    copy(REPO/'FRELLED 6/launch_profile.py', 'extension_source/launch_profile.py')
    copy(REPO/'FRELLED 6/installed_dependencies.py', 'extension_source/installed_dependencies.py')
    for path in (REPO/'tools/stage3h_extension').glob('*'):
        if path.is_file():
            copy(path, 'extension_source/'+path.name)
    for source, destination in [('tools/stage3m_runner.py','RUN_CLOSEOUT_TEST.py'), ('tools/stage3h_runner.py','support.py'), ('tools/stage3m_observer.py','observer.py'), ('tools/stage3i_template.py','template.py'),
                         ('tools/stage3h_checks.py','checks.py'), ('tools/stage3m_recovery.py','recovery.py'), ('tools/stage3j_worker.py','managed_worker.py'), ('tools/stage3c_runner.py','preservation.py'),
                         ('FRELLED 6/launch_profile.py','launch_profile.py'),
                         ('docs/phase6-installation/stage3m/INSTRUCTIONS.txt','README.txt')]:
        copy(REPO/source, destination)
    previous = json.loads((REPO/'docs/phase6-installation/stage3l/evidence'/(target+('-r2.json' if target=='windows-x64' else '-r1.json'))).read_text())
    base = json.loads((REPO/'docs/phase6-installation/stage3c/evidence'/(target+'-manifest.json')).read_text())
    base_receipt = json.loads((REPO/'docs/phase6-installation/stage3c/evidence'/(target+'-bundle.json')).read_text())
    manifest = dict(schema=1, target=target, files=files, previous_manifest_sha256=previous['manifest_sha256'],
        packages=base['packages'],base_manifest_sha256=base_receipt['manifest_sha256'])
    (folder/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='ascii')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for name_ in [*files,'manifest.json']:
            z.write(folder/name_, name+'/'+name_)
    with zipfile.ZipFile(archive) as z:
        assert {p.split('/')[0] for p in z.namelist()} == {folder.name}
        assert z.testzip() is None
        assert all(hashlib.sha256(z.read(name+'/'+p)).hexdigest() == r['sha256'] for p,r in files.items())
    receipt = dict(path=str(archive), folder=str(folder), bytes=archive.stat().st_size, sha256=sha(archive),
        manifest_sha256=sha(folder/'manifest.json'), members_verified=len(files)+1)
    results = ROOT/'Stage3M/Results'; results.mkdir(exist_ok=True)
    (results/(target+'-'+suffix+'.json')).write_text(json.dumps(receipt, indent=2)+'\n', encoding='ascii')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--target', choices=('windows-x64','linux-x64'), required=True)
    p.add_argument('--suffix', required=True)
    args=p.parse_args(); build(args.target, args.suffix)
