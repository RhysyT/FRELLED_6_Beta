"""Prepare real M5 PNG/PS examples and a one-click graphical batch launcher."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'work/spectral-plotting/examples')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((ROOT/'work/miriad-reference/manifest.json').read_text())
    regions = []
    fixtures = [f for f in manifest['fixtures'] if f['path'].endswith('_logspec.txt')]
    fixtures.sort(key=lambda f: ('M33TestTwo' not in f['path'], f['path']))
    for fixture in fixtures:
        source = ROOT.parent/fixture['fits']
        if not source.exists():
            source = ROOT.parent/'MiriadReference/Comparisons'/source.name
        regions.append(dict(name=Path(fixture['path']).name.removesuffix('_logspec.txt'),
            source=os.path.relpath(source, output).replace('\\', '/'), mbspect=fixture['parameters']))
    request = output/'request.json'
    request.write_text(json.dumps(dict(regions=regions), indent=2)+'\n')
    for mode, save in (('png', 'full'), ('postscript', 'quick')):
        process = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'),
            '--request', str(request), '--output', str(output/mode), '--save-mode', save,
            '--plot-mode', mode, '--plot-directory', str(output/mode/'plots')], capture_output=True, text=True)
        (output/(mode+'-terminal.txt')).write_text(process.stdout+process.stderr, encoding='utf-8')
        status = json.loads((output/mode/'status.json').read_text())
        assert process.returncode == 1 and [s['status'] for s in status['regions']] == ['failed']+['complete']*5, status
        print(mode+': five plotted, pathological M33 rejected')
    launcher = ('@echo off\r\n"'+str(ROOT.parent/'blender-5.2.1-windows-x64/5.2/python/bin/python.exe')+
        '" "'+str(ROOT/'tools/open_spectrum_example.py')+'" "'+str(request)+'"\r\n')
    (output/'Open_spectra.cmd').write_bytes(launcher.encode('utf-8'))
    print('Examples: '+str(output))


if __name__ == '__main__':
    main()
