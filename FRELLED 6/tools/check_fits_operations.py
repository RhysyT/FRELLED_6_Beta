"""Standalone, independently expected FITS export and coordinate checks."""
from regression_paths import work as check_work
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
OUT = check_work('viewer-checks/fits-operations/science')
OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer import fits_operations as f

report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


def fails(name, function):
    try:
        function()
    except (ValueError, FileExistsError):
        report[name] = True
    else:
        raise AssertionError(name)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record(name='Target_001', shape='CUBOID', centre=(3, 3, 2), basis=None):
    basis = np.diag([4., 4., 4.]) if basis is None else np.asarray(basis)
    return dict(name=name, shape=shape, centre=list(centre), basis=basis.tolist(),
                bounds=[(np.asarray(centre)-np.abs(basis).sum(1)/2).tolist(),
                        (np.asarray(centre)+np.abs(basis).sum(1)/2).tolist()])


data = np.arange(5*6*7, dtype=np.float32).reshape(5, 6, 7)
data[0, 0, 0] = np.nan
header = fits.Header({'CTYPE1': 'RA---SIN', 'CTYPE2': 'DEC--SIN', 'CTYPE3': 'FELO-HEL',
    'CUNIT1': 'deg', 'CUNIT2': 'deg', 'CUNIT3': 'm/s', 'CRPIX1': 4.2, 'CRPIX2': 3.1,
    'CRPIX3': 2.3, 'CRVAL1': 359.99, 'CRVAL2': 30., 'CRVAL3': 12345.,
    'CDELT1': -.01, 'CDELT2': .015, 'CDELT3': -5000., 'RESTFREQ': 1420405750.,
    'BUNIT': 'Jy/beam', 'BMAJ': .06, 'BMIN': .05, 'OBSERVER': 'Preserve me',
    'PC1_1': .8, 'PC1_2': -.6, 'PC2_1': .6, 'PC2_2': .8})
for key in ('CTYPE1', 'CTYPE2', 'CTYPE3', 'CRPIX1', 'CRPIX2', 'CRPIX3',
            'CRVAL1', 'CRVAL2', 'CRVAL3', 'CDELT1', 'CDELT2', 'CDELT3'):
    header[key+'A'] = header[key]
header['RESTFRQA'] = header['RESTFREQ']
source = OUT/'source.fits'
extra = fits.BinTableHDU.from_columns([fits.Column(name='ID', format='J', array=[5, 9])], name='CATALOGUE')
fits.HDUList([fits.PrimaryHDU(data, header), extra]).writeto(source, overwrite=True)
original_hash = digest(source)
z, y, x = np.indices(data.shape)
points = np.column_stack((x.ravel()+.5, y.ravel()+.5, z.ravel()))

for shape in ('CUBOID', 'SPHERE', 'CYLINDER', 'CONE'):
    reg = record(shape=shape)
    dx, dy, dz = x+.5-3, y+.5-3, z-2
    if shape == 'CUBOID':
        expected = (abs(dx) <= 2) & (abs(dy) <= 2) & (abs(dz) <= 2)
    elif shape == 'SPHERE':
        expected = dx*dx+dy*dy+dz*dz <= 4
    elif shape == 'CYLINDER':
        expected = (dx*dx+dy*dy <= 4) & (abs(dz) <= 2)
    else:
        expected = (dx*dx+dy*dy <= ((2-dz)/2)**2) & (abs(dz) <= 2)
    target = OUT/(shape+'.fits')
    f.mask_fits(source, [reg], target, overwrite=True)
    result = fits.getdata(target)
    check(shape+'_interior', np.array_equal(np.isnan(result), expected | np.isnan(data)))
    check(shape+'_outside_unchanged', np.array_equal(result[~expected], data[~expected], equal_nan=True))
    with fits.open(target, checksum=True) as hdus:
        check(shape+'_metadata', hdus[0].header['OBSERVER'] == 'Preserve me' and
              hdus[0].header['BUNIT'] == 'Jy/beam' and len(hdus) == 2 and
              np.array_equal(hdus[1].data['ID'], [5, 9]) and 'HISTORY' in hdus[0].header)
        check(shape+'_checksum', hdus[0].verify_checksum() == 1 and hdus[1].verify_checksum() == 1)

