"""Centred angular/physical sky offsets and low-redshift Hubble distances."""
from itertools import product
import math

import numpy as np
from astropy import units as u
from astropy.constants import c

UNITS = {'pc': 1., 'kpc': 1e3, 'Mpc': 1e6, 'Gpc': 1e9}
ANGULAR_UNITS = {'arcsec': math.pi/648000, 'arcmin': math.pi/10800, 'deg': math.pi/180}


def settings(props):
    return {key: getattr(props, key) for key in
            ('distance', 'distance_unit', 'use_systemic', 'hubble')}


def distance_pc(source, centre, options):
    """D = cz/H0, independent of the selected spectral display convention."""
    if not options['use_systemic']:
        distance = float(options['distance'])*UNITS[options['distance_unit']]
    else:
        hubble = float(options['hubble'])
        if not math.isfinite(hubble) or hubble <= 0:
            raise ValueError('H0 must be positive, in km/s/Mpc.')
        from .coordinates import Source, OFFSETS
        spectral = Source(source.identity[0], str(source.rest), 'FREQ', source.sky)
        if spectral.spec_wcs is None:
            raise ValueError('"Systemic" requires a spectral WCS. Enter a distance instead.')
        # Use the same centre convention as the default XY axes.
        frequency = spectral.evaluate([centre-OFFSETS['XY']])[0, 2]*spectral.spec_unit
        redshift = source.rest.to_value(u.Hz)/frequency.to_value(u.Hz)-1
        distance = c.to_value(u.km/u.s)*redshift/hubble*1e6
        if not math.isfinite(distance) or distance <= 0:
            raise ValueError('The centre gives no positive Hubble distance. Turn off "Systemic" and enter a distance.')
    if not math.isfinite(distance) or distance <= 0:
        raise ValueError('Enter a positive distance for physical axes.')
    return float(distance)


class OffsetSource:
    """Adapt only spatial coordinates. Spectral values/inversion stay untouched."""
    offset_coordinates = True

    def __init__(self, source, lower, upper, options=None):
        from .coordinates import Source, OFFSETS
        self.base = source
        self.spatial = source if source.celestial is not None else Source(
            source.identity[0], str(source.rest), 'DEFAULT', source.sky)
        self.celestial = self.spatial.celestial
        if self.celestial is None:
            raise ValueError('Offset axes require a celestial WCS in the Analysis FITS file.')
        self.centre = (lower+upper)/2
        self.distance = distance_pc(source, self.centre, options) if options is not None else 1.
        self.units = UNITS if options is not None else ANGULAR_UNITS
        self.frame = self.spatial.frame if source.sky == 'NATIVE' else (
            'icrs' if source.sky == 'ICRS' else 'galactic')
        self.spatial.sky_titles()
        self.equatorial = self.spatial.equatorial
        self.unit = next(iter(self.units))
        # Choose one common unit for both spatial axes and all projections.
        corners = np.array(list(product(*zip(lower, upper))))
        extent = 0.
        for offset in OFFSETS.values():
            self.set_projection(offset)
            offsets = self.evaluate(corners-offset)[:, :2]
            if not np.isfinite(offsets).all():
                raise ValueError('Sky coordinates are undefined on this axes boundary.')
            extent = max(extent, float(np.max(np.abs(offsets))))
        # evaluate() above uses the smallest unit. Convert back before choosing.
        extent *= self.units[self.unit]
        self.unit = next((unit for unit in reversed(self.units) if extent >= self.units[unit]), self.unit)
        self.metadata = dict(offset_unit=self.unit, centre=self.centre.tolist(),
                             method='sky-offset radians')
        if options is not None:
            self.metadata.update(options, distance_pc=self.distance, method='sky-offset radians times distance')

    def __getattr__(self, key):
        return getattr(self.base, key)

    def set_projection(self, offset):
        sky = self.spatial.evaluate([self.centre-offset])[0, :2]
        if not np.isfinite(sky).all():
            raise ValueError('Sky coordinates are undefined at this axes centre.')
        # Same spherical rotation as an unrotated SkyOffsetFrame. Cache its
        # basis once per projection instead of constructing/translating frames
        # for every scalar tick-solver evaluation.
        lon, lat = np.deg2rad(sky)
        slon, clon, slat, clat = math.sin(lon), math.cos(lon), math.sin(lat), math.cos(lat)
        self._rotation = np.array(((clat*clon, clat*slon, slat),
                                   (-slon, clon, 0.),
                                   (-slat*clon, -slat*slon, clat)))

    def sky_titles(self):
        names = ('RA offset', 'Dec offset') if self.equatorial else ('Longitude offset', 'Latitude offset')
        return [name+' ['+self.unit+']' for name in names]

    def evaluate(self, points):
        values = self.base.evaluate(points)
        sky = values[:, :2].copy() if self.spatial is self.base else self.spatial.evaluate(points)[:, :2]
        valid = np.isfinite(sky).all(axis=1) & (np.abs(sky[:, 1]) <= 90)
        values[:, :2] = np.nan
        if valid.any():
            lon, lat = np.deg2rad(sky[valid]).T
            xyz = np.column_stack((np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)))
            x, y, z = (xyz @ self._rotation.T).T
            offsets = np.column_stack((np.arctan2(y, x), np.arctan2(z, np.hypot(x, y))))
            values[valid, :2] = offsets*self.distance/self.units[self.unit]
        return values


class PhysicalSource(OffsetSource):
    def __init__(self, source, lower, upper, options):
        super().__init__(source, lower, upper, options)


class AngularSource(OffsetSource):
    pass
