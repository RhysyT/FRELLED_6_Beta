"""Standalone spectral extraction and M3 measurements. No Blender or plotting.

Compatibility algorithm: supplied MIRIAD mb­spect.for (spcax13/axes/polyfit),
and pinned co/GetBeam/WPFIT/HANNSM. See docs/SPECTRAL_EXTRACTION.md for scope,
precision, provenance and deliberate error handling. MIRIAD-derived algorithms
are GPL-2.0-or-later, without warranty. Original source and licence notices are
preserved under work/miriad-reference/upstream/.

Positions are zero-based FITS pixel centres, ordered (longitude, latitude).
Output channels are one-based, as in mb­spect. Display geometry's half-pixel
offsets must be removed by the future Blender adapter, not by this module.
"""
from dataclasses import asdict, dataclass, field
from pathlib import Path
import warnings

import numpy as np
from astropy import units as u
from astropy.coordinates import Angle
from astropy.io import fits
from .fits_headers import open_analysis
from astropy.wcs import WCS

from .fits_metadata import _cube_metadata
from .coordinates import header_rest
from .spectrum_baseline import baseline_settings, fit_baseline, hanning, hanning_coefficients
from .spectrum_measurements import limits_pair, measure_spectrum
from .spectrum_position import PositionFitError, fit_position, physical_parameters

F = np.float32
VERSION = 2


@dataclass
class SpectrumRequest:
    source: str
    position: tuple | None = None
    sky_degrees: tuple | None = None
    widths: tuple = (1, 1)
    convention: str = 'default'
    weighting: str = 'point'
    spectral_range: tuple | None = None
    hanning: int = 0
    pre_hanning: int = 0
    baseline_enabled: bool = False
    baseline_degree: int = 0
    subtract_for_display: bool = True
    masks: tuple = ()
    measure: bool = True
    profile: tuple | None = None
    clip: tuple = (0., 0.)
    position_fit: bool = False
    position_tolerance: float = 3.
    position_max_evaluations: int = 1600
    analysis_coordinates: dict | None = None
    header_override: dict | None = None


@dataclass
class SpectrumResult:
    channels: np.ndarray
    coordinates: np.ndarray
    extracted: np.ndarray
    baseline: np.ndarray
    residual: np.ndarray
    display: np.ndarray
    numerator: np.ndarray
    smoothed_numerator: np.ndarray
    weights: np.ndarray
    valid_counts: np.ndarray
    spatial_weights: np.ndarray
    baseline_eligible: np.ndarray
    baseline_fit_used: np.ndarray
    baseline_retained: np.ndarray
    coefficients: np.ndarray
    passes: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    measurements: dict = field(default_factory=dict)
    position_fit: dict = field(default_factory=dict)
    position_map: np.ndarray = field(default_factory=lambda: np.empty((0, 0), dtype=F))


