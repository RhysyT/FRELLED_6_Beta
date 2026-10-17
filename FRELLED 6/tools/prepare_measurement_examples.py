"""Prepare M3 requests and run the worker, preserving any earlier run outputs."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/spectral-measurements/examples'


def main():
    manifest = json.loads((ROOT/'work/miriad-reference/manifest.json').read_text())
    requests = []
    for number, name in enumerate(('VirgoGalaxyTestOne', 'VirgoGalaxyTestThree', 'M33TestTwo'), 1):
        fixture = next(f for f in manifest['fixtures'] if f['path'].endswith(name+'_001_logspec.txt'))
        directory = OUT/f'{number:02d}_{name}'
        directory.mkdir(parents=True, exist_ok=True)
        source = ROOT.parent/fixture['fits']
        if not source.exists():
            source = ROOT.parent/'MiriadReference/Comparisons'/source.name
        request = dict(source=os.path.relpath(source, directory).replace('\\', '/'), mbspect=fixture['parameters'])
        (directory/'request.json').write_text(json.dumps(request, indent=2)+'\n')
        destination = directory/'result'
        if not destination.exists():
            process = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'),
                '--request', str(directory/'request.json'), '--output', str(destination)], capture_output=True, text=True)
            expected = 1 if name == 'M33TestTwo' else 0
            if process.returncode != expected:
                raise RuntimeError(process.stdout+process.stderr)
        requests.append(dict(name=name, source=os.path.relpath(source, OUT).replace('\\', '/'), mbspect=fixture['parameters']))
    # Place the rejected example first to make continue-on-failure easy to inspect.
    (OUT/'batch-request.json').write_text(json.dumps(dict(regions=[requests[2], *requests[:2]]), indent=2)+'\n')
    print('Three runnable M3 examples prepared, including intentional M33 rejection.')


if __name__ == '__main__':
    main()
