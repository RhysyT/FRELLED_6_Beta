"""Contours of integrated and peak flux maps in FITS pixel coordinates."""
import numpy as np
from skimage.measure import find_contours

from . import isosurface_science, maps_science


PRODUCTS = {'FLUX_CONTOURS': 'FLUX', 'PEAK_CONTOURS': 'PEAK'}


def extract(path, bounds, key, props, budget, rest, convention):
    result = maps_science.extract(path, bounds, PRODUCTS[key], rest, convention)
    data = result.pop('data')
    if min(data.shape) < 2:
        raise ValueError('Contours need at least two spatial pixels in each direction.')
    levels = isosurface_science.levels(props, result['minimum'], result['maximum'], 'contour')
    low = result['low']
    finite = np.isfinite(data)
    span = result['maximum'] - result['minimum']
    if span <= 0:
        raise ValueError('The map has constant flux, with no contour crossings.')
    # skimage uses float32 internally. Scale first so small physical flux
    # differences remain distinct next to a large offset.
    scaled = np.where(finite, (data-result['minimum'])/span, np.nan).astype(np.float32)
    contours = []
    count = 0
    for level in levels:
        fraction = (level-result['minimum'])/span
        if not 0 < fraction < 1:
            continue
        paths = []
        for points in find_contours(scaled, fraction, mask=finite):
            if len(points) < 2:
                continue
            closed = bool(np.array_equal(points[0], points[-1]))
            if closed:
                points = points[:-1]
            count += 4*len(points)
            budget([count])
            paths.append((points[:, ::-1] + low[:2] + .5, closed))
        if paths:
            contours.append((float(level), paths))
    if not contours:
        raise ValueError('No contours cross the selected levels within the region. Previous maps retained.')
    result.update(product=key, contours=contours, vertices=count)
    return result