class SpectralAxis:
    """WCSLIB spectral conversions, with MIRIAD output units and REAL rounding."""
    def __init__(self, wcs, convention):
        self.wcs = wcs.sub(['spectral'])
        convention = convention.strip().lower()
        aliases = {'frequency': 'FREQ', 'freq': 'FREQ', 'optical': 'VOPT',
                   'felo': 'VOPT', 'vopt': 'VOPT', 'radio': 'VRAD', 'vrad': 'VRAD',
                   'velo': 'VELO', 'relativistic': 'VELO'}
        self.channel = convention == 'channel'
        if self.channel:
            self.kind, self.unit = 'CHANNEL', 'channel'
            return
        if convention not in ('', 'default'):
            if convention not in aliases:
                raise ValueError(f'Unsupported spectral convention: {convention}.')
            self.wcs.wcs.sptr(aliases[convention]+'-???')
            self.wcs.wcs.set()
        self.kind = self.wcs.wcs.ctype[0][:4]
        if self.kind not in ('FREQ', 'VOPT', 'VRAD', 'VELO'):
            raise ValueError(f'Unsupported default spectral type: {self.kind}.')
        self.unit = 'MHz' if self.kind == 'FREQ' else 'km/s'
        self.scale = u.Unit(self.wcs.wcs.cunit[0]).to(u.MHz if self.kind == 'FREQ' else u.km/u.s)

    def values(self, channels):
        channels = np.asarray(channels, dtype=float)
        if self.channel:
            return channels.astype(F)
        values = self.wcs.all_pix2world(channels[:, None], 1)[:, 0]
        # axes() stores GHz as REAL first, then multiplies by 1000 to MHz.
        if self.kind == 'FREQ':
            return (values*self.scale/1000).astype(F)*F(1000)
        return (values*self.scale).astype(F)

    def pixels(self, values):
        values = np.asarray(values, dtype=F)
        if self.channel:
            return values.astype(float)
        if self.kind == 'FREQ':
            values = (values/F(1000)).astype(float)*1000
        return self.wcs.all_world2pix((values.astype(float)/self.scale)[:, None], 1)[:, 0]

    def selection(self, limits, count, *, clip=True):
        if limits is None:
            return 1, count
        limits = np.asarray(limits, dtype=F)
        if limits.shape != (2,) or not np.isfinite(limits).all():
            raise ValueError('Spectral range needs two finite limits.')
        if np.all(limits == 0):
            return 1, count
        if limits[0] == limits[1]:
            raise ValueError('Spectral range limits must differ.')
        pixels = self.pixels(limits)
        if not np.isfinite(pixels).all():
            raise ValueError('Spectral range cannot be converted to channels.')
        a, b = (int(p) for p in pixels)  # Fortran INT truncates toward zero.
        if not self.channel:
            if b > a:
                a += 1
            else:
                b += 1
        low, high = sorted((a, b))
        if not clip:
            return low, high
        low, high = max(1, low), min(count, high)
        if low > high:
            raise ValueError('Spectral range does not intersect the cube.')
        return low, high


def _integer_pair(value, label):
    a = np.asarray(value)
    if a.shape != (2,) or not np.isfinite(a).all() or np.any(a != np.floor(a)):
        raise ValueError(f'{label} needs two integers.')
    return a.astype(int)


def _beam(header, weighting, sky_wcs):
    # proj-plane column lengths permit orthogonal celestial rotation, but not
    # skewed pixels: MIRIAD's circular-beam estimator uses separate increments.
    matrix = np.asarray(sky_wcs.pixel_scale_matrix)
    scales = np.linalg.norm(matrix, axis=0)
    if not np.isfinite(scales).all() or np.any(scales <= 0):
        raise ValueError('Spatial coordinate increments must be finite and nonzero.')
    if not np.isclose(np.dot(matrix[:, 0], matrix[:, 1]), 0,
                      atol=1e-8*np.prod(scales), rtol=0):
        raise ValueError('Skewed spatial pixels are not supported for spectral extraction.')
    radians = (scales*np.pi/180).astype(F)
    major, minor = [F(float(header.get(k, 0))*np.pi/180) for k in ('BMAJ', 'BMIN')]
    if weighting in ('point', 'sum'):
        if not np.isfinite([major, minor]).all() or min(major, minor) <= 0:
            raise ValueError('Point and Sum extraction require positive BMAJ and BMIN.')
    if weighting == 'point' and major != minor:
        raise ValueError('MIRIAD-compatible Point extraction requires a circular beam (BMAJ = BMIN).')
    units = str(header.get('BUNIT', '')).strip()
    # Normalize recognised Jy units (recorded upstream change). Keep unknown
    # labels, including the supplied M33 "Data Value", exactly as supplied.
    if units.upper().startswith('JY/BEAM'):
        units = 'JY/BEAM'
    elif units.upper() == 'JY/PIXEL':
        units = 'JY/PIXEL'
    cbof = F(1)
    if units == 'JY/BEAM' and min(major, minor) > 0:
        omega = F(radians[0]*radians[1])
        cbof = F(float(abs(F(major*minor)/omega))*3.141592654/float(F(4)*np.log(F(2))))
    output_units = ('Jy' if weighting == 'point' else 'Jy/beam') if units == 'JY/BEAM' else units
    if weighting == 'sum':
        output_units = 'Jy' if units in ('JY/BEAM', 'JY/PIXEL') else units+'*pix'
    return major, minor, radians, cbof, units, output_units


