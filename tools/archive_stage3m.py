"""Retain compact closeout evidence without copying installed environments."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent/'Beta Release Testing'
OUT = REPO/'docs/phase6-installation/stage3m/evidence'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(job, suffix):
    job = job.resolve(strict=True)
    assert job.is_relative_to(ROOT) and job.name.startswith('m-')
    receipt = json.loads((job/'receipt.json').read_text())
    assert receipt['passed'], receipt.get('error')
    OUT.mkdir(exist_ok=True)
    def copy(source, relative):
        destination = OUT/relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
    for name in ('receipt.json','first.json','refusal.json','reopen.json','recovery.json','recovery-gui.json',
                 'first-viewer.png','reopen-viewer.png','WINDOWS_STAGE3M_CLOSEOUT_REPORT.txt'):
        copy(job/name, name)
    for path in sorted((job/'Project/Movies').glob('*.png')):
        copy(path, path.name)
    for path in sorted((job/'w/Work/Jobs/display-animation').glob('*/result.json')):
        operation = json.loads((path.parent/'request.json').read_text())['operation']
        copy(path, 'animation-'+operation+'.json')
    build = ROOT/'Stage3M/Results'/('windows-x64-'+suffix+'.json')
    build_receipt = json.loads(build.read_text())
    assert build_receipt['manifest_sha256']==receipt['manifest_sha256']
    copy(build, build.name)
    bundle = Path(build_receipt['folder'])
    copy(bundle/'manifest.json', 'windows-manifest.json')
    summary = dict(passed=True, assertions=sum(len(row['checks']) for row in receipt['phases'].values()),
        phases={name:len(row['checks']) for name,row in receipt['phases'].items()},
        metadata_files=receipt['checked_metadata_files'], job=str(job),
        evidence={str(p.relative_to(OUT)):sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='summary.json'})
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='ascii')
    print(json.dumps({key:summary[key] for key in ('passed','assertions','phases','metadata_files')},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('job',type=Path)
    parser.add_argument('--suffix',required=True)
    args=parser.parse_args()
    archive(args.job,args.suffix)
