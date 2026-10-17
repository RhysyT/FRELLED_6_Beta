"""Channel contours in XY pixel-centre coordinates, independent of Blender."""
import math
import numpy as np
from astropy.io import fits
from .fits_headers import open_analysis
from skimage.measure import find_contours
from .fits_metadata import _cube_metadata


def extent(bounds, shape):
    """Include centres inside the region, clip to the cube, never wrap negatives."""
    bounds = np.asarray(bounds, dtype=float)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all():
        raise ValueError('Region bounds must be finite.')
    # XY image centres are (x+.5,y+.5), spectral planes are at channel k.
    offset = np.array([.5, .5, 0.])
    low = np.maximum(0, np.ceil(bounds[0]-offset-1e-6)).astype(int)
    high = np.minimum(np.array(shape[::-1]), np.floor(bounds[1]-offset+1e-6)+1).astype(int)
    if np.any(high-low < [2, 2, 1]):
        raise ValueError('The region must overlap at least two spatial pixels in each direction and one spectral channel.')
    return low, high


def plane(hdu, original, low, high, channel):
    indices = iter((channel, slice(int(low[1]), int(high[1])), slice(int(low[0]), int(high[0]))))
    selection = tuple(0 if len(original) > 3 and n == 1 else next(indices) for n in original)
    return np.asarray(hdu.section[selection], dtype=float)


def extract(path, bounds, scaling, level, budget):
    """One actual threshold per region, shared by every channel.

    Two bounded passes avoid loading the full cube and retain FITS physical
    scaling/BLANK handling. NaNs and infinities are holes, never zero padding.
    """
    if not math.isfinite(level): raise ValueError('Enter a finite renzogram level.')
    if scaling == 'NORMALISED' and not 0 <= level <= 1:
        raise ValueError('A normalised level must lie between 0 and 1.')
    with open_analysis(path, memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        hdu = hdus[meta['hdu']]
        low, high = extent(bounds, meta['shape'])
        minimum, maximum = math.inf, -math.inf
        for channel in range(int(low[2]), int(high[2])):
            data = plane(hdu, meta['original_shape'], low, high, channel)
            finite = data[np.isfinite(data)]
            if finite.size:
                minimum = min(minimum, float(finite.min()))
                maximum = max(maximum, float(finite.max()))
        if not math.isfinite(minimum): raise ValueError('The region contains no finite data.')
        if maximum == minimum: raise ValueError('The region contains constant data, with no contour crossings.')
        actual = minimum+level*(maximum-minimum) if scaling == 'NORMALISED' else level
        channels = []
        count = 0
        for channel in range(int(low[2]), int(high[2])):
            data = plane(hdu, meta['original_shape'], low, high, channel)
            valid = np.isfinite(data)
            paths = []
            for points in find_contours(np.where(valid, data, np.nan), actual, mask=valid):
                if len(points) < 2: continue
                closed = bool(np.array_equal(points[0], points[-1]))
                if closed: points = points[:-1]
                # Four bevel vertices per control point (resolution zero).
                count += 4*len(points)
                budget([count])
                xy = points[:, ::-1] + low[:2] + .5
                paths.append((xy, closed))
            if paths: channels.append((channel, paths))
    if not channels: raise ValueError('No contours cross this level within the region. Previous maps retained.')
    return dict(channels=channels, minimum=minimum, maximum=maximum, level=actual,
                low=low.tolist(), high=high.tolist(), shape=meta['shape'],
                units=str(hdu.header.get('BUNIT', '')).strip(), vertices=count)


def fraction(channel, limits):
    lo, hi = limits
    return float(np.clip((channel-lo)/(hi-lo), 0, 1)) if hi > lo else .5
