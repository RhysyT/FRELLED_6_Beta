"""Header-only scientific axes. This module deliberately has no Blender dependency."""
from itertools import product
from pathlib import Path
import math
import warnings

import numpy as np
from astropy import units as u
from astropy.coordinates import Angle, SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import wcs_to_celestial_frame
from scipy.optimize import brentq

from .fits_metadata import _cube_metadata
from . import fits_headers

VERSION = 5
OFFSETS = {'XY': np.array([.5, .5, 0.]), 'XZ': np.array([.5, 0., .5]),
           'ZY': np.array([0., .5, .5])}
CONVENTIONS = {'FELO': ('Optical velocity', u.doppler_optical),
               'VELO': ('Radio velocity', u.doppler_radio),
               'RELATIVISTIC': ('Relativistic velocity', u.doppler_relativistic)}


def frequency(text):
    try:
        value = u.Quantity(text)
        hz = float(value.to_value(u.Hz))
        if not math.isfinite(hz) or hz <= 0:
            raise ValueError()
        return value
    except (ValueError, TypeError, u.UnitsError):
        raise ValueError('Enter a positive rest frequency with units, for example 1.4 GHz.') from None


def header_rest(header):
    for key in ('RESTFRQ', 'RESTFREQ', 'FREQ0'):
        try:
            value = float(header[key])
            if math.isfinite(value) and value > 0:
                return value
        except (KeyError, ValueError, TypeError):
            pass
    try:
        value = float(header['RESTWAV'])
        if math.isfinite(value) and value > 0:
            return (value*u.m).to_value(u.Hz, equivalencies=u.spectral())
    except (KeyError, ValueError, TypeError):
        pass
    return None


def read_header(path, *, use_edits=True):
    path = Path(path).resolve()
    before = path.stat()
    reader = fits_headers.open_analysis if use_edits else fits.open
    with reader(path, mode='readonly', memmap=True, do_not_scale_image_data=True) as hdus:
        meta = _cube_metadata(hdus)
        header = hdus[meta['hdu']].header.copy()
    return header, meta, (str(path), before.st_size, before.st_mtime_ns)


def rest_text(hz):
    unit = u.GHz if hz >= 1e10 else u.MHz
    return f'{(hz*u.Hz).to_value(unit):.11g} {unit}'


