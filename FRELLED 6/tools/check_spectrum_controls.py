"""Independent M6 geometry, coordinates, defaults, publication and failure checks."""
from regression_paths import work as check_work, input_fits as check_input
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import types
from uuid import uuid4
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('spectral-controls')/('science-'+uuid4().hex[:10]); OUT.mkdir(parents=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]; sys.modules['viewer'] = package
from viewer.spectrum_controls import AnalysisAxis, build_request, manual_masks, overlaps, validate
from viewer.spectrum_plot import automatic_y_limits
from viewer.spectrum_science import extract_spectrum
from viewer import spectrum_job

checks = {}
def check(name, value):
    assert value, name
    checks[name] = True
def close(name, actual, expected, atol=1e-5):
    np.testing.assert_allclose(actual, expected, rtol=2e-6, atol=atol, err_msg=name); checks[name] = True
def fails(name, fn):
    try: fn()
    except (ValueError, TypeError): checks[name] = True
    else: raise AssertionError(name)

settings = dict(x_axis='DEFAULT', weighting='point', x_auto=True, symmetric=False,
    x_min=0., x_max=100., x_centre=50., x_half=20., y_auto=True, y_min=-1., y_max=2.,
    mask_auto=True, manual_masks='', exclude_profile=True, margin=50., profile_auto=True,
    profile_min=40., profile_max=60., hanning=0, baseline_enabled=True, baseline_degree=1,
    subtract=True, width=0, position_fit=False, position_tolerance=3., plot_mode='none', comment='')
header = fits.Header(dict(CTYPE1='RA---SIN', CTYPE2='DEC--SIN', CTYPE3='VRAD',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=6., CRPIX2=6., CRPIX3=1.,
    CRVAL1=30., CRVAL2=20., CRVAL3=0., CDELT1=-.01, CDELT2=.01, CDELT3=10000.,
    RESTFRQ=1420405750., BMAJ=.03, BMIN=.03, BUNIT='Jy/beam'))
rng = np.random.default_rng(42)
data = rng.normal(0, .02, (101, 13, 13)).astype(np.float32)
z, y, x = np.indices(data.shape)
data += (np.exp(-.5*((z-50)/4)**2)*np.exp(-.5*(((x-6)/1.4)**2+((y-6)/1.4)**2))).astype(np.float32)
source = OUT/'cube.fits'; fits.writeto(source, data, header)
def region(name, bounds, triangles=None):
    a, b = bounds
    triangles = triangles or [[[a[0], a[1]], [b[0], a[1]], [b[0], b[1]]], [[a[0], a[1]], [b[0], b[1]], [a[0], b[1]]]]
    return dict(id=name, name=name, product_name=name, bounds=bounds, triangles=triangles)
target = region('Target_001', [[3., 2., 43.], [10., 11., 57.]])
other = region('Overlap_002', [[7., 4., 15.], [12., 8., 20.]])
far = region('Far_003', [[11., 11., 70.], [13., 13., 80.]])
identity = source.stat()
snapshot = dict(source=str(source), rest='1420.40575 MHz', convention='VELO',
    settings=settings, targets=[target], all_regions=[target, other, far],
    source_size=identity.st_size, source_mtime_ns=identity.st_mtime_ns, save_mode='quick', plot_directory=str(OUT))
payload, adapter = build_request(snapshot, target)
close('half-pixel spatial offset only', payload['position'], [6., 6.])
check('derived widths odd', payload['widths'] == [7, 9])
close('automatic profile', payload['profile'], [430., 570.])
close('auto velocity range', payload['spectral_range'], [-1500., 2500.])
close('target margin', payload['masks'][-1], [380., 620.], atol=.01)
check('overlap excludes far region', adapter['automatic_mask_regions'] == ['Overlap_002'])
close('other spectral bounds', payload['masks'][0], [150., 200.])
request = {k: v for k, v in payload.items() if k not in ('name', 'plot')}
result = extract_spectrum(request)
check('X auto clipped to cube', result.channels.tolist() == list(range(1, 102)))
check('masks affect baseline samples', not result.baseline_eligible[50] and result.baseline_eligible[30])
check('profile measurements retained', result.measurements['available'] and result.measurements['samples'] > 0)
whole = region('RenamedWholeCube', [[0.,0.,0.], [13.,13.,100.]])
whole['shape'] = 'WHOLE_CUBE'
snap = copy.deepcopy(snapshot); snap['all_regions'].append(whole); snap['targets'].append(whole)
whole_payload, whole_adapter = build_request(snap, target)
check('Whole Cube excluded from automatic mask contributors', whole_adapter['automatic_mask_regions'] == adapter['automatic_mask_regions'])
check('Whole Cube leaves ordinary and profile masks unchanged', whole_payload['masks'] == payload['masks'])
unmasked_result = extract_spectrum({k:v for k,v in whole_payload.items() if k not in ('name','plot')})
close('Whole Cube preserves fitted baseline', unmasked_result.baseline, result.baseline)
ordinary = copy.deepcopy(whole); ordinary['shape'] = 'CUBOID'
snap['all_regions'][-1] = ordinary
check('whole-size ordinary region still contributes a mask', 'RenamedWholeCube' in build_request(snap, target)[1]['automatic_mask_regions'])
check('safe mask parser', manual_masks('[500, 700], [1500, 1723]') == [[500., 700.], [1500., 1723.]])
check('outer-list mask syntax', manual_masks('[[1,2],[3,4]]') == [[1., 2.], [3., 4.]])
for i, bad in enumerate(('__import__("os").getcwd()', '[1,1]', '[3,2]', '[1, float("inf")]', '[1,2,3]', 'True', '[1, NaN]', '[False, True]', '[1,"2"]')):
    fails('reject invalid mask '+str(i), lambda bad=bad: manual_masks(bad))
