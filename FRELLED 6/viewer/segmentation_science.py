"""Region-bounded surfaces for categorical FITS segmentation cubes."""
import numpy as np
from astropy.io import fits
from .fits_headers import open_analysis
from scipy.ndimage import find_objects
from skimage.measure import marching_cubes

from .fits_metadata import _cube_metadata


def extent(bounds, shape):
    bounds = np.asarray(bounds, dtype=float)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all():
        raise ValueError('Region bounds must be finite.')
    offset = np.array([.5, .5, 0.])
    low = np.maximum(0, np.ceil(bounds[0] - offset - 1e-6)).astype(int)
    high = np.minimum(np.array(shape[::-1]), np.floor(bounds[1] - offset + 1e-6) + 1).astype(int)
    if np.any(high <= low):
        raise ValueError('The region contains no mask voxels inside the FITS cube.')
    return low, high


def read_region(hdu, meta, bounds):
    low, high = extent(bounds, meta['shape'])
    indices = iter((slice(int(low[2]), int(high[2])),
                    slice(int(low[1]), int(high[1])),
                    slice(int(low[0]), int(high[0]))))
    selection = tuple(0 if len(meta['original_shape']) > 3 and n == 1 else next(indices)
                      for n in meta['original_shape'])
    data = np.asarray(hdu.section[selection])
    if data.ndim != 3:
        raise ValueError('The segmentation FITS image must have three non-singleton axes.')
    valid = np.isfinite(data) & (data != 0)
    return low, high, data, valid


def mask_ids(data, valid):
    return np.unique(data[valid])


def preview(path, bounds_list):
    """Count candidate objects before construction, including repeated IDs in regions."""
    with open_analysis(path, memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        hdu = hdus[meta['hdu']]
        counts = []
        for bounds in bounds_list:
            _, _, data, valid = read_region(hdu, meta, bounds)
            counts.append(len(mask_ids(data, valid)))
    return counts, meta['shape']


def extract(path, bounds, budget):
    with open_analysis(path, memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        low, high, data, valid = read_region(hdus[meta['hdu']], meta, bounds)
        ids = mask_ids(data, valid)
        if not len(ids):
            raise ValueError('The region contains no nonzero finite mask IDs. Previous maps retained.')
        # Dense temporary labels let scipy find each sparse mask's bounding box.
        labels = np.zeros(data.shape, dtype=np.int32)
        labels[valid] = np.searchsorted(ids, data[valid]).astype(np.int32) + 1
        boxes = find_objects(labels, max_label=len(ids))
        surfaces = []
        total = 0
        for index, (mask_id, box) in enumerate(zip(ids, boxes), 1):
            if box is None:
                continue
            binary = np.pad((labels[box] == index).astype(np.float32), 1)
            vertices, faces, _, _ = marching_cubes(binary, level=.5, allow_degenerate=False)
            total += len(vertices)
            budget([total])
            origin = np.array([axis.start for axis in box], dtype=float)
            # skimage uses (channel, Dec, RA); Blender uses (RA, channel, Dec).
            absolute = vertices - 1 + origin + low[[2, 1, 0]]
            xyz = np.column_stack((absolute[:, 2] + .5, absolute[:, 0], absolute[:, 1] + .5))
            surfaces.append((mask_id.item(), xyz, faces[:, ::-1].copy()))
    return dict(surfaces=surfaces, vertices=total, low=low.tolist(), high=high.tolist(),
                shape=meta['shape'])
