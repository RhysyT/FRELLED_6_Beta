"""Independent synthetic M2 checks. Run with bundled standalone Python."""
from regression_paths import work as check_work
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import types
import warnings

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('spectral-extraction/synthetic')
OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import SpectrumRequest, SpectralAxis, extract_spectrum, request_from_mbspect
from viewer.spectrum_baseline import baseline_settings, fit_baseline, hanning, hanning_coefficients, wpfit

report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


def close(name, actual, expected, rtol=2e-6, atol=2e-7):
    np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol, err_msg=name)
    report[name] = True


def fails(name, function, message=None):
    try:
        function()
    except (ValueError, TypeError) as exc:
        if message:
            assert message in str(exc), str(exc)
        report[name] = True
    else:
        raise AssertionError(name)


header = fits.Header(dict(CTYPE1='RA---SIN', CTYPE2='DEC--SIN', CTYPE3='VRAD',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=6., CRPIX2=5., CRPIX3=1.,
    CRVAL1=20., CRVAL2=30., CRVAL3=100000., CDELT1=-.01, CDELT2=.015,
    CDELT3=5000., RESTFRQ=1420405750., BUNIT='JY/BEAM', BMAJ=.06, BMIN=.06))
n = 64
y, x = np.indices((9, 11))
position = (5.2, 4.1)
beam = np.exp(-4*np.log(2)*(((x-position[0])*.01)**2+((y-position[1])*.015)**2)/.06**2)
amplitude = 1+.05*np.arange(n)
cube = amplitude[:, None, None]*beam


def source(name, data=cube, hdr=header, extension=False):
    path = OUT/(name+'.fits')
    if extension:
        fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(data.astype('f4'), hdr)]).writeto(path, overwrite=True)
    else:
        fits.writeto(path, data, hdr, overwrite=True)
    return str(path)


path = source('gaussian')
request = SpectrumRequest(path, position=position, widths=(9, 7), convention='channel')
point = extract_spectrum(request)
close('point recovers planted unresolved flux', point.extracted, amplitude)
check('point is not conventional weighted mean', not np.allclose(point.extracted,
      point.numerator/point.spatial_weights.sum()))
check('one based channel coordinates', np.array_equal(point.coordinates, np.arange(1, n+1)))
check('point Jy units', point.metadata['intensity_unit'] == 'Jy')
close('sequential beam denominator', point.weights, np.sum(beam[1:8, 1:10]**2))
close('beam oversampling', point.metadata['beam_oversampling'], .06**2/(.01*.015)*np.pi/(4*np.log(2)))

for unit in ('JY/BEAM', 'JY/PIXEL', 'Data Value', 'Jy/beam'):
    h = header.copy(); h['BUNIT'] = unit
    file = source(unit.replace('/', '_').replace(' ', '_'), hdr=h)
    for mode in ('point', 'sum', 'average'):
        result = extract_spectrum(replace(request, source=file, weighting=mode))
        expected = amplitude if mode == 'point' else cube[:, 1:8, 1:10].sum((1, 2))
        if mode == 'average':
            expected /= 63
        elif mode == 'sum' and unit.upper() == 'JY/BEAM':
            expected /= .06**2/(.01*.015)*np.pi/(4*np.log(2))
        close(f'{mode} normalization {unit}', result.extracted, expected)

# A missing pixel is omitted from numerator and denominator. Smoothing only
# the numerator must differ from smoothing an already normalized spectrum.
flagged = np.full((7, 3, 3), 2., dtype='f4')
flagged[3, 0, :2] = np.nan
flagged[2, 0, 0] = np.inf
file = source('flags', flagged)
frequest = SpectrumRequest(file, position=(1, 1), widths=(3, 3), weighting='average', hanning=3)
result = extract_spectrum(frequest)
count = np.isfinite(flagged).sum((1, 2))
expected = np.convolve(np.pad(count*2., 1, mode='edge'), [.25, .5, .25], 'valid')/count
close('Hanning before varying channel normalization', result.extracted, expected)
check('flags counted per channel', np.array_equal(result.valid_counts, count))
check('Hanning does not smooth denominator', np.array_equal(result.weights, count))
flagged[4] = np.nan
empty_file = source('empty-channel', flagged)
for mode in ('point', 'average', 'sum'):
    fails('zero weight rejected '+mode, lambda: extract_spectrum(replace(frequest, source=empty_file, weighting=mode)), 'zero spatial weight')

