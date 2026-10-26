"""Independent synthetic M3 checks, run with bundled standalone Python."""
from regression_paths import work as check_work
from dataclasses import asdict, replace
from pathlib import Path
import copy
import json
import subprocess
import sys
import tempfile
import types

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('spectral-measurements/synthetic')
OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import SpectrumRequest, extract_spectrum, request_from_mbspect
from viewer.spectrum_measurements import measure_spectrum, robust_moments
from viewer.spectrum_position import PositionFitError, validate_fit

report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


def close(name, actual, expected, atol=1e-5, rtol=1e-6):
    np.testing.assert_allclose(actual, expected, atol=atol, rtol=rtol, err_msg=name)
    report[name] = True


def fails(name, function, message=None):
    try:
        function()
    except ValueError as exc:
        if message:
            assert message in str(exc), str(exc)
        report[name] = True
        return exc
    raise AssertionError(name)


# Independently known triangular profile, including absorption and reversed axes.
x = np.arange(11, dtype='f4')
y = np.array([0, 0, 0, 1, 2, 3, 2, 1, 0, 0, 0], dtype='f4')
for reverse in (False, True):
    for sign in (1, -1):
        xx, yy = (x[::-1], sign*y[::-1]) if reverse else (x, sign*y)
        m = measure_spectrum(xx, yy, rms=.5)
        label = f'reverse={reverse} sign={sign}'
        close('integral '+label, m['moments']['integral'], sign*9)
        close('centroid '+label, m['moments']['centre'], 5)
        close('dispersion '+label, m['moments']['dispersion'], np.sqrt(4/3))
        close('robust symmetric centre '+label, m['robust_moments']['centre'], 5)
        close('mean SNR '+label, m['mean_snr'], sign*9/11/.5)
        for mode in ('maximised', 'minimised'):
            for fraction, width in [('50', 3.), ('20', 4.8)]:
                close('width '+mode+fraction+label, m['widths'][mode][fraction]['width'], width)
                close('width centre '+mode+fraction+label, m['widths'][mode][fraction]['centre'], 5)

profile = measure_spectrum(x, y, profile=(7, 3), clip=(-1, 1), rms=0.)
check('strict sorted profile endpoints', profile['profile_indices'] == [4, 5, 6])
close('strict intensity clip', profile['moments']['integral'], 7)
check('zero noise gives unavailable SNR', profile['rms'] == 0 and profile['peak_snr'] is None)
check('no noise estimate gives unavailable RMS', measure_spectrum(x, y)['rms'] is None)
check('empty profile explicit', not measure_spectrum(x, y, profile=(20, 30))['available'])
one = measure_spectrum(x, y, profile=(4.5, 5.5))
check('one sample has extrema but no moments', one['maximum']['value'] == 3 and not one['moments']['available'])
check('two samples have no robust result', not measure_spectrum([0, 1], [1, 1])['robust_moments']['available'])
check('zero integral robust unavailable', not measure_spectrum(x, y*0)['robust_moments']['available'])
for a, b in [([0, 1, 2], [3, 0, 0]), ([0, 1, 2], [0, 0, 3])]:
    check('robust edge '+str(b), not measure_spectrum(a, b)['robust_moments']['available'])
flat = measure_spectrum(x, np.ones(11))
check('flat profile widths unavailable', all(not v['available'] for mode in flat['widths'].values() for v in mode.values()))
double = measure_spectrum(np.arange(13), [0, 0, 3, 0, 0, 1, 4, 1, 0, 0, 3, 0, 0])
check('width algorithms distinguish separated peaks', double['widths']['maximised']['50']['width'] > double['widths']['minimised']['50']['width'])
signed = measure_spectrum([-1, 0, 1], [-2, 5, -2])
close('signed negative moment variance', signed['moments']['dispersion'], -2.)
fails('nonfinite spectrum rejected', lambda: measure_spectrum(x, np.full(11, np.nan)))
fails('invalid profile rejected', lambda: measure_spectrum(x, y, profile=(1,)))
fails('invalid clipping rejected', lambda: measure_spectrum(x, y, clip=(0, np.inf)))

# Analytic rotated elliptical source, independent from production callback.
rng = np.random.default_rng(107)
yy, xx = np.indices((23, 25))
target = np.array([12.45, 10.7])
theta = np.deg2rad(27.)
dx, dy = xx-target[0], yy-target[1]
major = -dx*np.sin(theta)+dy*np.cos(theta)
minor = dx*np.cos(theta)+dy*np.sin(theta)
image = np.exp(-4*np.log(2)*((major/4.7)**2+(minor/3.4)**2))
channels = np.arange(1, 49)
line = 2*np.exp(-.5*((channels-25)/3)**2)
cube = (.03+line[:, None, None]*image+rng.normal(0, .003, (48, 23, 25))).astype('f4')
header = fits.Header(dict(CTYPE1='RA---SIN', CTYPE2='DEC--SIN', CTYPE3='VRAD',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=13., CRPIX2=12., CRPIX3=1.,
    CRVAL1=20., CRVAL2=30., CRVAL3=100000., CDELT1=-.01, CDELT2=.01,
    CDELT3=5000., RESTFRQ=1420405750., BUNIT='JY/BEAM', BMAJ=.04, BMIN=.04))


