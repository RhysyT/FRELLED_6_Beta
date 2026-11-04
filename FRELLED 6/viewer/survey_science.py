"""Survey footprint/WCS construction. No Blender or network dependencies."""
import math
import numpy as np
from astropy.wcs import WCS
from . import coordinates
from .survey_catalog import MAX_SIDE


def celestial(path):
    header, meta, identity = coordinates.read_header(path)
    w = WCS(header)
    if len(meta['original_shape']) != 3 or w.pixel_n_dim != 3 or not w.has_celestial:
        raise ValueError('Survey maps currently need a three-axis Analysis FITS with celestial WCS.')
    sky_axes = [w.wcs.lng, w.wcs.lat]
    if any(w.axis_correlation_matrix[axis,2] for axis in sky_axes):
        raise ValueError('Sky coordinates depend on spectral position. This WCS is not supported for survey maps.')
    sky = w.celestial
    if sky.pixel_n_dim != 2 or sky.has_distortion:
        raise ValueError('Distorted celestial WCS is not yet supported for survey maps.')
    # Celestial extraction must retain the displayed X/Y pixel axes.
    if not all(any(w.axis_correlation_matrix[axis,j] for axis in sky_axes) for j in (0,1)):
        raise ValueError('Survey maps require sky coordinates on the first two FITS axes.')
    return sky, identity


def sampling(wcs, lower, upper):
    x,y = np.meshgrid(np.linspace(lower[0]-.5,upper[0]-.5,9),
                      np.linspace(lower[1]-.5,upper[1]-.5,9))
    p = wcs.pixel_to_world(x,y)
    scales = [np.asarray(p.separation(wcs.pixel_to_world(x+.01,y)).arcsec)/.01,
              np.asarray(p.separation(wcs.pixel_to_world(x,y+.01)).arcsec)/.01]
    result = np.array([np.min(v) for v in scales])
    if not np.isfinite(result).all() or np.any(result <= 0):
        raise ValueError('The selected region crosses an invalid celestial projection.')
    return result


def grid(path, bounds, pixel_arcsec, max_side=MAX_SIDE):
    """Map output pixel boundaries exactly onto the region's XY boundaries.

    Pixel centres follow the existing XY half-pixel convention. Only footprints
    smaller than one native pixel are padded, symmetrically, to avoid oversampling.
    """
    if not math.isfinite(pixel_arcsec) or pixel_arcsec <= 0:
        raise ValueError('Survey sampling must be positive and finite.')
    w, identity = celestial(path)
    bounds = np.asarray(bounds,dtype=float)
    if bounds.shape != (2,3) or not np.isfinite(bounds).all() or np.any(bounds[1] <= bounds[0]):
        raise ValueError('Survey maps need finite, nonzero region extents.')
    low, high = bounds[0,:2].copy(), bounds[1,:2].copy()
    centre = (low+high)/2
    scale = sampling(w,low,high)
    # A small margin absorbs finite-difference/roundoff error in the native floor.
    extent = np.maximum(high-low, pixel_arcsec*1.00001/scale)
    low,high = centre-extent/2,centre+extent/2
    scale = sampling(w,low,high)
    extent = np.maximum(extent,pixel_arcsec*1.00001/scale)
    low,high = centre-extent/2,centre+extent/2
    count = np.maximum(1,np.floor(extent*scale/(pixel_arcsec*1.00001))).astype(np.int64)
    factor = max(1.,float(max(count))/max_side) if max_side else 1.
    count = np.maximum(1,np.floor(count/factor)).astype(int)
    step = extent/count
    target = w.deepcopy()
    matrix = w.pixel_scale_matrix @ np.diag(step)
    if target.wcs.has_cd(): del target.wcs.cd
    target.wcs.pc = matrix
    target.wcs.cdelt = [1.,1.]
    target.wcs.crpix = (w.wcs.crpix-low-.5)/step+.5
    header = dict(target.to_header(relax=True))
    header.update(NAXIS=2,NAXIS1=int(count[0]),NAXIS2=int(count[1]))
    # Verify corners, edges and interior independently of header construction.
    xx,yy = np.meshgrid(np.linspace(-.5,count[0]-.5,9),np.linspace(-.5,count[1]-.5,9))
    sx,sy = low[0]+(xx+.5)*step[0]-.5, low[1]+(yy+.5)*step[1]-.5
    sky = w.pixel_to_world(sx,sy)
    ox,oy = target.world_to_pixel(sky)
    error = float(np.max(np.hypot(ox-xx,oy-yy)))
    if not math.isfinite(error) or error > .1:
        raise ValueError('Survey footprint cannot be aligned within 0.1 image pixel.')
    return dict(wcs=header, width=int(count[0]),height=int(count[1]),
                bounds=[[*low,float(bounds[0,2])],[*high,float(bounds[1,2])]],
                requested_bounds=bounds.tolist(), pixel_arcsec=(step*scale).tolist(),
                minimum_pixel_arcsec=pixel_arcsec, alignment_error_pixels=error,
                identity=list(identity), padded=bool(np.any(extent > bounds[1,:2]-bounds[0,:2]+1e-8)))
