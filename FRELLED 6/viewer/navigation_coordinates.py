"""Navigation science, independent of Blender and of the drawn axes cache."""
import math
import numpy as np
from astropy import units as u
from astropy.io import fits
from scipy.optimize import least_squares
from . import coordinates


def from_redshift(source, redshift):
    """Catalogue z to the chosen output quantity; no observer-frame correction."""
    z = float(redshift)
    if not math.isfinite(z) or z <= -1 or source.spec_wcs is None:
        raise ValueError('No usable spectral coordinate conversion.')
    if source.convention == 'REDSHIFT': return z
    rest = source.rest
    if source.convention == 'DEFAULT':
        hz = coordinates.header_rest(source.header)
        rest = (hz*u.Hz) if hz else source.rest
    freq = rest/(1+z)
    if source.convention in coordinates.CONVENTIONS:
        return float(freq.to_value(source.spec_unit, equivalencies=coordinates.CONVENTIONS[source.convention][1](rest)))
    if source.spec_unit.is_equivalent(u.Hz): return float(freq.to_value(source.spec_unit))
    native = source.spec_wcs.wcs.ctype[source.spec_wcs.wcs.spec][:4]
    if native == 'ZOPT': return z
    if native == 'BETA': return ((1+z)**2-1)/((1+z)**2+1)
    equivalency = {'VOPT':u.doppler_optical, 'VRAD':u.doppler_radio, 'VELO':u.doppler_relativistic}.get(native)
    if equivalency:
        return float(freq.to_value(source.spec_unit, equivalencies=equivalency(rest)))
    if native == 'WAVE': return float(freq.to_value(source.spec_unit, equivalencies=u.spectral()))
    raise ValueError('Catalogue redshift cannot be converted to this spectral quantity.')


def to_redshift(source, spectral):
    """Chosen spectral quantity to z, inverse of from_redshift's conventions."""
    value = float(spectral)
    if not math.isfinite(value) or source.spec_wcs is None:
        raise ValueError('No usable spectral coordinate conversion.')
    if source.convention == 'REDSHIFT': return value
    rest = source.rest
    if source.convention == 'DEFAULT':
        hz = coordinates.header_rest(source.header)
        rest = (hz*u.Hz) if hz else source.rest
    quantity = value*source.spec_unit
    if source.convention in coordinates.CONVENTIONS:
        freq = quantity.to_value(u.Hz, equivalencies=coordinates.CONVENTIONS[source.convention][1](rest))
    elif source.spec_unit.is_equivalent(u.Hz):
        freq = quantity.to_value(u.Hz)
    else:
        native = source.spec_wcs.wcs.ctype[source.spec_wcs.wcs.spec][:4]
        if native == 'ZOPT': return value
        if native == 'BETA':
            if abs(value) >= 1: raise ValueError('Spectral beta is outside its physical range.')
            return math.sqrt((1+value)/(1-value))-1
        equivalency = {'VOPT':u.doppler_optical, 'VRAD':u.doppler_radio,
                       'VELO':u.doppler_relativistic}.get(native)
        if equivalency:
            freq = quantity.to_value(u.Hz, equivalencies=equivalency(rest))
        elif native == 'WAVE':
            freq = quantity.to_value(u.Hz, equivalencies=u.spectral())
        else:
            raise ValueError('This spectral quantity cannot be converted to redshift.')
    if not math.isfinite(freq) or freq <= 0:
        raise ValueError('Spectral coordinate has no physical redshift.')
    return float(rest.to_value(u.Hz)/freq-1)


def inverse(source, target, initial):
    """Invert the same full/coupled forward WCS used by axes, with residual checks."""
    target = np.asarray(target, dtype=float)
    if target.shape != (3,) or not np.isfinite(target).all():
        raise ValueError('Enter finite coordinates.')
    if source.celestial is None:
        raise ValueError('This FITS file has no usable celestial WCS; use pixel coordinates.')
    if abs(target[1]) > 90: raise ValueError('Latitude must be between -90 and +90 degrees.')
    def delta(value, reference):
        result = value-reference
        result[...,0] = (result[...,0]+180)%360-180
        return result
    centre = (source.extent-1)/2
    probes = source.evaluate(np.vstack((centre, centre+np.eye(3)*.01)))
    scales = np.linalg.norm(delta(probes[1:], probes[0]), axis=0)/.01
    scales = np.maximum(scales, 1e-12)
    if not np.isfinite(scales).all(): raise ValueError('WCS is undefined near the cube centre.')
    def residual(pixel):
        return delta(source.evaluate([pixel])[0], target)/scales
    for seed in (np.asarray(initial, dtype=float), centre):
        try:
            fit = least_squares(residual, seed, x_scale='jac', diff_step=1e-5,
                                xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=150)
            if fit.success and np.isfinite(fit.x).all() and np.max(np.abs(residual(fit.x))) < 1e-4:
                return fit.x
        except (ValueError, RuntimeError, FloatingPointError):
            pass
    raise ValueError('Could not invert these coordinates reliably; cursor unchanged.')


def peak(source, pixels, projection):
    """Physical FITS values along the nearest major axis; first finite max wins."""
    axis = {'XY':2, 'XZ':1, 'ZY':0}[projection]
    indices = np.floor(np.asarray(pixels)+.5).astype(int)
    for other in range(3):
        if other != axis and not 0 <= indices[other] < source.extent[other]:
            raise ValueError('Cursor is outside this projection of the FITS cube.')
    selection = []
    retained = iter(reversed(indices))
    cube_axis = 2
    for length in source.meta['original_shape']:
        if len(source.meta['original_shape']) > 3 and length == 1:
            selection.append(0)
        else:
            value = next(retained)
            selection.append(slice(None) if cube_axis == axis else int(value))
            cube_axis -= 1
    path = source.identity[0]
    with fits.open(path, mode='readonly', memmap=True) as hdus:
        hdu = hdus[source.meta['hdu']]; header = hdu.header
        simple = (not isinstance(hdu, fits.CompImageHDU) and
                  hdu.fileinfo()['file'].compression is None and
                  header.get('BSCALE',1) == 1 and header.get('BZERO',0) == 0 and 'BLANK' not in header)
        values = np.array(hdu.data[tuple(selection)], dtype=float) if simple else None
    if values is None:
        with fits.open(path, mode='readonly', memmap=False) as hdus:
            values = np.array(hdus[source.meta['hdu']].section[tuple(selection)], dtype=float)
    finite = np.isfinite(values)
    if not finite.any(): raise ValueError('No finite values along this line of sight.')
    result = np.asarray(pixels, dtype=float).copy()
    result[axis] = int(np.argmax(np.where(finite, values, -np.inf)))
    return result