def source(name, data=cube, hdr=header):
    path = OUT/(name+'.fits')
    fits.writeto(path, data, hdr, overwrite=True)
    return str(path)


path = source('known-position')
request = SpectrumRequest(path, position=(12., 11.), widths=(17, 15), convention='channel',
    profile=(15, 35), position_fit=True, baseline_enabled=True, masks=((12, 38),))
result = extract_spectrum(request)
fit = result.position_fit
close('planted position recovered', result.metadata['position_zero_based'], target, atol=.01)
close('planted major FWHM recovered', fit['parameters'][3], 4.7, atol=.03)
close('planted minor FWHM recovered', fit['parameters'][4], 3.4, atol=.03)
close('planted angle recovered', fit['physical']['angle_degrees'], 27., atol=.5)
check('positive covariance uncertainties', np.all(np.asarray(fit['uncertainties']) > 0))
check('profile channel limits follow legacy integer rule', fit['profile_channels'] == [15, 35])
close('map is raw unsmoothed channel sum', result.position_map, np.sum(cube[14:35, 4:19, 4:21], axis=0))
close('map physical amplitude uses native increment', fit['physical']['peak'], fit['parameters'][0]*5, atol=1e-4)
close('map physical FWHM units', fit['physical']['major_fwhm_arcsec'], fit['parameters'][3]*36, atol=1e-4)
close('radial displacement original pixel coordinates', fit['displacement_pixels'], np.linalg.norm(np.array(result.metadata['position_zero_based'])-request.position))
no_fit = extract_spectrum(replace(request, position_fit=False))
check('Point weights change after fit', not np.allclose(no_fit.spatial_weights, result.spatial_weights))
check('original spatial footprint preserved', result.metadata['spatial_bounds_zero_based'] == no_fit.metadata['spatial_bounds_zero_based'])
for mode in ('sum', 'average'):
    a = extract_spectrum(replace(request, weighting=mode))
    b = extract_spectrum(replace(request, weighting=mode, position_fit=False))
    close(mode+' fit leaves spectrum unchanged', a.residual, b.residual, atol=0, rtol=0)
display = extract_spectrum(replace(request, subtract_for_display=False))
check('display baseline toggle leaves measurements unchanged', result.measurements == display.measurements)
check('display baseline toggle changes plotted values', not np.array_equal(result.display, display.display))
changed = extract_spectrum(replace(request, masks=(), baseline_enabled=False, hanning=3))
close('smoothing baseline and masks do not enter position map', changed.position_map, result.position_map, atol=0, rtol=0)
check('disabled measurements explicit', not extract_spectrum(replace(request, measure=False)).measurements['available'])
for convention in ('default', 'optical', 'radio', 'frequency'):
    native = extract_spectrum(replace(request, convention=convention, profile=None))
    check('measurement units '+convention, native.measurements['coordinate_unit'] == native.metadata['coordinate_unit'])
    close('position independent of output convention '+convention, native.metadata['position_zero_based'], target, atol=.01)

permuted = WCS(header).sub([3, 1, 2]).to_header()
permuted['BMAJ'] = permuted['BMIN'] = .04
permuted['BUNIT'] = 'JY/BEAM'
other_order = extract_spectrum(replace(request, source=source('spectral-first', cube.transpose(1, 2, 0), permuted)))
close('spectral first fitted position', other_order.metadata['position_zero_based'], result.metadata['position_zero_based'], atol=0, rtol=0)
close('spectral first positional uncertainties', other_order.position_fit['physical']['positional_errors_arcsec'], fit['physical']['positional_errors_arcsec'], atol=0, rtol=0)
singleton = extract_spectrum(replace(request, source=source('singleton', cube[None, ...])))
close('singleton axis fitted position', singleton.metadata['position_zero_based'], result.metadata['position_zero_based'], atol=0, rtol=0)
pc_header = header.copy(); pc_header['PC3_3'] = 2.
scaled = extract_spectrum(replace(request, source=source('spectral-scale', hdr=pc_header)))
close('spectral PC scale enters physical map amplitude', scaled.position_fit['physical']['peak'], 2*fit['physical']['peak'], atol=1e-4)
rotated = header.copy(); rotated['PC1_2'] = .1; rotated['PC2_1'] = -.1
fails('rotated position fit explicitly rejected', lambda: extract_spectrum(replace(request, source=source('rotated', hdr=rotated))), 'unrotated')

