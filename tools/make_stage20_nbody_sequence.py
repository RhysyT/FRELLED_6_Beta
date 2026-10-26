"""Create 10,000 persistent halo particles over 100 text-table frames."""
from regression_paths import input_fits as check_input
import argparse
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
from astropy.io import fits

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('work_paths', REPO/'FRELLED 6/viewer/work_paths.py')
work_paths = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work_paths)


def generate(source, output):
    header = fits.getheader(source)
    dims = np.array([header[f'NAXIS{i}'] for i in (1, 2, 3)], dtype=float)
    rng = np.random.default_rng(20261025)
    direction = rng.normal(size=(10000, 3))
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    radius = rng.random(10000)**.7
    base = direction * radius[:, None]
    size = .6 + .8*rng.random(10000)
    scalar = radius.copy()
    output.mkdir(parents=True, exist_ok=True)
    for frame in range(1, 101):
        angle = 2*np.pi*(frame-1)/100 * (.4 + .6*(1-radius))
        xyz = base.copy()
        xyz[:, 0] = base[:, 0]*np.cos(angle) - base[:, 1]*np.sin(angle)
        xyz[:, 1] = base[:, 0]*np.sin(angle) + base[:, 1]*np.cos(angle)
        xyz = (dims-1)/2 + xyz * (.46*(dims-1))
        assert np.all(xyz >= 0) and np.all(xyz <= dims-1)
        np.savetxt(output/f'halo_{frame:03d}.txt', np.column_stack((xyz, size, scalar)),
                   fmt='%.6f', header='NPARTICLES = 10000\nx y z radius halo_radius')
    info = dict(source=str(source), fits_dimensions_xyz=dims.astype(int).tolist(),
                frames=100, particles_per_frame=10000, seed=20261025,
                columns=['x', 'y', 'z', 'radius', 'halo_radius'])
    (output/'sequence.json').write_text(json.dumps(info, indent=2))
    (output/'README.txt').write_text(
        'Synthetic N-body halo: 10,000 particles in each of 100 frames.\n'
        f'M33 pixel bounds: x=0..{int(dims[0])-1}, y=0..{int(dims[1])-1}, z=0..{int(dims[2])-1}.\n'
        'In Particle display, add a component, select Sequence, then choose halo_001.txt.\n'
        'The timeline becomes 1..100. Space starts/stops playback.\n'
        'The first three columns are zero-based FITS pixel positions. The fourth is the radius in pixels.\n'
        'Rows keep the same particle identity across frames. This is a rotating illustrative halo, not a physical simulation.\n'
        'Colour defaults to Custom. Choose halo_radius for a blue-to-red colour scheme.\n'
        'Use Spectral stretch = 1 for particle-only viewing. With FITS loaded, both share its stretch.\n')
    return info


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--fits', type=Path, default=check_input('M33.fits'))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    print(json.dumps(generate(args.fits, work_paths.directory('Stage20 N-body')/'M33 halo sequence'), indent=2))
