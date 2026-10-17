"""Finite-data marching-cubes extraction in FRELLED pixel coordinates."""
import math
import numpy as np
from astropy.io import fits
from .fits_headers import open_analysis
from skimage.measure import marching_cubes
from .fits_metadata import _cube_metadata
from .renzogram_science import extent, plane


def levels(props, minimum, maximum, noun='isosurface'):
    low, high = float(props.minimum), float(props.maximum)
    if props.scaling == 'NORMALISED':
        if not 0 <= low <= 1 or not 0 <= high <= 1:
            raise ValueError('Normalised minimum and maximum must lie between 0 and 1.')
    descending = noun == 'contour' and props.spacing == 'MULTIPLY' and high < low
    if high < low and not descending: raise ValueError('Maximum must be at least Minimum.')
    if high == low: values = [low]
    elif props.spacing == 'ADD':
        step = float(props.step)
        if not math.isfinite(step) or step <= 0: raise ValueError('Step must be finite and positive.')
        # Blender stores FloatProperty values as float32; retain an endpoint
        # reached by a nominal exact number of steps (e.g. .2, .5, .8).
        count = int(math.floor((high-low)/step+1e-6))+1
        if count > 4096: raise ValueError(f'Too many {noun} levels. Increase "Step".')
        values = [low+i*step for i in range(count)]
    else:
        factor = float(props.factor)
        if descending:
            if not math.isfinite(factor) or not 0 < factor < 1 or high <= 0:
                raise ValueError('Descending contours need positive endpoints and a Factor between 0 and 1.')
        elif not math.isfinite(factor) or factor <= 1 or low <= 0:
            raise ValueError('Multiply needs a positive Minimum and a Factor greater than 1.')
        values = []
        value = low
        while (value >= high*(1-1e-10) if descending else value <= high*(1+1e-10)):
            values.append(value)
            if len(values) > 4096: raise ValueError(f'Too many {noun} levels. Move "Factor" further from 1.')
            value *= factor
    result = [minimum+v*(maximum-minimum) if props.scaling == 'NORMALISED' else v for v in values]
    return list(dict.fromkeys(result))


def extract(path, bounds, props, budget):
    with open_analysis(path, memmap=False) as hdus:
        meta = _cube_metadata(hdus)
        hdu = hdus[meta['hdu']]
        low, high = extent(bounds, meta['shape'])
        if high[2]-low[2] < 2:
            raise ValueError('Isosurfaces need at least two spectral channels inside the region.')
        cube = np.stack([plane(hdu,meta['original_shape'],low,high,k)
                         for k in range(int(low[2]),int(high[2]))]).astype(np.float64)
        finite = np.isfinite(cube)
        if not finite.any(): raise ValueError('The region contains no finite data.')
        minimum = float(cube[finite].min()); maximum = float(cube[finite].max())
        if maximum == minimum: raise ValueError('The region contains constant data, with no surface crossings.')
        wanted = levels(props,minimum,maximum)
        surfaces = []; count = 0
        # Normalise before skimage's float32 conversion, retaining small flux
        # differences even when FITS values have a large physical offset.
        safe = np.where(finite,(cube-minimum)/(maximum-minimum),0).astype(np.float32)
        for level in wanted:
            if not minimum < level < maximum: continue
            try:
                vertices, faces, _, _ = marching_cubes(safe,level=(level-minimum)/(maximum-minimum),mask=finite,allow_degenerate=False)
            except (ValueError,RuntimeError):
                continue
            if not len(vertices) or not len(faces): continue
            count += len(vertices); budget([count])
            # skimage returns (channel, Dec, RA); Blender uses (RA, channel, Dec).
            xyz = np.column_stack((vertices[:,2]+low[0]+.5,
                                   vertices[:,0]+low[2],vertices[:,1]+low[1]+.5))
            # The axis permutation has odd parity, so reverse each face.
            surfaces.append((float(level),xyz,faces[:,::-1].copy()))
        if not surfaces:
            raise ValueError('No surfaces cross the selected levels within the region. Previous maps retained.')
        return dict(surfaces=surfaces,minimum=minimum,maximum=maximum,
                    low=low.tolist(),high=high.tolist(),vertices=count,
                    units=str(hdu.header.get('BUNIT','')).strip())