class Source:
    """Retain singleton pixel axes at index zero instead of dropping WCS information."""
    def __init__(self, path, rest, convention='DEFAULT', sky='NATIVE'):
        self.header, self.meta, self.identity = read_header(path)
        self.shape = self.meta['shape']
        self.extent = np.array(self.shape[::-1], dtype=float)
        original = self.meta['original_shape'][::-1]
        self.retained = [i for i, n in enumerate(original) if len(original) <= 3 or n != 1]
        self.rest = frequency(rest)
        # Offset selections configure axes, while other analysis tasks still
        # require absolute sky coordinates in the native FITS frame.
        self.convention = convention
        self.sky = 'NATIVE' if sky in ('PHYSICAL', 'ANGULAR') else sky
        self.warnings = []
        self.full = self.celestial = self.spec_wcs = self.freq_wcs = None
        self.inverse_spectral = None
        self.frame = None
        self.spec_unit = self.rest.unit
        self.spec_title = 'Z [pixels]'
        if convention == 'PIXELS':
            return
        # FELO's nonlinear algorithm can require a rest value at WCS construction,
        # before a later conversion is possible. Supplement only this memory copy.
        self.wcs_header = self.header.copy()
        original_rest = header_rest(self.header)
        self.wcs_header['RESTFRQ'] = original_rest or self.rest.to_value(u.Hz)
        if original_rest is None:
            self.warnings.append('Header has no rest frequency; the editable value is used where required.')
        # Unit/projection repairs are WCSLIB's in-memory interpretation only.
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            from .fits_warnings import suppress_repairs
            suppress_repairs()
            try:
                with fits_headers.open_analysis(path, mode='readonly', memmap=True, do_not_scale_image_data=True) as hdus:
                    self.full = WCS(self.wcs_header, fobj=hdus)
            except Exception as exc:
                self.warnings.append(f'Full WCS unavailable: {exc}')
        from . import diagnostics
        for notice in caught:
            if diagnostics._quiet(notice.message, notice.category):
                # The capture above bypasses the diagnostic handler. Relay routine
                # repairs after restoring it, rather than publishing axes notices.
                warnings.showwarning(notice.message, notice.category, notice.filename,
                                     notice.lineno, line=notice.line)
            else:
                self.warnings.append(str(notice.message))
        if self.full is not None and self.full.has_celestial:
            self.celestial = self.full
            self.cel_axes = None
        else:
            try:
                self.cel_axes = self.retained[:2]
                self.celestial = WCS(self.wcs_header, naxis=[i+1 for i in self.cel_axes])
                if not self.celestial.has_celestial:
                    self.celestial = None
            except Exception:
                self.celestial = None
        if self.celestial is not None:
            try:
                self.frame = wcs_to_celestial_frame(self.celestial)
            except Exception:
                self.celestial = None
        if self.celestial is None:
            self.warnings.append('Sky WCS unavailable; X and Y use pixels.')
        try:
            self.spec_axes = None
            self.spec_wcs = self.full
            if self.spec_wcs is None or not self.spec_wcs.has_spectral:
                self.spec_axes = [self.retained[2]]
                self.spec_wcs = WCS(self.wcs_header, naxis=[self.spec_axes[0]+1])
            if not self.spec_wcs.has_spectral:
                raise ValueError('No recognised spectral coordinate in the header')
            idx = self.spec_wcs.wcs.spec
            native = self.spec_wcs.wcs.ctype[idx][:4]
            self.native_unit = u.Unit(self.spec_wcs.wcs.cunit[idx] or u.one)
            if convention == 'DEFAULT':
                if self.native_unit.is_equivalent(u.m/u.s):
                    self.spec_unit = u.km/u.s
                    title = {'VOPT': 'Optical velocity', 'VRAD': 'Radio velocity',
                             'VELO': 'Relativistic velocity'}.get(native, native)
                elif self.native_unit.is_equivalent(u.Hz):
                    title = 'Frequency'
                else:
                    self.spec_unit = self.native_unit
                    title = {'ZOPT': 'Redshift', 'BETA': 'Beta', 'WAVE': 'Wavelength',
                             'AWAV': 'Air wavelength'}.get(native, native)
            else:
                self.freq_wcs = self.spec_wcs.deepcopy()
                if not (self.freq_wcs.wcs.restfrq > 0 or self.freq_wcs.wcs.restwav > 0):
                    self.freq_wcs.wcs.restfrq = header_rest(self.header) or self.rest.to_value(u.Hz)
                self.freq_wcs.wcs.sptr('FREQ-???')
                self.freq_wcs.wcs.set()
                if convention in CONVENTIONS:
                    title, _ = CONVENTIONS[convention]
                    self.spec_unit = u.km/u.s
                elif convention == 'REDSHIFT':
                    title, self.spec_unit = 'Redshift', u.one
                else:
                    title = 'Frequency'
            suffix = f' [{str(self.spec_unit).replace(" ", "")}]' if self.spec_unit != u.one else ''
            self.spec_title = title + suffix
            try:
                target_wcs = self.freq_wcs if self.freq_wcs is not None else self.spec_wcs
                if self.spec_axes == [self.retained[2]]:
                    self.inverse_spectral = target_wcs
                elif list(np.flatnonzero(target_wcs.axis_correlation_matrix[target_wcs.wcs.spec])) == [self.retained[2]]:
                    self.inverse_spectral = target_wcs.sub(['spectral'])
            except Exception:
                pass  # A coupled axis uses the bounded boundary solver instead.
        except Exception as exc:
            self.spec_wcs = self.freq_wcs = None
            self.warnings.append(f'Spectral WCS unavailable; channel pixels used: {exc}')

    def pixels(self, points, wcs, axes=None):
        points = np.asarray(points, dtype=float).reshape(-1, 3)
        full = np.zeros((len(points), max(len(self.meta['original_shape']),
                                         self.full.pixel_n_dim if self.full is not None else 0)))
        full[:, self.retained] = points
        return full[:, axes] if axes is not None else full[:, :wcs.pixel_n_dim]

    def evaluate(self, points):
        points = np.asarray(points, dtype=float).reshape(-1, 3)
        result = points.copy()
        if self.celestial is not None:
            w = self.celestial
            values = w.all_pix2world(self.pixels(points, w, self.cel_axes), 0)
            lon, lat = values[:, w.wcs.lng], values[:, w.wcs.lat]
            if self.sky != 'NATIVE':
                valid = np.isfinite(lon) & np.isfinite(lat) & (np.abs(lat) <= 90)
                out = np.full((len(points), 2), np.nan)
                if valid.any():
                    sky = SkyCoord(lon[valid]*u.deg, lat[valid]*u.deg, frame=self.frame)
                    sky = sky.transform_to('icrs' if self.sky == 'ICRS' else 'galactic')
                    out[valid] = np.column_stack((sky.spherical.lon.deg, sky.spherical.lat.deg))
                lon, lat = out.T
            result[:, 0], result[:, 1] = lon, lat
        if self.spec_wcs is not None:
            w = self.freq_wcs if self.freq_wcs is not None else self.spec_wcs
            values = w.all_pix2world(self.pixels(points, w, self.spec_axes), 0)[:, w.wcs.spec]
            if self.convention == 'DEFAULT':
                result[:, 2] = (values*self.native_unit).to_value(self.spec_unit)
            elif self.convention == 'REDSHIFT':
                with np.errstate(divide='ignore', invalid='ignore'):
                    result[:, 2] = self.rest.to_value(u.Hz)/values - 1
            elif self.convention in CONVENTIONS:
                result[:, 2] = (values*u.Hz).to_value(self.spec_unit,
                    equivalencies=CONVENTIONS[self.convention][1](self.rest))
            else:
                result[:, 2] = (values*u.Hz).to_value(self.spec_unit)
        return result

    def sky_titles(self):
        if self.celestial is None:
            return ['X [pixels]', 'Y [pixels]']
        frame = self.frame.name if self.sky == 'NATIVE' else self.sky.lower()
        equatorial = frame not in ('galactic', 'galacticlsr') and hasattr(
            SkyCoord(0*u.deg, 0*u.deg, frame=self.frame if self.sky == 'NATIVE' else frame), 'ra')
        self.equatorial = equatorial
        # Familiar display shorthand only: ICRS transformations remain exact.
        label = 'J2000' if frame == 'icrs' else frame.upper()
        if self.sky == 'NATIVE' and hasattr(self.frame, 'equinox'):
            label += ' ' + str(self.frame.equinox)
            if frame == 'fk5' and self.frame.equinox.jyear == 2000:
                label = 'J2000'
        return [f'RA [{label}]' if equatorial else f'Longitude [{label}]',
                f'Dec [{label}]' if equatorial else f'Latitude [{label}]']

    def spectral_pixels(self, targets):
        if self.inverse_spectral is None:
            return None
        values = np.asarray(targets)*self.spec_unit
        if self.convention == 'DEFAULT':
            values = values.to_value(self.native_unit)
        elif self.convention in CONVENTIONS:
            values = values.to_value(u.Hz, equivalencies=CONVENTIONS[self.convention][1](self.rest))
        elif self.convention == 'REDSHIFT':
            values = self.rest.to_value(u.Hz)/(1+values.value)
        else:
            values = values.to_value(u.Hz)
        return self.inverse_spectral.all_world2pix(np.asarray(values).reshape(-1,1),0)[:,0]