close('Hanning repeated endpoints', hanning(np.array([0, 4, 0, 8, 0]), hanning_coefficients(3)), [1, 2, 3, 4, 2])
close('five binomial coefficients', hanning_coefficients(5), [1/16, 4/16, 6/16, 4/16, 1/16])
for length in range(16):
    coefficients = hanning_coefficients(length)
    check('Hanning length '+str(length), len(coefficients) == (1 if length <= 2 else length+(length % 2 == 0)))
    close('Hanning constant '+str(length), hanning(np.ones(17), coefficients), np.ones(17))
fails('Hanning unsupported length', lambda: hanning_coefficients(16))
fails('Hanning insufficient channels', lambda: hanning(np.ones(2), hanning_coefficients(5)))

# Independent Doppler equations, not a second call to the production converter.
c = 299792.458
radio = 100+5*np.arange(n)
frequency = header['RESTFRQ']*(1-radio/c)
expected_axes = {'default': radio, 'radio': radio, 'optical': c*(header['RESTFRQ']/frequency-1),
                 'frequency': frequency/1e6,
                 'VELO': c*(header['RESTFRQ']**2-frequency**2)/(header['RESTFRQ']**2+frequency**2)}
for convention, expected in expected_axes.items():
    result = extract_spectrum(replace(request, convention=convention))
    close('spectral convention '+convention, result.coordinates, expected, rtol=2e-7, atol=2e-5)
h = header.copy(); h['CTYPE3'] = 'VELO-HEL'
file = source('legacy-radio', hdr=h)
close('legacy VELO input radio interpretation', extract_spectrum(replace(request, source=file, convention='radio')).coordinates, radio)
close('legacy VELO default task convention', extract_spectrum(replace(request, source=file, convention='default')).coordinates,
      expected_axes['VELO'], rtol=2e-7, atol=2e-5)
for sign in (1, -1):
    h = header.copy(); h['CDELT3'] = sign*5000.
    w = WCS(h)
    axis = SpectralAxis(w, 'radio')
    values = 100+sign*5*np.arange(n)
    close('spectral WCS forward '+str(sign), axis.values(np.arange(1, n+1)), values)
    close('spectral WCS inverse '+str(sign), axis.pixels(values), np.arange(1, n+1), atol=1e-6)
    limits = (100+sign*5*2.25, 100+sign*5*10.25)
    check('world range truncation '+str(sign), axis.selection(limits, n) == (4, 11))
    check('world range reversed '+str(sign), axis.selection(limits[::-1], n) == (4, 11))
axis = SpectralAxis(WCS(header), 'channel')
check('channel range fractional truncation', axis.selection((3.9, 10.8), n) == (3, 10))
check('channel range reverse', axis.selection((10.8, 3.9), n) == (3, 10))
check('range clipping', axis.selection((-5, 1000), n) == (1, n))
check('zero zero means whole range', axis.selection((0, 0), n) == (1, n))
fails('range outside image', lambda: axis.selection((100, 200), n))
fails('invalid equal limits', lambda: axis.selection((5, 5), n))
selected = extract_spectrum(replace(request, spectral_range=(4, 8), hanning=3))
close('smoothing endpoints after channel selection', selected.extracted,
      np.convolve(np.pad(amplitude[3:8], 1, mode='edge'), [.25, .5, .25], 'valid'))

# Recover known baselines while masking a source and rejecting extra spikes.
# A separate double-precision least-squares solver supplies expected fits and
# clip membership, without the production recurrence or polynomial evaluator.
random = np.random.default_rng(4721)
bx = np.linspace(-1, 1, 101, dtype='f4')
for degree in (0, 1, 2, 3):
    true = np.polynomial.polynomial.polyval(bx, [2, .3, -.7, .1][:degree+1])
    by = (true+random.normal(0, .025, len(bx))).astype('f4')
    by[45:56] += 2
    by[[8, 80]] += 1
    masks = [(-.12, .12)]
    fit = fit_baseline(bx, by, degree, masks)
    keep = ~((bx > np.float32(-.12)) & (bx < np.float32(.12)))
    for i in range(5):
        used = keep.copy()
        a = np.polynomial.polynomial.polyfit(bx[used].astype(float), by[used].astype(float), degree)
        baseline = np.polynomial.polynomial.polyval(bx.astype(float), a)
        rms = np.sqrt(np.sum((by[used]-baseline[used])**2)/(used.sum()-degree-1))
        keep &= np.abs(by-baseline) <= 2*rms
        check(f'clip membership degree {degree} pass {i+1}', np.array_equal(fit['passes'][i]['retained'], keep))
    close('baseline versus independent least squares '+str(degree), fit['baseline'], baseline)
    close('baseline RMS '+str(degree), fit['rms'], rms)
    close('recover planted baseline '+str(degree), fit['baseline'], true, rtol=0, atol=.04)
    check('fifth fit membership '+str(degree), np.array_equal(fit['fit_used'], used))
    close('baseline residual '+str(degree), fit['residual'], by-fit['baseline'], atol=0)

