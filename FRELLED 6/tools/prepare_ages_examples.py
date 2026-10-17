"""Run six immutable reference requests in both AGES modes, into a new folder."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'work/ages-products/examples')
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((ROOT/'work/miriad-reference/manifest.json').read_text())
    regions = []
    # Rejected M33 first demonstrates that each batch still processes Virgo.
    fixtures = [f for f in manifest['fixtures'] if f['path'].endswith('_logspec.txt')]
    fixtures.sort(key=lambda f: ('M33TestTwo' not in f['path'], f['path']))
    for fixture in fixtures:
        source = ROOT.parent/fixture['fits']
        if not source.exists():
            source = ROOT.parent/'MiriadReference/Comparisons'/source.name
        name = Path(fixture['path']).name.removesuffix('_logspec.txt')
        regions.append(dict(name=name, source=os.path.relpath(source, output).replace('\\', '/'),
                            mbspect=fixture['parameters']))
    request = output/'request.json'
    request.write_text(json.dumps(dict(regions=regions), indent=2)+'\n')
    for mode in ('quick', 'full'):
        process = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'),
            '--request', str(request), '--output', str(output/mode), '--save-mode', mode],
            capture_output=True, text=True)
        (output/(mode+'-terminal.txt')).write_text(process.stdout+process.stderr, encoding='utf-8')
        status = json.loads((output/mode/'status.json').read_text())
        assert process.returncode == 1 and status['status'] == 'partial_failure', status
        assert [s['status'] for s in status['regions']] == ['failed']+['complete']*5, status
        print(f'{mode}: five completed, pathological M33 rejected. {output/mode/"Mbspect"}')
    readme = '''# M4 AGES comparison examples

Both batches have already been run. Each `Mbspect` directory contains products
for M33TestOne and VirgoGalaxyTestOne/Two/Three/Four, with the `_001` suffixes.

- [Quick files](quick/Mbspect): `<name>_mbspect.txt` inputs only, plus input provenance.
- [Full files](full/Mbspect): the same inputs plus `<name>_logspec.txt` containing
  inputs, measurements and the residual spectrum. Detailed diagnostics are in
  `<name>_provenance.json`, outside the AGES text contract.
- [Saved request](request.json) uses the original six examples' settings, including
  their historical `device=/XSERVE` request. No plotting was performed (M5).
- [Quick terminal](quick-terminal.txt) and [Full terminal](full-terminal.txt) include
  the intentionally rejected M33TestTwo fit. Neither batch writes AGES products
  for that failed analysis. `partial_failure` and exit code 1 are expected.

Suggested first comparison:
[Virgo Point Full](full/Mbspect/VirgoGalaxyTestOne_001_logspec.txt),
[Virgo Point Quick](quick/Mbspect/VirgoGalaxyTestOne_001_mbspect.txt).
The Sum examples are TestTwo/TestThree. Average with Hanning smoothing is TestFour.
M33TestOne demonstrates unavailable width warnings without invented width values.

`in=` and `#File:` name the actual FITS input, rather than the old `.mir` alias.
To feed the input file back into real MIRIAD, substitute your MIRIAD dataset for
`in=`. Whitespace, key order, tagged measurements and column precision follow the
original logs. Two historical anomalies are intentionally not reproduced:
`#BPA=0.0` is replaced by `#      Width minimiser:` (Rhys's 7 October guidance),
and TestTwo's stale spectrum comment naming TestOne uses its actual input comment.
Please check these differences with the real AGES parser/upload workflow.

From the outer project directory, rerun both modes into a new directory:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/tools/prepare_ages_examples.py' `
  --output 'FRELLED 6/work/ages-products/my-comparison'
```

Or rerun one mode using the saved batch request:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/viewer/spectrum_worker.py' `
  --request 'FRELLED 6/work/ages-products/examples/request.json' `
  --output 'FRELLED 6/work/ages-products/my-full-run' --save-mode full
```

For one region use a request object without `regions`, plus `--name Object_001`.
All output directories must be new. Existing products are never overwritten.
The native GUI and graphical preview remain M5/M6 work.

[Format contract and validation](../../../docs/SPECTRAL_AGES.md).
'''
    (output/'README.md').write_text(readme, encoding='utf-8')


if __name__ == '__main__':
    main()