def nice_step(span, angular=False, hours=False, pixels=False):
    target = max(abs(float(span))/5, 1e-14)
    if angular:
        # Degrees, or degrees corresponding to seconds/minutes/hours of RA.
        scale = 15 if hours else 1
        choices = sorted({v*scale/3600 for v in (1, 2, 5, 10, 15, 20, 30)} |
                         {v*scale/60 for v in (1, 2, 5, 10, 15, 20, 30)} |
                         {v*scale for v in (1, 2, 5, 10, 15, 30, 45, 90)})
        if target >= choices[0]:
            return min(choices, key=lambda n: abs(math.log(n/target)))
        if hours:
            # Round sub-second RA intervals in time seconds, not degrees.
            target *= 3600/scale
            power = 10**math.floor(math.log10(target))
            return min((v*power for v in (1, 2, 5, 10)),
                       key=lambda n: abs(math.log(n/target)))*scale/3600
    power = 10**math.floor(math.log10(target))
    step = min((v*power for v in (1, 2, 2.5, 5, 10)), key=lambda n: abs(math.log(n/target)))
    return max(1., round(step)) if pixels else step


def label(value, step, angular=False, hours=False):
    if angular:
        unit = u.hourangle if hours else u.deg
        value = value % 360 if hours else value
        seconds = step*3600/(15 if hours else 1)
        decimals = (next((n for n in range(10) if math.isclose(seconds, round(seconds, n),
                         rel_tol=1e-9, abs_tol=1e-12)), 9) if hours and seconds < 1 else
                    max(0, min(9, int(math.ceil(-math.log10(seconds)))+1)))
        return Angle(value*u.deg).to_string(unit=unit, sep=':',
                                            precision=decimals, pad=True, alwayssign=not hours)
    if abs(value) < step*1e-7:
        value = 0.
    decimals = max(0, min(12, int(math.ceil(-math.log10(step)))+1))
    return f'{value:.{decimals}f}'.rstrip('0').rstrip('.') if decimals else f'{value:.0f}'