fit = fit_baseline(np.arange(9), np.full(9, 4.), 0, [(2, 6)])
check('strict mask endpoints', np.array_equal(fit['eligible'], [1, 1, 1, 0, 0, 0, 1, 1, 1]))
check('exact zero RMS constant', fit['rms'] == 0 and np.all(fit['baseline'] == 4))
fails('baseline insufficient samples', lambda: fit_baseline([1, 2], [1, 2], 1))
fails('baseline masks remove samples', lambda: fit_baseline(np.arange(9), np.ones(9), 0, [(-1, 10)]))
fails('baseline rejects nonfinite', lambda: fit_baseline([1, 2, 3], [1, np.nan, 2], 0))
fails('baseline singular coordinates', lambda: wpfit(np.ones(9), np.arange(9), np.ones(9), 1))
fails('baseline excessive degree', lambda: fit_baseline(np.arange(20), np.ones(20), 11))
for degree in (4, 7, 10):
    yy = np.polynomial.polynomial.polyval(bx.astype(float), [1., -.2, .03, -.01])
    coefficients, norm = wpfit(bx, yy, np.ones(len(bx)), degree)
    close('Forsythe higher order '+str(degree), np.polynomial.polynomial.polyval(bx, coefficients), yy, atol=3e-6)
check('no baseline separate from zero', not baseline_settings()['enabled'] and baseline_settings('0')['enabled'])
check('negative zero preserved', baseline_settings('-0')['subtract_for_display'] and not baseline_settings('0')['subtract_for_display'])
fails('noninteger order rejected', lambda: baseline_settings('1.5'))
fit_cube = np.broadcast_to((3+np.sin(np.arange(64))*.1)[:, None, None], (64, 9, 11)).copy()
file = source('display-sign', fit_cube)
zero = extract_spectrum(SpectrumRequest(file, position=(5, 4), weighting='average', baseline_enabled=True, baseline_degree=0))
positive = extract_spectrum(SpectrumRequest(file, position=(5, 4), weighting='average', baseline_enabled=True, baseline_degree=0, subtract_for_display=False))
close('order sign preserves science output', zero.residual, positive.residual, rtol=0, atol=0)
close('positive order display', positive.display, positive.extracted, rtol=0, atol=0)
close('negative order display', zero.display, zero.residual, rtol=0, atol=0)

file = source('extension', extension=True)
close('image extension selection', extract_spectrum(replace(request, source=file)).extracted, amplitude)
file = source('singleton', cube[None, ...])
close('singleton fourth axis', extract_spectrum(replace(request, source=file)).extracted, amplitude)
# Permute FITS axes to (spectral, RA, DEC), leaving source untouched.
w = WCS(header).sub([3, 1, 2])
h = w.to_header(); h['BMAJ'] = h['BMIN'] = .06; h['BUNIT'] = 'JY/BEAM'
file = source('spectral-first', cube.transpose(1, 2, 0), h)
close('spectral first FITS axis', extract_spectrum(replace(request, source=file)).extracted, amplitude)
integers = np.full((8, 3, 3), 4, dtype='i2')
h = header.copy(); h['BSCALE'] = .5; h['BZERO'] = 7.; h['BLANK'] = -32768
integer_path = OUT/'scaled-integer.fits'
fits.writeto(integer_path, integers, header, overwrite=True)
with fits.open(integer_path, mode='update') as hdus:
    for key in ('BSCALE', 'BZERO', 'BLANK'):
        hdus[0].header[key] = h[key]
scaled = extract_spectrum(SpectrumRequest(str(integer_path), weighting='average'))
close('physical scaled integer values', scaled.extracted, np.full(8, 9.))

edge = extract_spectrum(replace(request, position=(0, 0), weighting='average', widths=(5, 5)))
close('spatial footprint clipping', edge.extracted, cube[:, :3, :3].mean((1, 2)))
check('spatial clipping diagnostic', any('footprint clipped' in t for t in edge.metadata['warnings']))
half = extract_spectrum(replace(request, position=(4.5, 3.5), weighting='average', widths=(1, 1)))
close('Fortran nearest pixel tie rounding', half.extracted, cube[:, 4, 5])
default = extract_spectrum(SpectrumRequest(path, weighting='average'))
close('MIRIAD default image centre', default.extracted, cube[:, 4, 5])
sky = WCS(header).celestial.all_pix2world([position], 0)[0]
close('sky to fractional pixel position', extract_spectrum(replace(request, position=None, sky_degrees=tuple(sky))).extracted, amplitude)
for name, changes in [('even width', dict(widths=(2, 3))), ('zero width', dict(widths=(0, 1))),
                      ('outside position', dict(position=(100, 100))),
                      ('ambiguous position', dict(sky_degrees=(20, 30))),
                      ('unknown weighting', dict(weighting='median')),
                      ('malformed mask', dict(masks=((1,),)))]:
    fails(name, lambda changes=changes: extract_spectrum(replace(request, **changes)))
