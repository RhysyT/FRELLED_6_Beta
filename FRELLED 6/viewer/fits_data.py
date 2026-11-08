"""Read-only FITS selection and display transfer functions; no Blender imports."""
import numpy as np
try:
    from . import scalar_encoding
except ImportError:
    import scalar_encoding
from astropy.io import fits
try:
    from . import fits_warnings
except ImportError:  # Scalar export worker imports this file directly.
    import fits_warnings


def select_cube(path):
    # memmap=False permits Astropy's BSCALE/BZERO physical-value conversion.
    with fits.open(path, mode='readonly', memmap=False) as hdus:
        candidates = []
        for index, hdu in enumerate(hdus):
            if not isinstance(hdu, (fits.PrimaryHDU, fits.ImageHDU, fits.CompImageHDU)):
                continue
            if hdu.data is None:
                continue
            data = hdu.data
            shape = data.shape
            if data.ndim > 3:
                data = np.squeeze(data)
            if data.ndim == 3 and data.dtype.kind in 'iuf':
                candidates.append((index, data, shape))
                if index == 0:
                    break
        if len(candidates) != 1:
            raise ValueError('Select a FITS file with one unambiguous 3D image cube (primary HDU preferred).')
        index, data, original = candidates[0]
        return data.copy(), dict(hdu=index, original_shape=list(original), shape=list(data.shape))


def automatic_policy(data, celestial=False):
    """Finite physical statistics and the agreed mode-specific loading policy."""
    values = auto_levels(data)
    finite = data[np.isfinite(data)].astype(np.float64)
    low, high, median, upper = values
    sigma = float(1.482602218505602 * np.median(np.abs(finite-median)))
    fallback = dict(low=low, high=high, log=low > 0)
    three = (dict(low=0., high=high, log=True)
             if celestial and abs(median) <= sigma and high > 0 else dict(fallback))
    p05, p95 = (float(v) for v in np.percentile(finite, [5, 95]))
    intervals = [('5th–95th percentile range', p05, p95),
                 ('Initial opacity range', median, upper)]
    return dict(levels=values, sigma=sigma, sigma_method='MAD', celestial=bool(celestial),
                policies={'2D': fallback, '3D': three}, intervals=intervals)


def celestial_wcs(path, metadata):
    from astropy.wcs import WCS
    with fits.open(path, mode='readonly', memmap=False) as hdus:
        try:
            wcs = WCS(hdus[metadata['hdu']].header)
            if not wcs.has_celestial:
                return False
            sky = wcs.celestial
            centre = [(metadata['shape'][-1]-1)/2, (metadata['shape'][-2]-1)/2]
            world = sky.all_pix2world([centre], 0)
            return bool(np.isfinite(world).all() and np.isfinite(sky.pixel_scale_matrix).all()
                        and np.linalg.det(sky.pixel_scale_matrix) != 0)
        except Exception:
            return False


def compute_levels(data, lower, upper):
    if not 0 <= lower < upper <= 100:
        raise ValueError('Cuts must satisfy 0 <= Lower < Upper <= 100.')
    finite = data[np.isfinite(data)]
    if not finite.size:
        raise ValueError('The FITS cube contains no finite data.')
    low, high = np.percentile(finite, [lower, upper], method='linear')
    if low >= high:
        raise ValueError('These cuts give equal data levels. Choose wider cuts or enter the range manually.')
    return float(low), float(high)


def auto_levels(data):
    finite = data[np.isfinite(data)]
    if not finite.size:
        raise ValueError('The FITS cube contains no finite data.')
    values = np.percentile(finite, [0, 100, 50, 95], method='linear')
    if values[0] >= values[1]:
        raise ValueError('Auto import needs a non-constant finite data range.')
    # Equal 50th/95th percentiles are valid and retain the existing equal-range transfer.
    return [float(value) for value in values]


def scale_cube(data, low, high, logarithmic, storage='PNG16'):
    if not np.isfinite([low, high]).all() or low >= high:
        raise ValueError('Data minimum must be finite and smaller than maximum.')
    boost = abs(low) + 1e-10 if logarithmic and low <= 0 else 0.0
    a, b = (np.log10([low + boost, high + boost]) if logarithmic else (low, high))
    if not np.isfinite([a, b]).all() or a >= b:
        raise ValueError('The logarithmic range is not representable; adjust the bounds.')
    encoded = np.empty(data.shape, dtype=scalar_encoding.FORMATS[storage][2])
    for z, plane in enumerate(data):
        s = scalar_encoding.normalize_values(plane, low, high, logarithmic)
        encoded[z] = scalar_encoding.quantize(s, storage)
    return encoded
