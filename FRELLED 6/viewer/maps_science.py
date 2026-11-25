"""Numerical integrated, peak, moment-1 and moment-2 region maps.

This module has no Blender dependency. Maps include spatial pixels overlapping
the region and spectral channels whose centres lie inside it.
"""
from pathlib import Path
import math

import numpy as np
from astropy import units as u
from astropy.io import fits
from .fits_headers import open_analysis

from . import coordinates
from .fits_metadata import _cube_metadata

PRODUCTS = {'FLUX', 'PEAK', 'MOMENT1', 'MOMENT2'}


def extent(bounds, shape, *, spatial_overlap=False):
    bounds = np.asarray(bounds, dtype=float)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all():
        raise ValueError('Region bounds must be finite.')
    offset = np.array([.5, .5, 0.])
    low = np.maximum(0, np.ceil(bounds[0]-offset-1e-6)).astype(int)
    high = np.minimum(np.array(shape[::-1]),
                      np.floor(bounds[1]-offset+1e-6).astype(int)+1)
    if spatial_overlap:
        # Include edge pixels so a clipped display face can fill fractional
        # regions without stretching, repeating or resampling the FITS image.
        low[:2] = np.maximum(0, np.floor(bounds[0, :2])).astype(int)
        high[:2] = np.minimum(np.array(shape[::-1])[:2],
                             np.ceil(bounds[1, :2])).astype(int)
    if np.any(high-low < 1):
        raise ValueError('The region must overlap at least one cube pixel on every axis.')
    return low, high


def plane(hdu, original, low, high, channel):
    indices = iter((channel, slice(int(low[1]), int(high[1])),
                    slice(int(low[0]), int(high[0]))))
    selection = tuple(0 if len(original) > 3 and n == 1 else next(indices)
                      for n in original)
    return np.asarray(hdu.section[selection], dtype=np.float64)


def spectral_grid(source, low, high, channel):
    target = source.freq_wcs if source.freq_wcs is not None else source.spec_wcs
    if target is not None:
        correlated = list(np.flatnonzero(target.axis_correlation_matrix[target.wcs.spec]))
        if correlated == [source.retained[2]]:
            return float(source.evaluate([[0., 0., channel]])[0, 2])
    yy, xx = np.mgrid[int(low[1]):int(high[1]), int(low[0]):int(high[0])]
    points = np.column_stack((xx.ravel(), yy.ravel(),
                              np.full(xx.size, channel, dtype=float)))
    return source.evaluate(points)[:, 2].reshape(xx.shape)


def unit_text(data_unit, spectral_unit, integrated=False):
    spectral = 'channel' if spectral_unit is None else str(spectral_unit).replace(' ', '')
    data = str(data_unit or '').strip()
    if not integrated:
        return spectral if data_unit is None else data
    if not data:
        return spectral
    if spectral == 'channel':
        return data+' channel'
    try:
        return str(u.Unit(data) * spectral_unit)
    except (ValueError, TypeError, u.UnitsError):
        return data+' '+spectral


def extract(path, bounds, product, rest='1420.40575 MHz', convention='DEFAULT'):
    """Calculate one map without loading the complete FITS cube.

    Moment weights include the absolute spectral channel width.  This reduces
    to the legacy formula on a linear axis and remains correct on nonlinear
    spectral axes.  Negative intensities retain their signed weights.
    """
    if product not in PRODUCTS:
        raise ValueError('Unknown scientific map product: '+str(product))
    path = Path(path).resolve()
    source = coordinates.Source(path, rest, convention)
    spectral_unit = source.spec_unit if source.spec_wcs is not None else None
    with open_analysis(path, mode='readonly', memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        hdu = hdus[meta['hdu']]
        low, high = extent(bounds, meta['shape'], spatial_overlap=True)
        shape = (int(high[1]-low[1]), int(high[0]-low[0]))
        count = np.zeros(shape, dtype=np.int32)
        if product == 'PEAK':
            output = np.full(shape, -np.inf)
        else:
            sum_w = np.zeros(shape, dtype=np.float64)
            sum_wv = np.zeros(shape, dtype=np.float64) if product in ('MOMENT1', 'MOMENT2') else None
            sum_wv2 = np.zeros(shape, dtype=np.float64) if product == 'MOMENT2' else None
        for channel in range(int(low[2]), int(high[2])):
            intensity = plane(hdu, meta['original_shape'], low, high, channel)
            if product == 'PEAK':
                valid = np.isfinite(intensity)
                output[valid] = np.maximum(output[valid], intensity[valid])
                count[valid] += 1
                continue
            centre = spectral_grid(source, low, high, channel)
            before = spectral_grid(source, low, high, channel-.5)
            after = spectral_grid(source, low, high, channel+.5)
            width = np.abs(after-before)
            valid = np.isfinite(intensity) & np.isfinite(centre) & np.isfinite(width) & (width > 0)
            weight = np.where(valid, intensity*width, 0.)
            sum_w += weight
            count[valid] += 1
            if product in ('MOMENT1', 'MOMENT2'):
                sum_wv += np.where(valid, weight*centre, 0.)
            if product == 'MOMENT2':
                sum_wv2 += np.where(valid, weight*centre*centre, 0.)
        if product == 'FLUX':
            output = sum_w
            valid = count > 0
        elif product == 'PEAK':
            valid = count > 0
        else:
            valid = (count > 0) & np.isfinite(sum_w) & (sum_w != 0)
            output = np.full(shape, np.nan)
            mean = np.full(shape, np.nan)
            np.divide(sum_wv, sum_w, out=mean, where=valid)
            if product == 'MOMENT1':
                output = mean
            else:
                variance = np.full(shape, np.nan)
                np.divide(sum_wv2, sum_w, out=variance, where=valid)
                variance -= mean*mean
                scale = np.maximum(np.abs(variance), np.abs(mean*mean))
                variance[(variance < 0) & (variance >= -64*np.finfo(float).eps*scale)] = 0
                valid &= variance >= 0
                output[valid] = np.sqrt(variance[valid])
        output = np.where(valid & np.isfinite(output), output, np.nan)
        finite = output[np.isfinite(output)]
        if not finite.size:
            raise ValueError('The selected region produces no finite map pixels.')
        minimum, maximum = float(finite.min()), float(finite.max())
        p05, p95 = (float(v) for v in np.percentile(finite, [5, 95]))
        bunit = str(hdu.header.get('BUNIT', '')).strip()
    current = path.stat()
    if (current.st_size, current.st_mtime_ns) != tuple(source.identity[1:]):
        raise ValueError('Analysis FITS changed while calculating the map; generate again.')
    units = (unit_text(bunit, spectral_unit, True) if product == 'FLUX' else
             unit_text(None, spectral_unit) if product in ('MOMENT1', 'MOMENT2') else bunit)
    return dict(data=output, low=low.tolist(), high=high.tolist(),
                bounds=np.asarray(bounds, dtype=float).tolist(), shape=meta['shape'],
                minimum=minimum, maximum=maximum, percentile05=p05, percentile95=p95,
                units=units, source_identity=list(source.identity),
                spectral_title=source.spec_title, product=product)
