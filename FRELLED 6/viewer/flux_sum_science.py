"""Channel-streamed regional sums, using the accepted Analysis FITS header."""
from pathlib import Path
import math
import re

import numpy as np
from astropy import units as u
from astropy.wcs.utils import proj_plane_pixel_area

from . import coordinates, maps_science
from .fits_headers import open_analysis, current
from .fits_metadata import _cube_metadata


def beam_factors(source):
    """Gaussian and elliptical top-hat beam areas in spatial pixels."""
    major, minor = (float(source.header.get(key, 0)) for key in ('BMAJ', 'BMIN'))
    if not np.isfinite([major, minor]).all() or min(major, minor) <= 0:
        raise ValueError('Beam correction needs positive finite "BMAJ" and "BMIN" in degrees. Use "Edit FITS header".')
    if source.celestial is None:
        raise ValueError('Beam correction needs a valid celestial WCS and angular pixel scales.')
    sky = source.celestial.celestial
    area = abs(float(proj_plane_pixel_area(sky)))
    area *= u.Unit(sky.wcs.cunit[0]).to(u.deg) * u.Unit(sky.wcs.cunit[1]).to(u.deg)
    if not math.isfinite(area) or area <= 0:
        raise ValueError('Beam correction needs a positive finite spatial pixel area.')
    # The WCS determinant handles rectangular, rotated and skewed pixels.
    gaussian = math.pi * major * minor / (4 * math.log(2) * area)
    tophat = math.pi * major * minor / (4 * area)
    if not np.isfinite([gaussian, tophat]).all():
        raise ValueError('Beam area cannot be represented with these header values.')
    return dict(major_deg=major, minor_deg=minor, pixel_area_deg2=area,
                gaussian_pixels=gaussian, tophat_pixels=tophat,
                pixel_area_model='WCS projection plane at reference pixel')


def cloud_indices(points, shape):
    """Nearest voxel, unique by membership. Inputs are native zero-based x,y,z."""
    points = np.asarray(points, dtype=float).reshape(-1, 3)
    finite = np.isfinite(points).all(axis=1)
    rounded = np.rint(points[finite])
    valid = ((rounded >= 0) & (rounded < np.asarray(shape[::-1]))).all(axis=1)
    indices = rounded[valid].astype(np.int64)
    unique = np.unique(indices, axis=0)
    return unique, dict(vertices=len(points), skipped_vertices=int(len(points)-len(indices)),
                        duplicate_vertices=int(len(indices)-len(unique)))


