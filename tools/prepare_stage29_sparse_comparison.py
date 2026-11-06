"""Bounded, read-only NGC2903 direct/median sparse experiment. No runtime policy change."""
import json
from pathlib import Path
import sys
import time
import types
import warnings

import numpy as np
from astropy.io import fits
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
package = types.ModuleType('viewer')
package.__path__ = [str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import sampling, work_paths
from viewer.fits_data import scale_cube
from viewer.cache import identity

OUT = work_paths.directory('Stage29 sparse comparison')
SOURCE = REPO.parent/'User Stuff/FITS Files/NGC2903_CO_21_p2_SN.fits'
settings = dict(low=-5., high=25., log=False)
report = dict(source=str(SOURCE), settings=settings, variants=[],
              median_policy='Finite raw values in contiguous bins centred on retained slice coordinates. Outer bins clipped to cube bounds.',
              display=dict(live_low=1., live_high=5., opacity=.1, scheme='viridis'))
with fits.open(SOURCE, mode='readonly', memmap=True) as hdus:
    cube = hdus[0].data
    shape = list(cube.shape)
    assert len(shape) == 3
    sample = cube[::8, ::8, ::8]
    finite = sample[np.isfinite(sample)]
    report.update(shape=shape, sample_percentiles=np.percentile(finite, [0, 50, 95, 99, 100]).tolist())
    for factor in (4, 8):
        coverage = sampling.indices(shape, factor)
        for method in ('direct', 'median'):
            directory = OUT/f'{method}-{factor}'
            directory.mkdir(exist_ok=True)
            start = time.perf_counter()
            manifest = dict(version=2, success=True, source=str(SOURCE), shape=shape,
                original_shape=shape, hdu=0, settings=settings, indices=coverage,
                encoding=sampling.ENCODING, sparse_factor=factor, projections={})
            stats = {}
            for projection, indices in coverage.items():
                axis = sampling.AXIS[projection]
                boundaries = [0]+[(a+b+1)//2 for a, b in zip(indices, indices[1:])]+[shape[axis]]
                paths = []
                squared = absolute = 0.
                finite_count = direct_bright = median_bright = 0
                for number, index in enumerate(indices):
                    direct = np.take(cube, index, axis=axis)
                    values = direct
                    if method == 'median':
                        selection = [slice(None)]*3
                        selection[axis] = slice(boundaries[number], boundaries[number+1])
                        block = np.asarray(cube[tuple(selection)], dtype=np.float32)
                        block = np.where(np.isfinite(block), block, np.nan)
                        with warnings.catch_warnings():
                            warnings.filterwarnings('ignore', message='All-NaN slice encountered')
                            values = np.nanmedian(block, axis=axis)
                        valid = np.isfinite(direct) & np.isfinite(values)
                        delta = values[valid].astype(np.float64)-direct[valid]
                        squared += float(delta@delta)
                        absolute += float(np.abs(delta).sum())
                        finite_count += int(valid.sum())
                        direct_bright += int(np.count_nonzero(direct > 1))
                        median_bright += int(np.count_nonzero(values > 1))
                    encoded = scale_cube(values[None], **dict(low=settings['low'], high=settings['high'], logarithmic=False))[0]
                    path = directory/f'{projection}_{index:05d}.png'
                    Image.fromarray(np.flipud(encoded).copy()).save(path)
                    paths.append(str(path))
                manifest['projections'][projection] = paths
                if method == 'median':
                    stats[projection] = dict(rms_difference=(squared/finite_count)**.5,
                        mean_absolute_difference=absolute/finite_count,
                        direct_voxels_above_1=direct_bright, median_voxels_above_1=median_bright)
            (directory/'manifest.json').write_text(json.dumps(manifest, indent=2))
            report['variants'].append(dict(method=method, factor=factor,
                manifest=str(directory/'manifest.json'), images=sum(map(len, coverage.values())),
                seconds=time.perf_counter()-start, comparison=stats))
            print(method, factor, 'images', sum(map(len, coverage.values())),
                  'seconds', round(time.perf_counter()-start, 2), flush=True)
report['source_identity'] = identity(SOURCE)
(OUT/'comparison.json').write_text(json.dumps(report, indent=2))
print('COMPARISON:', OUT, flush=True)
