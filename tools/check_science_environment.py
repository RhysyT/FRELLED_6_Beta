"""Small known-answer checks in standalone Python and background Blender.

Not a legacy FRELLED or viewport test. Writes only feasibility/environment.
"""
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import warnings

root = Path(__file__).resolve().parent.parent
out = root / 'feasibility' / 'environment'
os.environ['MPLCONFIGDIR'] = str(out / 'matplotlib-cache')
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy import units as u
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
from spectral_cube import SpectralCube
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import parmap

checks = []
versions = {p: importlib.metadata.version(p) for p in
            ['numpy', 'astropy', 'scipy', 'scikit-image', 'spectral-cube', 'Pillow', 'matplotlib', 'parmap']}
assert versions['numpy'] == '2.3.4', versions
checks.append('Bundled NumPy remains 2.3.4')

with fits.open(root / 'FRELLED_v5.0.2_reference' / 'M33.fits', mode='readonly') as hdus:
    data = hdus[0].data
    assert data.shape == (80, 270, 300)
    assert int(np.count_nonzero(~np.isfinite(data))) == 846080
    with warnings.catch_warnings(record=True) as wcs_warnings:
        wcs = WCS(hdus[0].header)
    pixels = np.array([[150., 135., 15.], [10., 20., 30.]])
    recovered = wcs.all_world2pix(wcs.all_pix2world(pixels, 0), 0)
    np.testing.assert_allclose(recovered, pixels, atol=1e-6)
checks.append('M33 read/shape/nonfinite count and WCS round trip')

impulse = np.zeros((9, 9, 9))
impulse[4, 4, 4] = 1
blur = gaussian_filter(impulse, 1)
np.testing.assert_allclose(blur.sum(), 1, atol=1e-12)
assert np.unravel_index(blur.argmax(), blur.shape) == (4, 4, 4)
checks.append('SciPy Gaussian impulse preserves sum and centre')

z, y, x = np.indices((17, 17, 17))
radius = np.sqrt((x-8)**2 + (y-8)**2 + (z-8)**2).astype(np.float32)
vertices, faces, _, _ = marching_cubes(radius, level=5)
assert len(faces) > 0
np.testing.assert_allclose(vertices.min(axis=0), [3, 3, 3], atol=1e-5)
np.testing.assert_allclose(vertices.max(axis=0), [13, 13, 13], atol=1e-5)
checks.append('scikit-image marching cubes produces expected sphere bounds')

synthetic_wcs = WCS(naxis=3)
synthetic_wcs.wcs.ctype = ['RA---TAN', 'DEC--TAN', 'FREQ']
synthetic_wcs.wcs.cunit = ['deg', 'deg', 'Hz']
synthetic_wcs.wcs.crpix = [1, 1, 1]
synthetic_wcs.wcs.crval = [23, 30, 1.4e9]
synthetic_wcs.wcs.cdelt = [-0.01, 0.01, 1e5]
cube = SpectralCube(data=np.ones((4, 3, 2))*u.K, wcs=synthetic_wcs)
np.testing.assert_allclose(cube.moment0().to_value(u.K*u.Hz), np.full((3, 2), 4e5))
checks.append('spectral-cube constant-cube moment matches four channel widths')

png = out / 'environment-plot.png'
fig, ax = plt.subplots(figsize=(2, 2), dpi=64)
ax.plot([0, 1, 2], [0, 1, 0])
fig.savefig(png)
plt.close(fig)
with Image.open(png) as img:
    assert img.size == (128, 128)
    assert np.asarray(img).std() > 0
checks.append('Matplotlib Agg writes PNG readable with Pillow')
assert parmap.map(abs, [-2, 0, 3], pm_parallel=False) == [2, 0, 3]
checks.append('parmap serial API; multiprocessing is a separate pending test')

try:
    import bpy
except ImportError:
    blender = None
else:
    blender = dict(version=bpy.app.version_string, build_hash=bpy.app.build_hash.decode())
    mesh = bpy.data.meshes.new('EnvironmentCheck')
    mesh.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    assert len(mesh.polygons) == 1
    bpy.data.meshes.remove(mesh)
    checks.append('Blender data API works after scientific imports')

report = dict(python=sys.version, executable=sys.executable, blender=blender,
              versions=versions, passed=checks, wcs_warnings=[str(w.message) for w in wcs_warnings],
              module_paths={m: importlib.import_module(m).__file__ for m in
                            ['numpy', 'astropy', 'scipy', 'skimage', 'spectral_cube', 'PIL', 'matplotlib', 'parmap']},
              limits='No viewport/GPU benchmark, legacy execution, multiprocessing validation or full scientific parity test.')
name = 'checks-blender.json' if blender else 'checks-python.json'
(out / name).write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(dict(report=name, checks=len(checks), versions=versions, blender=blender), indent=2))