check('triangle AABB false positive rejected', not overlaps([[[0,0], [4,0], [0,4]]], [3,3], [4,4]))
check('triangle edge intersection', overlaps([[[0,0], [4,0], [0,4]]], [1,1], [2,2]))
check('rectangle inside projected triangle', overlaps([[[-20,-20], [30,-20], [0,30]]], [0,0], [1,1]))
check('boundary overlap', overlaps([[[0,0], [4,0], [0,4]]], [4,0], [5,1]))
for convention in ('DEFAULT', 'FELO', 'VELO', 'RELATIVISTIC', 'FREQ', 'REDSHIFT', 'PIXELS'):
    snap = copy.deepcopy(snapshot); snap['convention'] = convention
    p, a = build_request(snap, target)
    axis = AnalysisAxis(source, dict(rest=snap['rest'], convention=convention))
    close('coordinate roundtrip '+convention, axis.pixels(axis.values([20, 50, 80])), [20,50,80], atol=.008)
    close('profile uses Analysis '+convention, p['profile'], sorted(axis.values([44,58])), atol=.01)
    if convention == 'DEFAULT':
        close('native radio Auto range uses radio velocity', p['spectral_range'], [-1500,2500])
        close('native radio exclusion margin', p['masks'][-1], [380,620], atol=.01)
    r = extract_spectrum({k: v for k, v in p.items() if k not in ('name', 'plot')})
    check('finite extraction '+convention, np.isfinite(r.display).all())
snap = copy.deepcopy(snapshot); snap['settings'].update(mask_auto=False, exclude_profile=False, manual_masks='[10, 20]', width=5, x_auto=False, symmetric=True)
p, a = build_request(snap, target)
check('manual masks additive and independent', p['masks'] == [[10,20]])
check('explicit width both dimensions', p['widths'] == [5,5])
check('symmetric limits centred on region', p['spectral_range'] == [480.,520.])
snap['settings']['exclude_profile'] = True
check('target exclusion independent of auto masks', len(build_request(snap, target)[0]['masks']) == 2)
snap['settings']['width'] = 4; fails('even width rejected', lambda: validate(snap['settings']))
snap['settings']['width'] = 0; snap['settings']['manual_masks'] = '[9,3]'; fails('invalid masks before submit', lambda: validate(snap['settings']))
desc = OUT/'descending.fits'; h = header.copy(); h['CRVAL3'] = 1000000.; h['CDELT3'] = -10000.
fits.writeto(desc, data[::-1], h)
snap = copy.deepcopy(snapshot); snap['source'] = str(desc)
p, _ = build_request(snap, target)
close('descending profile normalized', p['profile'], [430,570])
check('descending X auto sorted', p['spectral_range'][0] < p['spectral_range'][1])
no_rest = OUT/'no-rest.fits'; h = header.copy(); del h['RESTFRQ']; fits.writeto(no_rest, data, h)
snap = copy.deepcopy(snapshot); snap['source'] = str(no_rest)
p, _ = build_request(snap, target)
result = extract_spectrum({k:v for k,v in p.items() if k not in ('name','plot')})
check('missing header rest uses Analysis value', result.metadata['rest_frequency_hz'] == 1420405750. and np.isfinite(result.residual).all())
for values in ([0]*10, [-5]*10, [5]*10, [-10,-9,-8,-9,-10], [-2,-1,0,1,2,100], [np.nan, 2]):
    low, high = automatic_y_limits(values)
    check('finite Y limits '+str(values), np.isfinite([low,high]).all() and low < high and high > np.nanmax(values))