h = header.copy(); h['PC1_1'] = .8; h['PC1_2'] = -.6*.015/.01
h['PC2_1'] = .6*.01/.015; h['PC2_2'] = .8
file = source('rotated-grid', hdr=h)
close('orthogonal spatial rotation', extract_spectrum(replace(request, source=file)).extracted, amplitude)
h = header.copy(); h['PC3_1'] = .01
file = source('coupled-spectral', hdr=h)
fails('coupled spectral coordinates rejected', lambda: extract_spectrum(replace(request, source=file)))
h = header.copy(); del h['BMAJ']; del h['BMIN']
file = source('missing-beam', hdr=h)
for mode in ('point', 'sum'):
    fails('missing beam '+mode, lambda: extract_spectrum(replace(request, source=file, weighting=mode)), 'BMAJ')
check('average needs no beam', np.isfinite(extract_spectrum(replace(request, source=file, weighting='average')).extracted).all())
h = header.copy(); h['BMIN'] = .05
file = source('elliptical-beam', hdr=h)
fails('legacy circular Point restriction', lambda: extract_spectrum(replace(request, source=file)), 'circular')
check('Sum supports elliptical beam', np.isfinite(extract_spectrum(replace(request, source=file, weighting='sum')).extracted).all())
h = header.copy(); h['PC1_2'] = .2
file = source('skewed', hdr=h)
fails('skewed spatial grid rejected', lambda: extract_spectrum(replace(request, source=file)), 'Skewed')
h = header.copy(); h['CTYPE3'] = 'FREQ'; h['CRVAL3'] = 1.4e9; h['CDELT3'] = 20000; h['CUNIT3'] = 'Hz'; del h['RESTFRQ']
file = source('missing-rest', hdr=h)
check('native frequency without rest', np.isfinite(extract_spectrum(replace(request, source=file, convention='frequency')).coordinates).all())
fails('conversion needing absent rest', lambda: extract_spectrum(replace(request, source=file, convention='radio')))
legacy = request_from_mbspect(path, dict(coord='1:20:0,30:0:0', width='3', order='-0', hann='3', xaxis='radio'))
check('legacy request adapter', legacy.widths == (3, 3) and np.allclose(legacy.sky_degrees, (20, 30)) and legacy.baseline_enabled and legacy.subtract_for_display)
check('position fit accepted by adapter', request_from_mbspect(path, dict(options='posfit,measure')).position_fit)
fails('derivative rejected by adapter', lambda: request_from_mbspect(path, dict(options='1deriv')))
check('no Blender imported', 'bpy' not in sys.modules)

# Exercise the actual process boundary, persisted arrays and refusal to replace
# outputs. A unique child avoids deleting or replacing evidence from earlier runs.
import tempfile
run_dir = Path(tempfile.mkdtemp(prefix='worker-', dir=OUT))
request_file = run_dir/'request.json'
request_file.write_text(json.dumps(dict(source=path, position=[5, 4], weighting='average')))
command = [sys.executable, str(ROOT/'viewer/spectrum_worker.py'), '--request', str(request_file), '--output', str(run_dir/'result')]
process = subprocess.run(command, capture_output=True, text=True)
check('standalone worker exit', process.returncode == 0)
check('standalone worker completion', json.loads((run_dir/'result/status.json').read_text())['status'] == 'complete')
loaded = np.load(run_dir/'result/diagnostics.npz')
close('saved residual equals exported spectrum', loaded['residual'], np.loadtxt(run_dir/'result/spectrum.txt')[:, 2], atol=1e-9)
process = subprocess.run(command, capture_output=True, text=True)
check('existing output rejected', process.returncode != 0)
request_file.write_text(json.dumps(dict(source=path, widths=[2, 2])))
command[-1] = str(run_dir/'failure')
process = subprocess.run(command, capture_output=True, text=True)
check('failed worker exit and status', process.returncode != 0 and json.loads((run_dir/'failure/status.json').read_text())['status'] == 'failed')
check('failed worker has no spectrum', not (run_dir/'failure/spectrum.txt').exists())

(OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
print(f'{len(report)} standalone spectral science checks passed.')