def extract(path, bounds=None, indices=None, rest='1420.40575 MHz', convention='DEFAULT',
            *, threshold=None, return_indices=False, budget=None):
    """Sum a bounding box or a supplied unique voxel set without loading the cube.

    Widths are measured at channel boundaries in the Analysis spectral coordinate.
    Invalid intensities are excluded. Beam correction is unavailable rather than
    silently substituting a telescope or a default beam when metadata is missing.
    A threshold selects finite values strictly above that level. With
    return_indices, also return their original x,y,z indices for an editable map,
    checking the optional voxel budget as each channel is selected.
    """
    path = Path(path).resolve()
    if threshold is not None and (not np.isfinite(threshold) or indices is not None):
        raise ValueError('Threshold summation needs a finite level and a bounding box.')
    if return_indices and threshold is None:
        raise ValueError('Returning selected voxels needs a threshold.')
    selected = []
    source = coordinates.Source(path, rest, convention)
    header_token = current(path)
    warnings = []
    beam = None
    try:
        beam = beam_factors(coordinates.Source(path, rest, 'DEFAULT') if convention == 'PIXELS' else source)
    except (ValueError, TypeError, u.UnitsError) as exc:
        warnings.append(str(exc))
    if source.spec_wcs is None:
        warnings.append('Spectral WCS unavailable. The integral uses channel units.')
    unit = str(source.header.get('BUNIT', '')).strip()
    spectral_unit = source.spec_unit if source.spec_wcs is not None else None
    normal_unit = unit or 'unspecified data unit'
    beam_required = True
    try:
        standard_unit = re.sub(r'\bbeam\b', 'beam', re.sub(r'jy', 'Jy', unit, flags=re.I), flags=re.I)
        parsed = u.Unit(standard_unit) if unit else None
        if parsed is not None and parsed.is_equivalent(u.Jy/u.beam):
            normal_unit = str(parsed*u.beam)
        elif parsed is not None and (parsed.is_equivalent(u.Jy) or (parsed*u.pix).is_equivalent(u.Jy)):
            beam_required = False
            normal_unit = str(parsed*u.pix) if (parsed*u.pix).is_equivalent(u.Jy) else str(parsed)
            warnings.append('BUNIT is flux density per pixel. The spectral integral is already a total flux, so no beam division is applied.')
        elif parsed is not None and parsed.is_equivalent(u.K):
            warnings.append('Brightness temperature is beam-normalised in K. No Jy conversion is assumed.')
        else:
            warnings.append('BUNIT is not a recognised flux-density or temperature unit. Beam-normalised values retain the declared data unit, with no Jy assumption.')
    except (ValueError, TypeError, u.UnitsError):
        warnings.append('BUNIT is not a recognised unit. Beam-normalised values retain the declared data unit, with no Jy assumption.')
    raw = integral = 0.
    count = finite_count = invalid_widths = 0
    minimum, maximum = math.inf, -math.inf
    with open_analysis(path, mode='readonly', memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        hdu = hdus[meta['hdu']]
        if any(str(hdu.header.get('EXTNAME', '')).upper() == 'BEAMS' for hdu in hdus):
            beam = None
            warnings.append('A per-channel "BEAMS" table is present. Constant-header beam correction is unavailable for this cube.')
        if indices is None:
            low, high = maps_science.extent(bounds, meta['shape'])
            channels = range(int(low[2]), int(high[2]))
        else:
            indices, edits = cloud_indices(indices, meta['shape'])
            if not len(indices):
                raise ValueError('The point cloud contains no voxels inside the Analysis cube.')
            indices = indices[np.argsort(indices[:, 2], kind='stable')]
            channels, starts = np.unique(indices[:, 2], return_index=True)
            stops = np.r_[starts[1:], len(indices)]
        for position, channel in enumerate(channels):
            if indices is not None:
                subset = indices[starts[position]:stops[position]]
                low = subset.min(axis=0)
                high = subset.max(axis=0)+1
            values = maps_science.plane(hdu, meta['original_shape'], low, high, int(channel))
            before = maps_science.spectral_grid(source, low, high, float(channel)-.5)
            after = maps_science.spectral_grid(source, low, high, float(channel)+.5)
            width = np.abs(after-before)
            if indices is not None:
                y, x = subset[:, 1]-low[1], subset[:, 0]-low[0]
                values = values[y, x]
                if np.ndim(width): width = width[y, x]
            elif threshold is not None:
                keep = np.isfinite(values) & (values > threshold)
                if return_indices:
                    y, x = np.nonzero(keep)
                    selected.append(np.column_stack((x+low[0], y+low[1], np.full(len(x), channel))).astype(np.int64))
                    if budget: budget([count+len(x)])
                values = values[keep]
                if np.ndim(width): width = width[keep]
            valid = np.isfinite(values)
            good_width = np.isfinite(width) & (width > 0)
            raw += float(np.sum(values[valid], dtype=np.float64))
            integral += float(np.sum(np.where(valid & good_width, values*width, 0.), dtype=np.float64))
            count += values.size
            finite_count += int(valid.sum())
            invalid_widths += int(np.count_nonzero(valid & ~good_width))
            if valid.any():
                minimum = min(minimum, float(values[valid].min()))
                maximum = max(maximum, float(values[valid].max()))
    if not finite_count and threshold is not None:
        raise ValueError('No finite Analysis voxels lie above the isosurface level within the parent region bounding box.')
    if not finite_count:
        raise ValueError('The selected voxels contain no finite Analysis data.')
    if invalid_widths:
        raise ValueError(f'{invalid_widths} finite voxel(s) have invalid spectral widths. Check the Analysis coordinates.')
    if not np.isfinite([raw, integral]).all():
        raise ValueError('The sum exceeds the representable numerical range.')
    stat = path.stat()
    if (stat.st_size, stat.st_mtime_ns) != tuple(source.identity[1:]) or current(path) != header_token:
        raise ValueError('Analysis FITS or accepted header changed during summation. Calculate again.')
    result = dict(raw_sum=raw, spectral_integral=integral, voxel_count=count,
                  finite_voxels=finite_count, nonfinite_voxels=count-finite_count,
                  minimum=minimum, maximum=maximum, mean=raw/finite_count,
                  input_unit=unit or 'unspecified data unit',
                  integral_unit=maps_science.unit_text(unit or 'unspecified data unit', spectral_unit, True),
                  normalised_unit=maps_science.unit_text(normal_unit, spectral_unit, True),
                  gaussian_integral=integral/beam['gaussian_pixels'] if beam and beam_required else None,
                  tophat_integral=integral/beam['tophat_pixels'] if beam and beam_required else None,
                  total_flux=integral if not beam_required else None,
                  beam=beam, warnings=warnings, source_identity=list(source.identity),
                  spectral_title=source.spec_title, bounds=bounds)
    if threshold is not None:
        result['isosurface_level'] = float(threshold)
        result['selection'] = 'Finite Analysis values strictly above the isosurface level within the parent region bounding box'
    return (result, np.concatenate(selected)) if return_indices else result