def unwrap(values):
    result = values.copy()
    finite = np.isfinite(result)
    indices = np.flatnonzero(finite)
    for part in np.split(indices, np.flatnonzero(np.diff(indices) > 1)+1):
        if len(part):
            result[part] = np.rad2deg(np.unwrap(np.deg2rad(result[part])))
    return result


def edge_values(source, start, end, offset, coordinate):
    """Refine the shared boundary sampling, never restart a scan for each tick."""
    samples = np.linspace(0, 1, 129)
    angular = coordinate == 0 and source.celestial is not None and not getattr(source, 'offset_coordinates', False)
    length = float(np.linalg.norm(end-start))
    for _ in range(6):
        values = source.evaluate(start + samples[:, None]*(end-start) - offset)[:, coordinate]
        if angular:
            values = unwrap(values)
        mids = (samples[:-1]+samples[1:])/2
        actual = source.evaluate(start + mids[:, None]*(end-start) - offset)[:, coordinate]
        average = (values[:-1]+values[1:])/2
        if angular:
            actual += 360*np.round((average-actual)/360)
        delta = np.abs(values[1:]-values[:-1])
        finite = np.isfinite(average) & np.isfinite(actual)
        # Refine curvature/extrema and boundaries of the finite projection domain.
        refine = (finite & (np.abs(actual-average) > np.maximum(delta*.03, 1e-12)))
        refine |= np.isfinite(values[:-1]) != np.isfinite(values[1:])
        refine &= np.diff(samples)*length > .002
        if not refine.any() or len(samples)+int(refine.sum()) > 8193:
            break
        samples = np.sort(np.concatenate((samples, mids[refine])))
    # Re-evaluate the final samples if the last pass inserted more midpoints.
    values = source.evaluate(start + samples[:, None]*(end-start) - offset)[:, coordinate]
    return samples, unwrap(values) if angular else values


def crossings(source, start, end, offset, coordinate, samples, values, step):
    finite = values[np.isfinite(values)]
    if not len(finite) or np.ptp(finite) < step*1e-10:
        return []
    lo, hi = min(finite), max(finite)
    if (hi-lo)/step > 2000:
        raise ValueError('Coordinate boundary has too many crossings; choose Pixels or another sky system.')
    targets = np.arange(math.ceil(lo/step-1e-10), math.floor(hi/step+1e-10)+1)*step
    length = float(np.linalg.norm(end-start))
    if coordinate == 2 and end[2] != start[2]:
        pixels = source.spectral_pixels(targets)
        if pixels is not None:
            output = []
            for value, pixel in zip(targets, pixels):
                t = (pixel+offset[2]-start[2])/(end[2]-start[2])
                if math.isfinite(t) and 0 <= t <= 1:
                    anchor = start+t*(end-start)
                    if abs(source.evaluate([anchor-offset])[0,2]-value) <= step*1e-6:
                        output.append((float(value), anchor))
            return output
    angular = coordinate == 0 and source.celestial is not None and not getattr(source, 'offset_coordinates', False)
    result = []
    for target in targets:
        intervals = np.flatnonzero(np.isfinite(values[:-1]) & np.isfinite(values[1:]) &
                                  (np.minimum(values[:-1], values[1:]) <= target) &
                                  (np.maximum(values[:-1], values[1:]) >= target))
        previous = None
        for i in intervals:
            # Never connect through a longitude branch cut or a projection jump.
            if angular and abs(values[i+1]-values[i]) >= 180:
                continue
            def residual(t):
                value = float(source.evaluate([start+t*(end-start)-offset])[0, coordinate])
                if angular:
                    value += 360*round((target-value)/360)
                return value-target
            try:
                t = brentq(residual, samples[i], samples[i+1], xtol=1e-8/max(length, 1), maxiter=64)
                # Reject a discontinuity masquerading as a root.
                slope = abs(values[i+1]-values[i])/max((samples[i+1]-samples[i])*length, 1e-12)
                if abs(residual(t)) > max(slope*1e-5, step*1e-9):
                    continue
            except (ValueError, RuntimeError):
                continue
            if previous is not None and abs(t-previous)*length < .001:
                continue
            previous = t
            result.append((float(target), start+t*(end-start)))
    return result