angle = np.pi/4
rotation = np.array([[np.cos(angle), -np.sin(angle), 0], [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
basis = rotation @ np.diag([5, 2, 3])
reg = record(shape='SPHERE', basis=basis)
expected = (((points[:, 0]-3)*np.cos(angle)+(points[:, 1]-3)*np.sin(angle)) / 2.5)**2
expected += ((-(points[:, 0]-3)*np.sin(angle)+(points[:, 1]-3)*np.cos(angle)) / 1.)**2
expected += ((points[:, 2]-2)/1.5)**2
check('rotated_ellipsoid', np.array_equal(f.contains(f.prepare_region(reg), points), expected <= 1+1e-6))
first, second = record(centre=(1, 1, 0)), record(name='Second_002', centre=(5, 4, 3))
target = OUT/'union.fits'
f.mask_fits(source, [first, second], target, overwrite=True)
expected = (((abs(x+.5-1) <= 2) & (abs(y+.5-1) <= 2) & (abs(z) <= 2)) |
            ((abs(x+.5-5) <= 2) & (abs(y+.5-4) <= 2) & (abs(z-3) <= 2)))
check('union_and_clipped_edges', np.array_equal(np.isnan(fits.getdata(target)), expected | np.isnan(data)))

# Tetrahedron, with outward triangles. Independent inside condition x+y+z <= 3.
mesh = dict(name='Mesh_001', shape='MESH', vertices=[[0, 0, 0], [3, 0, 0], [0, 3, 0], [0, 0, 3]],
            triangles=[[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
check('closed_mesh_interior_and_boundary', np.array_equal(f.contains(f.prepare_region(mesh), points), points.sum(1) <= 3+1e-6))
fails('open_mesh_rejected', lambda: f.prepare_region(dict(mesh, triangles=mesh['triangles'][:-1])))
crossing = dict(mesh, vertices=mesh['vertices']+(np.array(mesh['vertices'])+.5).tolist(),
                triangles=mesh['triangles']+(np.array(mesh['triangles'])+4).tolist())
fails('crossing_closed_mesh_rejected', lambda: f.prepare_region(crossing))
fails('singular_primitive_rejected', lambda: f.prepare_region(record(basis=np.zeros((3, 3)))))
fails('empty_selection', lambda: f.mask_fits(source, [], OUT/'empty.fits'))
fails('outside_region', lambda: f.mask_fits(source, [record(centre=(200, 200, 200))], OUT/'outside.fits'))
fails('source_overwrite', lambda: f.mask_fits(source, [first], source, overwrite=True))
fails('existing_output', lambda: f.mask_fits(source, [first], target))
fails('invalid_region_filename', lambda: f.cubelet_paths(source, [dict(name='../escape')], OUT))
fails('case_insensitive_collision', lambda: f.make_fits(source, [first, dict(first, name='target_001')], OUT, True))

reg = dict(name='Crop_001', bounds=[[1, 1, 1], [5, 4, 3]])
result = f.make_fits(source, [reg], OUT, overwrite=True)
check('cubelet_completed', len(result['completed']) == 1 and not result['failed'])
target = Path(result['completed'][0])
check('cubelet_pixels', np.array_equal(fits.getdata(target), data[1:4, 1:4, 1:5], equal_nan=True))
with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    for suffix in (' ', 'A'):
        original = WCS(fits.getheader(source), key=suffix)
        cropped = WCS(fits.getheader(target), key=suffix)
        sample = np.array([[0., 0., 0.], [3., 2., 2.], [1.2, .7, 1.4]])
        check('cubelet_wcs_'+suffix.strip(), np.allclose(original.all_pix2world(sample+1, 0),
               cropped.all_pix2world(sample, 0), rtol=0, atol=1e-8))

for label, input_data, scale in [
    ('int16', np.arange(210, dtype=np.int16).reshape(data.shape), False),
    ('uint16', (np.arange(210)+40000).astype(np.uint16).reshape(data.shape), False),
    ('scaled', np.arange(210, dtype=np.float32).reshape(data.shape)/2+10, True),
]:
    path = OUT/(label+'.fits')
    hdu = fits.PrimaryHDU(input_data)
    if scale:
        hdu.scale('int16', bscale=.5, bzero=10)
    hdu.writeto(path, overwrite=True)
    before = fits.getdata(path).copy()
    masked = OUT/(label+'_masked.fits')
    f.mask_fits(path, [first], masked, overwrite=True)
    result_data = fits.getdata(masked)
    selected = (abs(x+.5-1) <= 2) & (abs(y+.5-1) <= 2) & (z <= 2)
    check(label+'_mask_preserves_physical_values', np.array_equal(result_data[~selected], before[~selected]))
    result = f.make_fits(path, [reg], OUT, overwrite=True)
    check(label+'_cubelet_preserves_physical_values', not result['failed'] and
          np.array_equal(fits.getdata(result['completed'][0]), before[1:4, 1:4, 1:5]))

# Non-primary selected image and an extra singleton FITS axis are retained.
four = OUT/'four.fits'
four_header = header.copy(); four_header['CTYPE4'] = 'STOKES'; four_header['CRPIX4'] = 1.
four_header['CRVAL4'] = 1.; four_header['CDELT4'] = 1.
fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(data[None], four_header, name='SCI'), extra.copy()]).writeto(four, overwrite=True)
result = f.make_fits(four, [reg], OUT, overwrite=True)
with fits.open(result['completed'][0]) as hdus:
    check('singleton_hdu_structure', len(hdus) == 3 and hdus[0].data is None and hdus[1].data.shape == (1, 3, 3, 4))
    check('singleton_reference_pixel', hdus[1].header['CRPIX4'] == 1)

compressed = OUT/'compressed.fits'
fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(data, header, compression_type='GZIP_1', quantize_level=0)]).writeto(compressed, overwrite=True)
f.mask_fits(compressed, [first], OUT/'compressed_masked.fits', overwrite=True)
selected = (abs(x+.5-1) <= 2) & (abs(y+.5-1) <= 2) & (z <= 2)
check('compressed_mask_outside_unchanged', np.array_equal(fits.getdata(OUT/'compressed_masked.fits', 1)[~selected], data[~selected], equal_nan=True))

random_cube = np.random.default_rng(1729).normal(size=data.shape).astype(np.float32)
quantized = OUT/'quantized.fits'
fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(random_cube)]).writeto(quantized, overwrite=True)
before = fits.getdata(quantized, 1).copy()
f.mask_fits(quantized, [first], OUT/'quantized_masked.fits', overwrite=True)
check('quantized_input_not_requantized', np.array_equal(fits.getdata(OUT/'quantized_masked.fits', 1)[~selected], before[~selected]))
result = f.make_fits(quantized, [reg], OUT, overwrite=True)
check('quantized_cubelet_not_requantized', np.array_equal(fits.getdata(result['completed'][0], 1), before[1:4, 1:4, 1:5]))