close('minimum with ten percent lower padding', automatic_y_limits([-2,-1,0,1,2,100])[0], -12.2)

def run(snap, label):
    directory = OUT/label; directory.mkdir()
    spectrum_job.write_json(directory/'job-request.json', snap)
    with (directory/'worker.log').open('w') as log:
        result = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_job.py'), '--directory', str(directory)], stdout=log, stderr=subprocess.STDOUT, timeout=60)
    status = spectrum_job.read_status(directory)
    check(label+' worker status', status is not None and status['status'] != 'running')
    return directory, status

snap = copy.deepcopy(snapshot)
bad = region('Outside_004', [[50,50,40], [55,55,60]])
snap['targets'] = [target,bad,other]; snap['all_regions'] = [target,bad,other]
directory, status = run(snap, 'quick-batch')
check('partial failure continues batch', [r['status'] for r in status['regions']] == ['complete','failed','complete'])
check('quick inputs only', len(list(directory.rglob('*_mbspect.txt'))) == 2 and not list(directory.rglob('*_logspec.txt')) and not list(directory.rglob('spectrum.txt')))
check('no unfinished staging', not list(directory.glob('.pending-*')))
check('relocated products exist', all(Path(path).exists() for r in status['regions'] for path in r.get('products', [])))
snap = copy.deepcopy(snapshot); snap['save_mode'] = 'full'; snap['settings']['plot_mode'] = 'png'
directory, status = run(snap, 'full-png')
check('full saves combined spectrum', len(list(directory.rglob('*_logspec.txt'))) == 1)
check('automatic PNG destination', (OUT/'Target_001.png').exists())
check('PNG publication status', status['regions'][0]['plotting']['path'] == str(OUT/'Target_001.png'))
original = (OUT/'Target_001.png').read_bytes()
directory, status = run(snap, 'collision')
check('plot collision rejected', status['regions'][0]['status'] == 'failed')
check('plot collision preserved', (OUT/'Target_001.png').read_bytes() == original)
check('failed publication no success products', not list(directory.rglob('*_mbspect.txt')))
snap = copy.deepcopy(snapshot); snap['source_mtime_ns'] -= 1
_, status = run(snap, 'changed-source')
check('changed source rejected', status['regions'][0]['status'] == 'failed' and 'changed' in status['regions'][0]['error'])

# Cancellation crash recovery proves that only owned, uncommitted links disappear.
directory = OUT/'recovery'; directory.mkdir(); spectrum_job.write_json(directory/'job-request.json', snapshot)
stage = directory/'.pending-0000'; stage.mkdir(); (stage/'plot.png').write_bytes(b'owned')
published = OUT/'pending-plot.png'; os.link(stage/'plot.png', published)
spectrum_job.write_json(stage/'publication.json', dict(filename='plot.png', destination=str(published)))
status = spectrum_job.reconcile(directory, None)
check('cancellation removes unfinished plot and products', not stage.exists() and not published.exists())
check('cancelled regions explicit', status['regions'][0]['status'] == 'cancelled')
stage.mkdir(); (stage/'plot.png').write_bytes(b'ours'); published.write_bytes(b'someone else')
spectrum_job.write_json(stage/'publication.json', dict(filename='plot.png', destination=str(published)))
spectrum_job.cleanup_pending(directory)
check('cleanup preserves unrelated output', published.read_bytes() == b'someone else')

# The ordinary supplied cubes use their own Analysis conventions and headers.
from viewer.coordinates import read_header, header_rest, rest_text
for filename, convention, weighting in [('AGESM33_Smaller.fits', 'FELO', 'point'),
                                         ('NGC2903_CO_21_p2_SN.fits', 'VELO', 'average')]:
    supplied = check_input(filename)
    header, meta, identity = read_header(supplied)
    nz, ny, nx = meta['shape']
    centre = [nx/2, ny/2, nz/2]
    target_real = region('Supplied_001', [[centre[0]-5.5, centre[1]-5.5, centre[2]-nz/10],
                                        [centre[0]+5.5, centre[1]+5.5, centre[2]+nz/10]])
    snap = copy.deepcopy(snapshot)
    snap.update(source=str(supplied), rest=rest_text(header_rest(header)), convention=convention,
                targets=[target_real], all_regions=[target_real])
    snap['settings'].update(weighting=weighting, mask_auto=False)
    p, _ = build_request(snap, target_real)
    result = extract_spectrum({k:v for k,v in p.items() if k not in ('name','plot')})
    check(filename+' integrated request', np.isfinite(result.residual).all() and result.measurements['available'])
spectrum_job.write_json(OUT/'checks.json', checks)
print(json.dumps(dict(passed=len(checks), directory=str(OUT))))
