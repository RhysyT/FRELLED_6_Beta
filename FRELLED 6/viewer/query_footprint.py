"""Exact import footprints, independent of browser query geometry and Blender."""
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord


def prepare(wcs, bounds, field, use_region):
    """Use a TAP polygon where safe and retain the exact local clipping rule.

    Straight pixel edges are great circles in undistorted TAN projections.
    Other projections retain the enclosing cone and are clipped in pixels.
    Explicit FOVs are rectangles in the centre's sky-offset frame. Their
    polygon encloses the slightly curved constant-latitude edges.
    """
    result = dict(field)
    if use_region:
        box = np.asarray(bounds, dtype=float)[:, :2] - .5
        result['pixel_bounds'] = box.tolist()
        if not all(ctype[5:8] == 'TAN' for ctype in wcs.wcs.ctype):
            return result
        low, high = box[0] - 1e-6, box[1] + 1e-6
        corners = wcs.pixel_to_world([low[0], high[0], high[0], low[0]],
                                     [low[1], low[1], high[1], high[1]]).icrs
    else:
        result['sky_rectangle'] = True
        centre = SkyCoord(field['ra']*u.deg, field['dec']*u.deg, frame='icrs')
        x, y = field['width']/2, field['height']/2
        corners = SkyCoord(lon=np.array([-x,x,x,-x])*u.deg,
                           lat=np.array([-y,-y,y,y])*u.deg,
                           frame=centre.skyoffset_frame()).icrs
    points = np.column_stack((corners.ra.deg, corners.dec.deg))
    if not np.isfinite(points).all():
        raise ValueError('The query footprint crosses an invalid sky projection.')
    # TAP implementations expect vertices ordered around the small interior.
    vectors = corners.cartesian.xyz.value.T
    if np.dot(np.cross(vectors, np.roll(vectors, -1, axis=0)).sum(axis=0), vectors.sum(axis=0)) < 0:
        points = points[::-1]
    result['polygon'] = points.tolist()
    return result


def filter_rows(rows, field, sky_wcs=None):
    if not rows or not ('pixel_bounds' in field or field.get('sky_rectangle')):
        return rows
    positions = np.array([[row['ra'], row['dec']] for row in rows], dtype=float)
    if not np.isfinite(positions).all():
        raise ValueError('Catalogue sky position is not finite.')
    sky = SkyCoord(positions[:,0]*u.deg, positions[:,1]*u.deg, frame='icrs')
    if 'pixel_bounds' in field:
        if sky_wcs is None:
            raise ValueError('The Analysis FITS WCS is needed to clip the catalogue footprint.')
        x, y = sky_wcs.world_to_pixel(sky)
        points = np.column_stack((x,y))
        low, high = np.asarray(field['pixel_bounds'])
        keep = np.isfinite(points).all(axis=1) & (points >= low-1e-7).all(axis=1) & (points <= high+1e-7).all(axis=1)
    else:
        centre = SkyCoord(field['ra']*u.deg, field['dec']*u.deg, frame='icrs')
        offset = sky.transform_to(centre.skyoffset_frame())
        keep = ((np.abs(offset.lon.wrap_at(180*u.deg).deg) <= field['width']/2+1e-10) &
                (np.abs(offset.lat.deg) <= field['height']/2+1e-10))
    return [row for row, inside in zip(rows, keep) if inside]
