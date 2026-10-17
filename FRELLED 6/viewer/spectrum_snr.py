"""ALFALFA-style integrated S/N and declared spectral resolution.

Uses robust moment 0, maximised W50 and the final spectrum's baseline RMS.
Pre-Hanning describes one prior binomial pass on the current channel grid.
Resolution is the interpolated FWHM of the convolved smoothing kernels.
"""
import math
import numpy as np
from astropy import units as u
from .spectrum_baseline import hanning_coefficients
from .spectrum_measurements import robust_moments


def pre_hanning_coefficients(length):
    if isinstance(length, bool) or int(length) != length or length < 0 or (length > 1 and length % 2 == 0):
        raise ValueError('Pre-Hanning must be 0, 1 (no smoothing), or a positive odd integer.')
    length = max(1, int(length))
    # Build relative to the central coefficient. This avoids overflowing large
    # binomial integers or underflowing the initial 2**-(length-1) coefficient.
    coefficients = np.zeros(length, dtype=float)
    middle = length//2
    coefficients[middle] = 1.
    for k in range(middle-1, -1, -1):
        coefficients[k] = coefficients[k+1]*(k+1)/(length-1-k)
        coefficients[length-1-k] = coefficients[k]
    return coefficients/coefficients.sum()


def resolution_channels(pre_hanning, hanning):
    kernel = np.convolve(pre_hanning_coefficients(pre_hanning).astype(float),
                         hanning_coefficients(hanning).astype(float))
    if len(kernel) == 1:
        return 1.
    # Zero response beyond the finite kernel provides the outer bracket.
    padded = np.r_[0., kernel, 0.]
    peak = int(np.argmax(padded)); half = padded[peak]/2
    left = peak
    while padded[left] >= half:
        left -= 1
    crossing = left+(half-padded[left])/(padded[left+1]-padded[left])
    return float(2*(peak-crossing))


def integrated_snr(measurements, channels, residual, spectral, wcs, intensity_unit, request):
    """Physical velocity conversion keeps S/N independent of displayed X units."""
    def missing(reason):
        return dict(available=False, value=None, reason=reason)
    if not measurements.get('available'):
        return missing('Spectral measurements unavailable.')
    rms = measurements.get('rms')
    if rms is None or not math.isfinite(rms) or rms <= 0:
        return missing('A positive baseline RMS is required.')
    width = measurements.get('widths', {}).get('maximised', {}).get('50', {})
    if not width.get('available'):
        return missing('Maximised W50 is unavailable.')
    if not measurements.get('robust_moments', {}).get('available'):
        return missing('Robust moment 0 is unavailable.')
    try:
        flux_scale = u.Unit(intensity_unit).to(u.Jy)
    except (ValueError, u.UnitConversionError):
        return missing('A flux-density spectrum in Jy or equivalent units is required.')
    # Match a velocity display. For other displays prefer native velocity,
    # otherwise use optical velocity, consistent with the control adapter.
    from .spectrum_science import SpectralAxis
    kinds = {'VOPT': 'optical', 'FELO': 'optical', 'VRAD': 'radio', 'VELO': 'relativistic'}
    native_kind = wcs.wcs.ctype[wcs.wcs.spec][:4]
    convention = kinds.get(spectral.kind) or kinds.get(native_kind) or 'optical'
    try:
        velocity = SpectralAxis(wcs, convention)
        crossings = velocity.values(spectral.pixels(width['crossings'])).astype(float)
        w50 = abs(float(crossings[1]-crossings[0]))
        centre_channel = float(spectral.pixels([width['centre']])[0])
        spacing = abs(float(np.diff(velocity.values([centre_channel-.5, centre_channel+.5]).astype(float))[0]))
        resolution = spacing*resolution_channels(request.pre_hanning, request.hanning)
        indices = measurements['profile_indices']
        if spectral.kind in kinds:
            flux = measurements['robust_moments']['integral']*flux_scale
        else:
            moment = robust_moments(velocity.values(channels)[indices], residual[indices], request.clip)
            if not moment.get('available'):
                return missing('Velocity-space robust moment 0 is unavailable: '+moment.get('reason', 'No result.'))
            flux = moment['integral']*flux_scale
    except (ValueError, TypeError, IndexError, FloatingPointError) as exc:
        return missing('Cannot convert the spectrum to velocity: '+str(exc))
    if not np.isfinite([flux, w50, spacing, resolution]).all() or min(flux, w50, resolution) <= 0:
        return missing('Positive finite total flux, W50 and spectral resolution are required.')
    smoothing = min(w50, 400.)/(2*resolution)
    # Both numerator and RMS are in Jy, cancelling the screenshot's 1000
    # conversion to mJy. RMS is measured after the requested mbspect Hanning.
    value = (flux/w50)*math.sqrt(smoothing)/(rms*flux_scale)
    return dict(available=True, value=float(value), flux_jy_kms=float(flux),
        w50_kms=w50, channel_spacing_kms=spacing, resolution_kms=resolution,
        smoothing_bins=smoothing, velocity_convention=convention,
        resolution_method='Combined binomial-kernel FWHM, no resampling',
        pre_hanning=int(request.pre_hanning), hanning=int(request.hanning))
