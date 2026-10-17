"""Bounded read-only M33/Virgo input checks. Outputs stay in disposable work."""
from pathlib import Path
import hashlib
import json
import sys
import types
import warnings
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks/fits-operations/real'; OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]; sys.modules['viewer'] = package
from viewer import fits_operations as f
report = {}


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


for relative in ('FRELLED_v5.0.2_reference/M33.fits', 'MiriadReference/AGESVC1_Virgo_h3_p2.fits'):
    path = ROOT.parent/relative; before_hash = sha(path)
    region = dict(name='Validation_001', bounds=[[20, 30, 5], [32, 42, 11]], shape='SPHERE',
                  centre=[26, 36, 8], basis=np.diag([12, 12, 6]).tolist())
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        result = f.make_fits(path, [region], OUT, overwrite=True)
        assert not result['failed'], result
        cubelet = Path(result['completed'][0])
        with fits.open(path, memmap=False) as hdus:
            data = hdus[0].data
            assert np.array_equal(fits.getdata(cubelet), data[5:12, 30:42, 20:32], equal_nan=True)
            original = WCS(hdus[0].header); cropped = WCS(fits.getheader(cubelet))
            sample = np.array([[0., 0., 0.], [11., 11., 6.], [5.3, 2.7, 3.4]])
            assert np.allclose(original.all_pix2world(sample+[20, 30, 5], 0),
                               cropped.all_pix2world(sample, 0), atol=1e-8, rtol=0)
        report[path.stem+'_cubelet_values_and_wcs'] = True
        if path.stem == 'M33':
            target = OUT/'M33_masked.fits'
            f.mask_fits(path, [region], target, overwrite=True)
            masked = fits.getdata(target)
            z, y, x = np.indices(data.shape)
            selected = ((x+.5-26)/6)**2+((y+.5-36)/6)**2+((z-8)/3)**2 <= 1+1e-6
            assert np.isnan(masked[selected]).all()
            assert np.array_equal(masked[~selected], data[~selected], equal_nan=True)
            report['M33_exact_sphere_mask_and_outside_values'] = True
    assert sha(path) == before_hash
    report[path.stem+'_input_hash_unchanged'] = True
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print(f'{len(report)} real FITS checks passed.')
