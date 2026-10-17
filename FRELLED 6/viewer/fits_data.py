"""Read-only FITS selection and display transfer functions; no Blender imports."""
import numpy as np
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


def scale_cube(data, low, high, logarithmic):
    if not np.isfinite([low, high]).all() or low >= high:
        raise ValueError('Data minimum must be finite and smaller than maximum.')
    boost = abs(low) + 1e-10 if logarithmic and low <= 0 else 0.0
    a, b = (np.log10([low + boost, high + boost]) if logarithmic else (low, high))
    if not np.isfinite([a, b]).all() or a >= b:
        raise ValueError('The logarithmic range is not representable; adjust the bounds.')
    encoded = np.empty(data.shape, dtype=np.uint16)
    for z, plane in enumerate(data):
        values = plane.astype(np.float64)
        finite = np.isfinite(values)
        s = np.zeros(values.shape)
        middle = finite & (values > low) & (values < high)
        transformed = np.log10(values[middle] + boost) if logarithmic else values[middle]
        s[middle] = (transformed - a) / (b - a)
        s[finite & (values >= high)] = 1
        encoded[z] = np.rint(np.clip(s, 0, 1) * 65535).astype(np.uint16)
    return encoded