fails('tight tolerance rejects actual fit', lambda: extract_spectrum(replace(request, position_tolerance=.1)), 'radial tolerance')
fails('nonconvergence rejects actual fit', lambda: extract_spectrum(replace(request, position_max_evaluations=1)), 'Non-convergence')
fails('too small area rejected', lambda: extract_spectrum(replace(request, widths=(1, 3))), 'too small')
fails('profile beyond spectral range rejected', lambda: extract_spectrum(replace(request, spectral_range=(20, 40))), 'beyond')
for tolerance in (-1, np.nan, np.inf):
    fails('invalid tolerance '+str(tolerance), lambda: extract_spectrum(replace(request, position_tolerance=tolerance)))
constant = source('constant', np.ones_like(cube))
fails('degenerate constant map rejected', lambda: extract_spectrum(replace(request, source=constant)), 'constant')
empty = source('empty', np.full_like(cube, np.nan))
fails('empty map rejected', lambda: extract_spectrum(replace(request, source=empty)), 'No valid')
weak = source('weak-noise', rng.normal(0, .003, cube.shape).astype('f4'))
fails('noise-only source rejected', lambda: extract_spectrum(replace(request, source=weak)))
flagged = cube.copy(); flagged[:, 5, 5] = np.nan; flagged[20, 10, 12] = np.nan
flag_result = extract_spectrum(replace(request, source=source('flagged', flagged)))
check('fully flagged map pixel becomes zero', flag_result.position_map[1, 1] == 0)
close('flagged map still recovers position', flag_result.metadata['position_zero_based'], target, atol=.06)
edge = extract_spectrum(replace(request, widths=(27, 25)))
check('clipped footprint fit accepted', edge.position_fit['accepted'])
check('clipped footprint reported', any('clipped' in s for s in edge.metadata['warnings']))

# Guard cases independent of whether a solver happens to explore that branch.
base = dict(parameters=[2, 5, 5, 4, 3, 20, .1], uncertainties=[.1]*7,
    initial_position_zero_based=[5., 5.], attempted_position_zero_based=[5.1, 5.2], solver_status=1)
for name, updates, message in [
    ('outside area', dict(attempted_position_zero_based=[12, 5]), 'outside'),
    ('radial not rectangular guard', dict(attempted_position_zero_based=[7.2, 7.2]), 'radial'),
    ('nonfinite position', dict(attempted_position_zero_based=[np.nan, 5]), 'Non-finite'),
    ('nonfinite parameters', dict(parameters=[np.nan]*7), 'Non-finite'),
    ('invalid covariance', dict(uncertainties=[np.nan]*7), 'uncertainties'),
    ('negative covariance error', dict(uncertainties=[-.1]*7), 'uncertainties'),
    ('zero uncertainty', dict(uncertainties=[0.]*7), 'uncertainties'),
    ('large positional error', dict(uncertainties=[.1, 1.1, .1, .1, .1, .1, .1]), 'one pixel'),
    ('orthogonal solver stop not success', dict(solver_status=4), 'Non-convergence')]:
    attempted = copy.deepcopy(base); attempted.update(updates)
    error = fails(name, lambda: validate_fit(attempted, np.zeros(2), np.full(2, 10), 3), message)
    check('failure diagnostic JSON '+name, bool(json.dumps(error.diagnostics, allow_nan=False)))
boundary = copy.deepcopy(base); boundary['attempted_position_zero_based'] = [8., 5.]
validate_fit(boundary, np.zeros(2), np.full(2, 10), 3)
check('three pixel tolerance inclusive', boundary['accepted'])

legacy = request_from_mbspect(path, dict(options='posfit,measure', profile='15,35', clip='2'))
check('legacy options mapped', legacy.position_fit and legacy.measure and legacy.clip == (-2., 2.))
check('legacy default does not measure', not request_from_mbspect(path, {}) .measure)

# True worker process: failed region must not produce success-shaped spectrum,
# and the following region must still complete.
work = Path(tempfile.mkdtemp(prefix='batch-', dir=OUT))
payload = dict(regions=[dict(name='Rejected', **asdict(replace(request, source=constant))),
                       dict(name='Accepted', **asdict(request))])
(work/'request.json').write_text(json.dumps(payload))
process = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'),
    '--request', str(work/'request.json'), '--output', str(work/'result')], capture_output=True, text=True)
status = json.loads((work/'result/status.json').read_text())
check('batch failure returns nonzero', process.returncode == 1)
check('batch continues after rejected region', [s['status'] for s in status['regions']] == ['failed', 'complete'])
check('rejected region has no spectrum', not (work/'result/region-0001/spectrum.txt').exists())
check('rejected region records fit diagnostics', 'position_fit' in status['regions'][0])
check('accepted region writes measurements', (work/'result/region-0002/measurements.json').exists())
saved = json.loads((work/'result/region-0002/measurements.json').read_text())
check('saved measurements round trip', saved['measurements'] == result.measurements)
with np.load(work/'result/region-0002/diagnostics.npz') as saved_arrays:
    close('saved moment map round trip', saved_arrays['position_map'], result.position_map, atol=0, rtol=0)

(OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
print(f'{len(report)} standalone M3 checks passed.')