large_int = OUT/'large-int.fits'
fits.writeto(large_int, np.full(data.shape, 2**60+1, dtype=np.int64), overwrite=True)
fails('inexact_int64_mask_rejected', lambda: f.mask_fits(large_int, [first], OUT/'large-int-masked.fits'))
link = OUT/'source-hardlink.fits'
link.unlink(missing_ok=True)
import os
os.link(source, link)
fails('hardlinked_source_rejected', lambda: f.mask_fits(source, [first], link, overwrite=True))

# All geometry is preflighted before the first cubelet is committed.
bad_batch = [dict(reg, name='Preflight_001'), dict(reg, name='Outside_002', bounds=[[90, 90, 90], [99, 99, 99]])]
fails('batch_geometry_preflight', lambda: f.make_fits(source, bad_batch, OUT, overwrite=True))
check('invalid_batch_writes_nothing', not (OUT/'source_Preflight_001.fits').exists())
for key, value in [('CTYPE3', 'FREQ-TAB'), ('CPDIS1', 'LOOKUP')]:
    special = header.copy(); special[key] = value
    fails(key+'_unsupported_wcs_rejected', lambda: f.crop_header(special, (slice(1, 4),)*3))

from unittest.mock import patch
preserved = digest(target)
with patch.object(f.os, 'replace', side_effect=OSError('Injected write failure')):
    try:
        f.mask_fits(source, [first], target, overwrite=True)
    except OSError:
        report['failed_commit_reported'] = True
    else:
        raise AssertionError('Expected failed commit')
check('failed_commit_preserves_old_output', digest(target) == preserved)
batch = [dict(reg, name='Partial_001'), dict(reg, name='Partial_002')]
original_write = f.write_atomic
def fail_first(hdus, path, source, overwrite=False):
    if 'Partial_001' in path.name:
        raise OSError('Injected disk failure')
    return original_write(hdus, path, source, overwrite)
with patch.object(f, 'write_atomic', side_effect=fail_first):
    partial = f.make_fits(source, batch, OUT, overwrite=True)
check('partial_batch_reports_both_outcomes', len(partial['completed']) == 1 and len(partial['failed']) == 1 and
      partial['failed'][0]['region'] == 'Partial_001')

check('source_hash_unchanged', digest(source) == original_hash)
check('no_temporary_files', not list(OUT.glob('*.tmp')))
(OUT/'checks.json').write_text(json.dumps(report, indent=2))
print(f'{len(report)} FITS science checks passed.')
