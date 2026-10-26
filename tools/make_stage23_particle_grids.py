"""Make static, zero-based M33 channel grids for particle/FITS depth review."""
import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
from astropy.io import fits
from regression_paths import input_fits

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('work_paths', REPO/'FRELLED 6/viewer/work_paths.py')
work_paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work_paths)


def generate(source, output):
    header = fits.getheader(source)
    nx, ny, nz = (int(header[f'NAXIS{i}']) for i in (1, 2, 3))
    assert nz > 65, 'Channels 10, 25, 50 and 65 must exist'
    output.mkdir(parents=True, exist_ok=True)
    records = []
    for channel in (10, 25, 50, 65):
        for stride in (1, 3):
            xx, yy = np.meshgrid(np.arange(0, nx, stride), np.arange(0, ny, stride))
            rows = np.column_stack((xx.ravel(), yy.ravel(), np.full(xx.size, channel)))
            path = output/f'channel{channel:02d}_step{stride}_001.txt'
            np.savetxt(path, rows, fmt='%d', header=f'NPARTICLES = {len(rows)}\nx y z')
            reread = np.loadtxt(path)
            assert np.array_equal(rows, reread)
            assert np.unique(rows[:, :2], axis=0).shape[0] == len(rows)
            assert np.all(rows >= 0) and np.all(rows < (nx, ny, nz))
            records.append(dict(file=path.name, channel=channel, stride=stride, particles=len(rows)))
    info = dict(source=str(source), dimensions_xyz=[nx, ny, nz], frame=1,
                coordinates='zero-based FITS x y z, z is the requested channel', files=records)
    (output/'grids.json').write_text(json.dumps(info, indent=2)+'\n')
    (output/'README.txt').write_text(
        'Stage 23: static M33 particle grids\n'
        'Columns: x y z, in zero-based FITS pixels. Channel means z directly.\n'
        'step1: every spatial pixel. step3: x and y = 0, 3, 6, ... .\n'
        'Each file contains one frame, with the _001 suffix fixing its frame to 1.\n'
        'In "Particle display", add a component, keep "Single", and choose a file.\n'
        'Use "Size column" = "Custom" and start with Size = 0.45, Opacity = 1.\n'
        'Switch between "GPU" and "Native" for the same file.\n'
        'Load M33 with "Auto import", then enable logarithmic opacity.\n'
        'View from both ends of the spectral axis and rotate to inspect depth.\n')
    return info


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fits', type=Path, default=input_fits('M33.fits'))
    args = parser.parse_args()
    print(json.dumps(generate(args.fits.resolve(), work_paths.directory('Stage23 FITS particles')/'Grids'), indent=2))