def build_model(path, rest='1420.40575 MHz', convention='DEFAULT', sky='NATIVE', bounds=None, projections=None, axes_to_build=None, physical=None, angular=False):
    source = Source(path, rest, convention, sky)
    lower, upper = (np.zeros(3), source.extent) if bounds is None else np.asarray(bounds, dtype=float)
    if lower.shape != (3,) or upper.shape != (3,) or not np.isfinite([lower, upper]).all() or np.any(upper <= lower):
        raise ValueError('Axes need finite, nonzero extents on all three axes.')
    if physical is not None:
        from .physical_axes import PhysicalSource
        source = PhysicalSource(source, lower, upper, physical)
    elif angular:
        from .physical_axes import AngularSource
        source = AngularSource(source, lower, upper)
    offsets = physical is not None or angular
    sky_titles = source.sky_titles()
    titles = sky_titles + [source.spec_title]
    models = {}
    for projection, offset in OFFSETS.items():
        if projections is not None and projection not in projections: continue
        if offsets:
            source.set_projection(offset)
        # Stable coordinate assignment for rotated/reprojected celestial frames.
        assignment = [0, 1, 2]
        if source.celestial is not None:
            centre = (lower+upper)/2-offset
            probes = np.array([centre, centre+[.01,0,0], centre+[0,.01,0]])
            values = source.evaluate(probes)[:, :2]
            delta = values[1:]-values[0]
            if not offsets:
                delta[:, 0] = (delta[:, 0]+180)%360-180
                delta[:, 0] *= math.cos(math.radians(values[0, 1]))
            if abs(delta[0,1]*delta[1,0]) > abs(delta[0,0]*delta[1,1]):
                assignment[:2] = [1, 0]
        edges = []
        for axis in range(3):
            if axes_to_build is not None and axis not in axes_to_build: continue
            others = [i for i in range(3) if i != axis]
            coordinate = assignment[axis]
            group = []
            for sides in product((0, 1), repeat=2):
                start = lower.copy()
                for other, side in zip(others, sides):
                    start[other] = upper[other] if side else lower[other]
                end = start.copy(); end[axis] = upper[axis]
                samples, values = edge_values(source, start, end, offset, coordinate)
                finite = values[np.isfinite(values)]
                group.append((start, end, sides, samples, values, np.ptp(finite) if len(finite) else 0))
            is_sky = coordinate < 2 and source.celestial is not None and not offsets
            is_pixel = (not is_sky and (coordinate < 2 or source.spec_wcs is None)
                        and not (offsets and coordinate < 2))
            hours = is_sky and coordinate == 0 and source.equatorial
            span = float(np.median([g[-1] for g in group if g[-1] > 0])) if any(g[-1] > 0 for g in group) else 1
            major = nice_step(span, is_sky, hours, is_pixel)
            minor = max(1., round(major/5)) if is_pixel else major/5
            if is_pixel and major % minor:
                minor = 1.
            for start, end, sides, samples, values, _ in group:
                ticks = []
                for value, anchor in crossings(source, start, end, offset, coordinate, samples, values, minor):
                    is_major = abs(value/major-round(value/major)) < 1e-6
                    ticks.append(dict(value=value, anchor=anchor.tolist(), major=is_major,
                        label=label(value % 360 if is_sky and coordinate == 0 else value, major, is_sky, hours) if is_major else ''))
                    if angular and coordinate < 2 and is_major and value > major*1e-7:
                        ticks[-1]['label'] = '+'+ticks[-1]['label']
                edges.append(dict(axis=axis, coordinate=coordinate, start=start.tolist(), end=end.tolist(),
                                  sides=list(sides), title=titles[coordinate], ticks=ticks, step=major))
        models[projection] = dict(edges=edges, assignment=assignment)
    stat = Path(source.identity[0]).stat()
    if (stat.st_size, stat.st_mtime_ns) != source.identity[1:]:
        raise ValueError('Analysis FITS changed while calculating axes; redraw again.')
    result = dict(version=VERSION, header_token=fits_headers.token(path), source=source.identity[0], identity=list(source.identity), shape=source.shape if bounds is None else (upper-lower)[::-1].tolist(),
                rest=rest, convention=convention, sky=sky, titles=titles,
                warnings=list(dict.fromkeys(source.warnings)), projections=models)
    if physical is not None:
        result['physical'] = source.metadata
    elif angular:
        result['angular'] = source.metadata
    return result