def extract_spectrum(request):
    if isinstance(request, dict):
        request = SpectrumRequest(**request)
    if request.header_override:
        from . import fits_headers
        with fits_headers.using(request.header_override):
            return _extract_spectrum(request)
    return _extract_spectrum(request)


def _extract_spectrum(request):
    mode = request.weighting.lower()
    if mode not in ('point', 'sum', 'average'):
        raise ValueError('Beam weighting must be Point, Sum or Average.')
    widths = _integer_pair(request.widths, 'Spatial widths')
    if np.any(widths <= 0) or np.any(widths % 2 != 1):
        raise ValueError('Spatial widths must be positive odd numbers.')
    if request.position is not None and request.sky_degrees is not None:
        raise ValueError('Specify either pixel position or sky coordinates, not both.')
    coeffs = hanning_coefficients(request.hanning)
    from .spectrum_snr import pre_hanning_coefficients, integrated_snr
    pre_hanning_coefficients(request.pre_hanning)
    profile = limits_pair(request.profile, 'Profile')
    limits_pair(request.clip, 'Clip')
    position_diagnostics = dict(enabled=bool(request.position_fit), accepted=None)
    position_map = np.empty((0, 0), dtype=F)
    path = Path(request.source).resolve()
    before = path.stat()
    notices = []
    with open_analysis(path, mode='readonly', memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        hdu = hdus[meta['hdu']]
        header = hdu.header.copy()
        rest = header_rest(header)
        if rest is None and request.analysis_coordinates is not None:
            from .coordinates import frequency
            rest = frequency(request.analysis_coordinates['rest']).to_value(u.Hz)
        if rest:
            header['RESTFRQ'] = rest
        if any(str(header.get(f'CTYPE{i}', '')).upper() in ('VELO-HEL', 'VELO-LSR', 'VELO-OBS')
               for i in range(1, len(meta['original_shape'])+1)):
            # coCtype uses SPCAIPS(..., 256, ...), irrespective of VELREF.
            # WCSLIB otherwise interprets legacy VELO-* as optical velocity.
            header['VELREF'] = 256
            notices.append('Legacy VELO-* input interpreted as radio velocity, following MIRIAD coCtype.')
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            from .fits_warnings import suppress_repairs
            suppress_repairs()
            wcs = WCS(header, fobj=hdus)
        notices.extend(str(w.message) for w in caught)
        axes = [wcs.wcs.spec, wcs.wcs.lat, wcs.wcs.lng]
        original = meta['original_shape']
        retained = [i for i, n in enumerate(original[::-1]) if len(original) <= 3 or n != 1]
        if min(axes) < 0 or sorted(axes) != sorted(retained):
            raise ValueError('A separable three-axis celestial/spectral FITS cube is required '
                             '(additional singleton axes are supported).')
        if any('-TAB' in v for v in wcs.wcs.ctype):
            raise ValueError('Tabular FITS coordinates are not supported for spectral extraction.')
        if not (wcs.wcs.ctype[axes[2]].startswith('RA') and wcs.wcs.ctype[axes[1]].startswith('DEC')):
            raise ValueError('M2 extraction currently requires equatorial RA/Dec spatial axes.')
        sky = wcs.sub([axes[2]+1, axes[1]+1])
        convention = request.convention
        if convention.strip().lower() in ('', 'default') and str(header.get(f'CTYPE{axes[0]+1}', '')).upper().startswith('VELO'):
            # mb­spect truncates the header CTYPE to four characters before
            # coSpcSet. Bare VELO requests relativistic output, even when the
            # legacy VELO-* input itself was interpreted as radio velocity.
            convention = 'VELO'
            notices.append('Default VELO output uses the source task\'s relativistic convention.')
        if request.analysis_coordinates is None:
            spectral = SpectralAxis(wcs, convention)
        else:
            from .spectrum_controls import AnalysisAxis
            spectral = AnalysisAxis(path, request.analysis_coordinates)
        data = hdu.data
        if len(original) > 3:
            data = np.squeeze(data)
        # Canonical (channel, latitude, longitude), preserving singleton data
        # axes in ordinary 3D cubes and allowing spectral-first FITS files.
        numpy_axes = [len(retained)-1-retained.index(i) for i in axes]
        data = data.transpose(numpy_axes)
        nz, ny, nx = data.shape
        if request.sky_degrees is not None:
            sky_position = np.asarray(request.sky_degrees, dtype=float)
            if sky_position.shape != (2,) or not np.isfinite(sky_position).all():
                raise ValueError('Sky position needs two finite angles in degrees.')
            position = sky.all_world2pix(sky_position[None, :], 0)[0]
        elif request.position is None:
            position = np.array([nx//2, ny//2], dtype=float)
        else:
            position = np.asarray(request.position, dtype=float)
        if position.shape != (2,) or not np.isfinite(position).all():
            raise ValueError('Position needs two finite pixel coordinates.')
        # Fortran NINT operates on the one-based position, ties away from zero.
        fits_position = position+1
        centre = (np.sign(fits_position)*np.floor(np.abs(fits_position)+.5)).astype(int)-1
        size = np.array([nx, ny])
        if np.any(centre < 0) or np.any(centre >= size):
            raise ValueError('Requested position is outside the cube.')
        low, high = np.maximum(0, centre-widths//2), np.minimum(size-1, centre+widths//2)
        if np.any(high-low+1 != widths):
            notices.append('Extraction footprint clipped to the image boundary.')
        first, last = spectral.selection(request.spectral_range, nz)
        requested_channels = spectral.selection(request.spectral_range, nz, clip=False)
        channels = np.arange(first, last+1, dtype=np.int32)
        coordinates = spectral.values(channels)
        if not np.isfinite(coordinates).all():
            raise ValueError('Non-finite spectral coordinates.')
        major, minor, scales, cbof, input_units, output_units = _beam(header, mode, sky)
        initial_position = position.copy()
        if request.position_fit:
            matrix = sky.pixel_scale_matrix
            if not np.allclose(matrix, np.diag(np.diag(matrix)), atol=1e-12, rtol=0):
                raise ValueError('Legacy position fitting requires unrotated spatial pixel axes.')
            if profile is None or profile == (0, 0):
                fit_first, fit_last = first, last
            else:
                if request.spectral_range is not None and np.any(request.spectral_range):
                    range_low, range_high = sorted(request.spectral_range)
                    if profile[0] < range_low or profile[1] > range_high:
                        raise ValueError('Profile window extends beyond the spectral range.')
                fit_first, fit_last = spectral.selection(profile, nz)
            fit_block = np.asarray(data[fit_first-1:fit_last, low[1]:high[1]+1, low[0]:high[0]+1], dtype=F)
            native_axis = SpectralAxis(wcs, 'default')
            # pfit scales by the native header increment, irrespective of the
            # selected output convention or nonlinear channel spacing.
            increment = float(native_axis.wcs.pixel_scale_matrix[0, 0])*native_axis.scale
            if native_axis.kind == 'FREQ':
                increment /= 1000  # MIRIAD's native frequency unit is GHz.
            try:
                position, position_diagnostics, position_map = fit_position(
                    fit_block, initial_position, low, high, (major, minor), scales,
                    angle=float(header.get('BPA', 0.)), tolerance=request.position_tolerance,
                    max_evaluations=request.position_max_evaluations)
            except PositionFitError as exc:
                d = exc.diagnostics
                d.update(enabled=True, profile_channels=[fit_first, fit_last])
                # Preserve reportable attempted parameters without accepting the
                # fit. Early/hard failures may have no parameters or covariance.
                if d.get('parameters') is not None and d.get('uncertainties') is not None:
                    try:
                        d['physical'] = physical_parameters(d, sky, scales, (major, minor), increment)
                    except (ValueError, FloatingPointError):
                        pass
                raise
            position_diagnostics.update(enabled=True, profile_channels=[fit_first, fit_last])
            position_diagnostics['physical'] = physical_parameters(
                position_diagnostics, sky, scales, (major, minor), increment)
            position_diagnostics['native_map_integral_unit'] = 'GHz' if native_axis.kind == 'FREQ' else 'km/s'
            position_diagnostics['native_map_intensity_unit'] = str(header.get('BUNIT', ''))
            fits_position = position+1
        ys, xs = np.mgrid[low[1]:high[1]+1, low[0]:high[0]+1]
        if mode == 'point':
            dx = ((xs+1).astype(F)-F(fits_position[0]))*scales[0]
            dy = ((ys+1).astype(F)-F(fits_position[1]))*scales[1]
            factors = np.exp(-F(2)*np.log(F(4))*(dx**2+dy**2)/(major*minor))
        else:
            factors = np.ones(xs.shape, dtype=F)
        # Source xyread returns REAL. Slice first, without allocating a second
        # full-cube float array. FITS physical scaling is performed by Astropy.
        block = np.asarray(data[first-1:last, low[1]:high[1]+1, low[0]:high[0]+1], dtype=F)
        numerator = np.zeros(len(channels), dtype=F)
        weights = np.zeros_like(numerator)
        counts = np.zeros(len(channels), dtype=np.int32)
        for j in range(block.shape[1]):
            for i in range(block.shape[2]):
                values = block[:, j, i]
                valid = np.isfinite(values)
                factor = factors[j, i]
                numerator[valid] += factor*values[valid]
                weights[valid] += factor**2
                counts += valid
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError('Input FITS changed during extraction.')
    empty = (weights <= 0) | (counts == 0)
    if empty.any():
        bad = ', '.join(map(str, channels[empty][:12]))
        raise ValueError(f'Selected channels have zero spatial weight: {bad}.')
    smoothed = hanning(numerator, coeffs)
    extracted = smoothed.copy()
    if mode in ('point', 'average'):
        extracted /= weights
    elif input_units == 'JY/BEAM':
        extracted /= cbof
    if not np.isfinite(extracted).all():
        raise ValueError('Extraction overflowed or produced non-finite values.')
    # Validate masks even without an enabled baseline, so bad requests cannot
    # silently become accepted when the baseline toggle is changed later.
    eligible = np.ones(len(channels), dtype=bool)
    for pair in request.masks:
        pair = np.asarray(pair, dtype=F)
        if pair.shape != (2,) or not np.isfinite(pair).all():
            raise ValueError('Each baseline mask needs two finite limits.')
        a, b = sorted(pair)
        eligible &= ~((coordinates > a) & (coordinates < b))
    baseline = np.zeros_like(extracted)
    residual = extracted.copy()
    used = retained_mask = np.zeros(len(channels), dtype=bool)
    coefficients = np.empty(0, dtype=F)
    passes = []
    rms = None
    if request.baseline_enabled:
        fit = fit_baseline(coordinates, extracted, request.baseline_degree, request.masks)
        baseline, residual = fit['baseline'], fit['residual']
        used, retained_mask = fit['fit_used'], fit['retained']
        coefficients, passes, rms = fit['coefficients'], fit['passes'], fit['rms']
    metadata = dict(version=VERSION, request=asdict(request), source=str(path),
                    source_size=before.st_size, source_mtime_ns=before.st_mtime_ns,
                    hdu=meta['hdu'], original_shape=original, fits_axes=[a+1 for a in axes],
                    position_zero_based=position.tolist(),
                    initial_position_zero_based=initial_position.tolist(),
                    initial_sky_degrees=sky.all_pix2world(initial_position[None, :], 0)[0].tolist(),
                    spectral_range_clipped=requested_channels != (first, last),
                    spatial_bounds_zero_based=[low.tolist(), high.tolist()],
                    spectral_type=spectral.kind, coordinate_unit=spectral.unit,
                    intensity_unit=output_units, input_unit=str(header.get('BUNIT', '')),
                    rest_frequency_hz=rest, beam_oversampling=float(cbof),
                    hanning_coefficients=coeffs.tolist(), baseline_rms=rms,
                    arithmetic='MIRIAD REAL/DOUBLE compatibility', warnings=notices,
                    algorithm_source='supplied MiriadReference/mbspect.for',
                    helper_revision='1ef2e6e1cd56cfdbac23d8bf4c7162c1e673a73d',
                    astropy_version=__import__('astropy').__version__, numpy_version=np.__version__)
    display = residual.copy() if request.subtract_for_display else extracted.copy()
    measurements = (measure_spectrum(coordinates, residual, profile, request.clip, rms)
                    if request.measure else dict(available=False, reason='Measurements disabled.'))
    measurements.update(coordinate_unit=spectral.unit, intensity_unit=output_units,
                        integral_unit=output_units+' '+spectral.unit)
    measurements['integrated_snr'] = integrated_snr(
        measurements, channels, residual, spectral, wcs, output_units, request)
    return SpectrumResult(channels, coordinates, extracted, baseline, residual, display,
                          numerator, smoothed, weights, counts, factors, eligible, used,
                          retained_mask, coefficients, passes, metadata, measurements,
                          position_diagnostics, position_map)


def request_from_mbspect(source, parameters):
    """Adapter for the legacy numerical wrapper, including measure and posfit."""
    allowed = {'in', 'out', 'coord', 'width', 'xaxis', 'yaxis', 'xrange', 'yrange',
               'hann', 'order', 'options', 'profile', 'mask', 'clip', 'device',
               'log', 'comment'}
    if set(parameters)-allowed:
        raise ValueError('Unsupported mb­spect parameters: '+', '.join(sorted(set(parameters)-allowed)))
    options = [v.strip().lower() for v in parameters.get('options', '').split(',') if v.strip()]
    if any(v not in ('measure', 'posfit', 'histo', 'pstyle1', 'pstyle2') for v in options):
        raise ValueError('Derivatives and cube outputs are not supported.')
    def numbers(key):
        text = parameters.get(key, '').strip()
        return [float(v) for v in text.split(',')] if text else []
    coords = parameters.get('coord', '').strip()
    sky = None
    if coords:
        pair = coords.split(',')
        if len(pair) != 2:
            raise ValueError('coord needs right ascension and declination.')
        sky = (float(Angle(pair[0], unit=u.hourangle).degree), float(Angle(pair[1], unit=u.deg).degree))
        if 0 in sky:
            sky = None  # Legacy sentinel. The native request permits RA/Dec zero.
    widths = numbers('width') or [1, 1]
    if len(widths) == 1:
        widths *= 2
    masks = numbers('mask')
    if len(masks) % 2:
        raise ValueError('Incomplete baseline mask pair.')
    baseline = baseline_settings(parameters.get('order'))
    profile = numbers('profile')
    if len(profile) == 1:
        profile *= 2
    clip = numbers('clip')
    if len(clip) == 1:
        clip = [-abs(clip[0]), abs(clip[0])]
    return SpectrumRequest(str(source), sky_degrees=sky, widths=tuple(widths),
        convention=parameters.get('xaxis', '').strip() or 'default',
        weighting=parameters.get('yaxis', '').strip() or 'average',
        spectral_range=tuple(numbers('xrange')) or None,
        hanning=int(parameters.get('hann', '').strip() or '1'),
        baseline_enabled=baseline['enabled'], baseline_degree=baseline['degree'],
        subtract_for_display=baseline['subtract_for_display'],
        masks=tuple(zip(masks[::2], masks[1::2])),
        measure='measure' in options, position_fit='posfit' in options,
        profile=tuple(profile) or None, clip=tuple(clip) or (0., 0.))
