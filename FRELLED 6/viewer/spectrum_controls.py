"""Pure request adapter for saved Blender spectral controls (no bpy imports)."""
import ast
import math
import numpy as np
from . import coordinates
from .spectrum_science import SpectralAxis
from .spectrum_baseline import hanning_coefficients


def pair(values, label):
    a = np.asarray(values, dtype=float)
    if a.shape != (2,) or not np.isfinite(a).all() or a[0] >= a[1]:
        raise ValueError(label+' needs two finite limits, minimum below maximum.')
    return a.tolist()


def manual_masks(text):
    if not text.strip():
        return []
    if len(text) > 20000:
        raise ValueError('Manual masks are too long.')
    try:
        values = ast.literal_eval('['+text+']')
        # Accept both the advertised pairs and an outer list of pairs.
        if len(values) == 1 and isinstance(values[0], (list, tuple)) and values[0] and isinstance(values[0][0], (list, tuple)):
            values = values[0]
        if any(not isinstance(v, (list, tuple)) or any(type(n) not in (int, float) for n in v) for v in values):
            raise ValueError('Mask limits must be numbers.')
        return [pair(v, 'Each manual mask') for v in values]
    except (ValueError, TypeError, SyntaxError, RecursionError):
        raise ValueError('Use finite mask pairs such as [500, 700], [1500, 1723].') from None


class AnalysisAxis(SpectralAxis):
    """Use the Analysis coordinate engine, including its rest value and units.

    SpectralAxis.selection still provides the audited channel endpoint rules.
    Geometry's spectral coordinate is already zero based (no half-pixel shift).
    """
    def __init__(self, path, settings):
        self.source = coordinates.Source(path, settings['rest'], settings['convention'])
        self.channel = settings['convention'] in ('PIXELS', 'CHANNEL')
        self.one_based = settings['convention'] == 'CHANNEL'
        if not self.channel and self.source.inverse_spectral is None:
            raise ValueError('Analysis spectral coordinates must be separable and invertible.')
        kinds = {'FELO': 'VOPT', 'VELO': 'VRAD', 'RELATIVISTIC': 'VELO', 'FREQ': 'FREQ', 'REDSHIFT': 'ZOPT'}
        self.kind = ('CHANNEL' if self.one_based else 'PIXEL') if self.channel else (
            kinds.get(settings['convention']) or self.source.spec_wcs.wcs.ctype[self.source.spec_wcs.wcs.spec][:4])
        self.unit = ('channel' if self.one_based else 'pixel') if self.channel else str(self.source.spec_unit).replace(' ', '') or 'dimensionless'

    def values(self, channels):
        channels = np.asarray(channels, dtype=float)
        if self.channel:
            return (channels if self.one_based else channels-1).astype(np.float32)
        points = np.zeros((len(channels), 3)); points[:, 2] = channels-1
        return self.source.evaluate(points)[:, 2].astype(np.float32)

    def pixels(self, values):
        values = np.asarray(values, dtype=float)
        if self.channel:
            return values if self.one_based else values+1
        return np.asarray(self.source.spectral_pixels(values))+1


def validate(settings):
    manual_masks(settings['manual_masks'])
    hanning_coefficients(settings['hanning'])
    from .spectrum_snr import pre_hanning_coefficients
    pre_hanning_coefficients(settings.get('pre_hanning', 0))
    width = settings['width']
    if width < 0 or int(width) != width or (width and width % 2 != 1):
        raise ValueError('Width must be zero or a positive odd integer.')
    if not settings['x_auto']:
        if settings['symmetric']:
            if not math.isfinite(settings['x_half']) or settings['x_half'] <= 0:
                raise ValueError('X half-width must be positive.')
        else:
            pair([settings['x_min'], settings['x_max']], 'X range')
    if not settings['profile_auto']:
        pair([settings['profile_min'], settings['profile_max']], 'Profile')
    if not settings['y_auto']:
        pair([settings['y_min'], settings['y_max']], 'Y range')
    if not math.isfinite(settings['margin']) or settings['margin'] < 0:
        raise ValueError('Profile exclusion margin must be finite and nonnegative.')
    if not math.isfinite(settings['position_tolerance']) or settings['position_tolerance'] <= 0:
        raise ValueError('Position tolerance must be positive.')


def overlaps(triangles, lower, upper, minimum=0.):
    """Intersect the projected mesh with the extraction rectangle, not its AABB.

    Clipping individual triangles also handles concave/disconnected footprints.
    With a positive minimum, the clipped footprint must span that many pixels
    in both directions. Combine triangles before measuring the footprint.
    """
    points = []
    for triangle in triangles:
        polygon = [np.asarray(p, dtype=float) for p in triangle]
        for axis, bound, sign in ((0, lower[0], 1), (0, upper[0], -1),
                                  (1, lower[1], 1), (1, upper[1], -1)):
            clipped = []
            for a, b in zip(polygon, polygon[1:]+polygon[:1]):
                ia, ib = sign*(a[axis]-bound) >= -1e-9, sign*(b[axis]-bound) >= -1e-9
                if ia:
                    clipped.append(a)
                if ia != ib:
                    clipped.append(a+(b-a)*(bound-a[axis])/(b[axis]-a[axis]))
            polygon = clipped
            if not polygon:
                break
        if polygon:
            points.extend(polygon)
    if not points:
        return False
    return bool(np.all(np.ptp(np.asarray(points), axis=0) >= minimum-1e-9))


