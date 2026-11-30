"""World-coordinate transfer between displayed regions and a spectral cube."""
from pathlib import Path
import numpy as np
from astropy.wcs.utils import pixel_to_pixel
from . import coordinates


class CubeTransform:
    def __init__(self, reference, destination, rest):
        self.same = Path(reference).resolve() == Path(destination).resolve()
        if self.same:
            return
        self.wcs = []
        for path in (reference, destination):
            source = coordinates.Source(path, rest, 'FREQ')
            if source.celestial is None or source.freq_wcs is None:
                raise ValueError('Both FITS cubes need sky and spectral coordinates to transfer regions.')
            wcs = source.freq_wcs
            if [wcs.wcs.lng, wcs.wcs.lat, wcs.wcs.spec] != source.retained:
                raise ValueError('Cube axes must be longitude, latitude, then spectral coordinate.')
            self.wcs.append(wcs.sub([i+1 for i in source.retained]))

    def pixels(self, points):
        points = np.asarray(points, dtype=float).reshape(-1, 3)
        if self.same:
            return points.copy()
        result = np.column_stack(pixel_to_pixel(*self.wcs, *points.T))
        if not np.isfinite(result).all():
            raise ValueError('Region coordinates cannot be transferred to the spectral cube.')
        returned = np.column_stack(pixel_to_pixel(*self.wcs[::-1], *result.T))
        if not np.allclose(returned, points, rtol=0, atol=1e-4):
            raise ValueError('Region coordinates could not be transferred reliably to the spectral cube.')
        return result

    def geometry(self, points):
        # Geometry uses spatial pixel edges, and zero-based channel centres.
        offset = np.array([.5, .5, 0.])
        return self.pixels(np.asarray(points)-offset)+offset