def fitted_location(result):
    """Accepted sky fit plus maximised W50 systemic coordinate, in cube pixels."""
    if result['status'] != 'complete' or not result.get('position_fit', {}).get('accepted'):
        raise ValueError('This result has no accepted fitted position.')
    width = result.get('measurements', {}).get('widths', {}).get('maximised', {}).get('50', {})
    if not width.get('available') or not math.isfinite(width.get('centre', float('nan'))):
        raise ValueError('The maximised W50 line centre is unavailable. Run an analysis with measurable W50 crossings first.')
    request = result['request']
    if not request.get('analysis_coordinates'):
        raise ValueError('Run this analysis again to record its Analysis coordinate settings.')
    axis = AnalysisAxis(request['source'], request['analysis_coordinates'])
    channel = float(axis.pixels([width['centre']])[0])-1
    position = [*result['position_fit']['attempted_position_zero_based'], channel]
    if not np.isfinite(position).all():
        raise ValueError('The fitted position cannot be converted to finite cube coordinates.')
    return position


def build_request(snapshot, target):
    s = snapshot['settings']; validate(s)
    axis_settings = dict(rest=snapshot['rest'], convention=snapshot['convention'])
    if s['x_axis'] != 'DEFAULT':
        axis_settings['convention'] = s['x_axis']
    axis = AnalysisAxis(snapshot['source'], axis_settings)
    # Display geometry has axes (longitude, latitude, channel). The viewer does
    # not represent a spectral-first FITS geometry, so fail rather than swap it.
    source = axis.source
    if source.full is not None and [source.full.wcs.lng, source.full.wcs.lat, source.full.wcs.spec] != source.retained:
        raise ValueError('The spectral analysis cube axes must be longitude, latitude, then spectral coordinate.')
    bounds = np.asarray(target['bounds'], dtype=float)
    centre = np.asarray(target.get('centre', bounds.mean(axis=0)), dtype=float)
    widths = [s['width']]*2 if s['width'] else [max(1, int(math.floor(v+1e-7))) for v in np.diff(bounds, axis=0)[0, :2]]
    widths = [v if v % 2 else v-1 for v in widths]
    position = centre[:2]-.5
    rounded = np.floor(position+1.5)-1
    lower = np.maximum(0, rounded-np.asarray(widths)//2)
    upper = np.minimum(np.asarray(source.shape[::-1][:2])-1, rounded+np.asarray(widths)//2)+1
    profile = sorted(axis.values(bounds[:, 2]+1).astype(float).tolist()) if s['profile_auto'] else pair([s['profile_min'], s['profile_max']], 'Profile')
    velocity = None
    def velocity_axis():
        nonlocal velocity
        if velocity is None:
            velocity_kinds = {'VOPT': 'FELO', 'VRAD': 'VELO', 'VELO': 'RELATIVISTIC'}
            native_kind = (source.full.wcs.ctype[source.full.wcs.spec][:4]
                           if source.full is not None and source.full.wcs.spec >= 0 else '')
            convention = (velocity_kinds.get(axis.kind) or
                          (snapshot['convention'] if snapshot['convention'] in ('FELO', 'VELO', 'RELATIVISTIC') else None) or
                          velocity_kinds.get(native_kind) or 'FELO')
            velocity = AnalysisAxis(snapshot['source'], dict(rest=snapshot['rest'],
                convention=convention))
        return velocity
    def expanded(values, margin):
        if margin == 0:
            return sorted(map(float, values))
        v = velocity_axis()
        ends = sorted(v.values(axis.pixels(values)).astype(float))
        return sorted(axis.values(v.pixels([ends[0]-margin, ends[1]+margin])).astype(float).tolist())
    if s['x_auto']:
        v = velocity_axis()
        midpoint = float(v.values([centre[2]+1])[0])
        x_range = sorted(axis.values(v.pixels([midpoint-2000., midpoint+2000.])).astype(float).tolist())
    elif s['symmetric']:
        midpoint = float(axis.values([centre[2]+1])[0])
        x_range = [midpoint-s['x_half'], midpoint+s['x_half']]
    else:
        x_range = [s['x_min'], s['x_max']]
    masks = manual_masks(s['manual_masks']); contributors = []
    if s['mask_auto']:
        for other in snapshot['all_regions']:
            if other['id'] == target['id'] or other.get('shape') == 'WHOLE_CUBE':
                continue
            if overlaps(other['triangles'], lower, upper, minimum=3.):
                masks.append(sorted(axis.values(np.asarray(other['bounds'])[:, 2]+1).astype(float).tolist()))
                contributors.append(other['name'])
    if s['exclude_profile']:
        masks.append(expanded(profile, s['margin']))
    convention = {'DEFAULT': 'default', 'CHANNEL': 'channel', 'PIXELS': 'pixel', 'FELO': 'optical',
                  'VELO': 'radio', 'RELATIVISTIC': 'relativistic', 'FREQ': 'frequency', 'REDSHIFT': 'redshift'}[axis_settings['convention']]
    request = dict(source=snapshot['source'], name=target['name'], position=position.tolist(), widths=widths,
        header_override=snapshot.get('header_override'),
        convention=convention, analysis_coordinates=axis_settings, weighting=s['weighting'],
        spectral_range=x_range, profile=profile, masks=masks, hanning=s['hanning'], pre_hanning=s.get('pre_hanning', 0),
        baseline_enabled=s['baseline_enabled'], baseline_degree=s['baseline_degree'],
        subtract_for_display=s['subtract'], position_fit=s['position_fit'], position_tolerance=s['position_tolerance'],
        plot=dict(comment=s['comment'], ylim=None if s['y_auto'] else [s['y_min'], s['y_max']]))
    return request, dict(coordinate_unit=axis.unit, automatic_mask_regions=contributors,
                         region_id=target['id'], region_bounds=target['bounds'])
