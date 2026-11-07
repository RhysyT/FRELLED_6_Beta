"""M5 presentation of accepted results. Qt and Matplotlib are imported lazily.

No extraction, fitting or measurement takes place here. The worker owns results.
"""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from .spectrum_ages import product_name


@dataclass
class PlotOptions:
    comment: str = ''
    masks: bool = True
    profile: bool = True
    baseline: bool = True
    peak: bool = True
    widths: bool = True
    ylim: tuple | None = None
    histogram: bool = False
    title: bool = True
    legend: bool = True
    description: bool = True
    sexagesimal: bool = True
    internal_ticks: bool = False
    aspect_ratio: float | None = None  # Physical axes width / height. None fills the canvas.

    def __post_init__(self):
        if not isinstance(self.comment, str):
            raise ValueError('Plot comment must be text.')
        for key in ('masks', 'profile', 'baseline', 'peak', 'widths', 'histogram',
                    'title', 'legend', 'description', 'internal_ticks', 'sexagesimal'):
            if not isinstance(getattr(self, key), bool):
                raise ValueError(f'Plot {key} must be true or false.')
        if self.ylim is not None:
            values = np.asarray(self.ylim, dtype=float)
            if values.shape != (2,) or not np.isfinite(values).all() or values[0] >= values[1]:
                raise ValueError('Y limits need two finite values, minimum below maximum.')
            self.ylim = tuple(values.tolist())
        if self.aspect_ratio is not None:
            self.aspect_ratio = float(self.aspect_ratio)
            if not np.isfinite(self.aspect_ratio) or self.aspect_ratio <= 0:
                raise ValueError('Axes width/height must be a finite positive number.')


@dataclass
class PlotEntry:
    name: str
    result: object
    options: PlotOptions


def intensity_scale(result):
    """Stable display-only SI scaling for recognised flux-density/temperature units.

    Use the whole displayed spectrum, independent of zoom, limits and annotations.
    Unknown units retain their original values and spelling.
    """
    unit = result.metadata['intensity_unit']
    import re
    match = re.fullmatch(r'([pnuµμmkMGT]?)(Jy|K)(/(?:beam|pixel|pix|b))?', unit)
    if match is None:
        return 1., unit
    prefix, base, suffix = match.groups()
    powers = {'p': -12, 'n': -9, 'u': -6, 'µ': -6, 'μ': -6, 'm': -3,
              '': 0, 'k': 3, 'M': 6, 'G': 9, 'T': 12}
    native = 10.**powers[prefix]
    values = np.asarray(result.display)
    finite = np.abs(values[np.isfinite(values)])
    peak = float(np.max(finite))*native if len(finite) else 0.
    exponent = int(np.clip(3*np.floor(np.log10(peak)/3), -12, 12)) if peak else powers[prefix]
    prefixes = {-12: 'p', -9: 'n', -6: 'µ', -3: 'm', 0: '', 3: 'k', 6: 'M', 9: 'G', 12: 'T'}
    return 10.**(powers[prefix]-exponent), prefixes[exponent]+base+(suffix or '')


@lru_cache(maxsize=1)
def publication_font():
    from matplotlib.font_manager import FontProperties, findfont
    return findfont(FontProperties(family=['Times New Roman', 'DejaVu Serif']))


def options_from_payload(settings=None, legacy=None):
    """Native presentation settings override the equivalent historical settings."""
    legacy = legacy or {}
    defaults = dict(comment=legacy.get('comment', ''),
                    histogram='histo' in legacy.get('options', '').lower().split(','))
    yrange = legacy.get('yrange', '').strip()
    if yrange:
        values = tuple(float(v) for v in yrange.split(','))
        if values != (0., 0.):
            defaults['ylim'] = values
    defaults.update(settings or {})
    return PlotOptions(**defaults)


def automatic_y_limits(values):
    """Pad the eligible minimum by 10% of its range, retaining the upper rule."""
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    if not len(values):
        return (-.1, .1)
    median = float(np.median(values))
    sigma = 1.4826022185*float(np.median(np.abs(values-median)))
    reference_low = median-2*sigma
    low = float(np.min(values))
    high = float(np.max(values))
    epsilon = np.finfo(float).eps*max(abs(high), 1.)
    pad = max(abs(median)*.1, .1)
    # Preserve the accepted upper headroom, including its flat fallback.
    upper_span = high-reference_low
    upper = median+pad if upper_span <= epsilon else high+.1*upper_span
    span = high-low
    lower = low-pad if span <= epsilon else low-.1*span
    return lower, upper


def y_limit_channels(coordinates, request):
    """Exclude baseline masks, except the source profile, from automatic scaling."""
    x = np.asarray(coordinates, dtype=float)
    keep = np.ones(x.shape, dtype=bool)
    for interval in request['masks']:
        low, high = sorted(interval)
        keep &= (x < low) | (x > high)
    profile = request['profile']
    if profile is not None and tuple(profile) != (0, 0):
        low, high = sorted(profile)
        keep |= (x >= low) & (x <= high)
    limits = request.get('spectral_range')
    if limits is not None and any(limits):
        low, high = sorted(limits)
        keep &= (x >= low) & (x <= high)
    return keep & np.isfinite(x)


def position_description(result, sexagesimal=True):
    """Coordinates are presentation only, taken from the immutable analysis."""
    from astropy.coordinates import Angle, SkyCoord
    from astropy import units as u
    def formatted(position):
        if position is None:
            return 'unavailable'
        ra, dec = map(float, position)
        if sexagesimal:
            return (Angle(ra*u.deg).wrap_at(360*u.deg).to_string(unit=u.hourangle, sep=':', precision=2, pad=True)
                    +'  '+Angle(dec*u.deg).to_string(unit=u.deg, sep=':', precision=2, pad=True, alwayssign=True))
        return f'{ra % 360:.7f}°, {dec:+.7f}°'
    original = result.metadata.get('initial_sky_degrees')
    text = 'Original RA, Dec: '+formatted(original)
    if result.position_fit.get('enabled'):
        fitted = result.position_fit.get('physical', {}).get('sky_degrees') if result.position_fit.get('accepted') else None
        text += '    |    Fitted: '+formatted(fitted)
        separation = 'unavailable'
        if original is not None and fitted is not None:
            angle = SkyCoord(*original, unit=u.deg).separation(SkyCoord(*fitted, unit=u.deg))
            separation = (angle.to_string(unit=u.deg, sep=('°', '′', '″'), precision=2, pad=True)
                          if sexagesimal else f'{angle.degree:.7f}°')
        text += '\nSeparation: '+separation
    return text


def format_number(number, significant=4):
    """Readable grouped decimals, retaining the existing significant precision."""
    if number is None or not np.isfinite(number):
        return 'unavailable'
    if number and (abs(number) > 1_000_000 or abs(number) < .001):
        return f'{number:.{significant}g}'
    # Round to significant figures first, then expand without an exponent.
    from decimal import Decimal
    text = format(Decimal(f'{number:.{significant}g}'), ',f')
    return text.rstrip('0').rstrip('.') if '.' in text else text


def measurement_description(result):
    """Display the measured spectrum's properties, including unavailable values."""
    m = result.measurements
    def value(number, unit=''):
        if number is None or not np.isfinite(number):
            return 'unavailable'
        return format_number(number)+(' '+unit if unit else '')
    robust = m.get('robust_moments', {})
    widths = m.get('widths', {}).get('maximised', {})
    w50, w20 = widths.get('50', {}), widths.get('20', {})
    unit = m.get('coordinate_unit', '')
    snr = m.get('integrated_snr', {})
    return '\n'.join([
        'Total flux: '+value(robust.get('integral') if robust.get('available') else None, m.get('integral_unit', '')),
        'Peak S/N: '+value(m.get('peak_snr'))+'  |  Integrated S/N (ALFALFA): '+value(snr.get('value')),
        'Line centre (max): '+value(w50.get('centre') if w50.get('available') else None, unit),
        'W50 (max): '+value(w50.get('width') if w50.get('available') else None, unit)+
        '  |  W20 (max): '+value(w20.get('width') if w20.get('available') else None, unit)])


def draw_spectrum(figure, entry, options=None):
    """Return axes and labelled artist groups, without modifying any result."""
    result, name = entry.result, entry.name
    options = options or entry.options
    request, measurements = result.metadata['request'], result.measurements
    x, y = result.coordinates, result.display
    scale, display_unit = intensity_scale(result)
    y = y*scale
    figure.clear()
    ax = figure.add_subplot(111)
    groups = {key: [] for key in ('spectrum', 'masks', 'profile', 'baseline', 'peak', 'widths')}
    groups['spectrum'] = ax.plot(x, y, color='#182f49', linewidth=1.1,
        drawstyle='steps-mid' if options.histogram else 'default', label='Spectrum')
    if request['baseline_enabled']:
        base = np.zeros_like(x) if request['subtract_for_display'] else result.baseline
        groups['baseline'] = ax.plot(x, base*scale, color='#a85d16', linewidth=1.1,
                                     label='Baseline', visible=options.baseline)
    for interval in request['masks']:
        for bound in interval:
            groups['masks'].append(ax.axvline(bound, linestyle='--', color='#717171',
                linewidth=.9, visible=options.masks))
    profile = request['profile']
    if profile is not None and tuple(profile) != (0, 0):
        for bound in profile:
            groups['profile'].append(ax.axvline(bound, linestyle=':', color='#6c4894',
                linewidth=1.3, visible=options.profile))
    # MIRIAD adds the baseline at the outer crossing bracket for raw displays.
    # The residual measurements themselves are never changed.
    raw = request['baseline_enabled'] and not request['subtract_for_display']
    if measurements.get('available') and 'line_sign' in measurements:
        peak = measurements['maximum' if measurements['line_sign'] > 0 else 'minimum']
        offset = result.baseline[int(np.argmin(abs(x-peak['coordinate'])))] if raw else 0.
        groups['peak'] = ax.plot([peak['coordinate']], [(peak['value']+offset)*scale],
            marker='o', markersize=5, linestyle='none', color='#b1303d',
            label='Peak', visible=options.peak)
        for mode, marker in (('maximised', 'o'), ('minimised', 'x')):
            labelled = False
            for fraction in ('20', '50'):
                width = measurements.get('widths', {}).get(mode, {}).get(fraction, {})
                if not width.get('available'):
                    continue
                offsets = [result.baseline[measurements['profile_indices'][pair[0]]]
                           for pair in width['bracket_indices']] if raw else np.zeros(2)
                groups['widths'] += ax.plot(width['crossings'], (width['level']+np.asarray(offsets))*scale,
                    marker=marker, markersize=7, markerfacecolor='none', linestyle='none',
                    color='#287655' if mode == 'maximised' else '#b1303d',
                    label=('Widths '+mode) if not labelled else '_nolegend_', visible=options.widths)
                labelled = True
    comment = options.comment.strip()
    title = name if not comment or comment == 'Comments ?' else comment
    ax.set_title(title, fontsize=13, pad=14, visible=options.title)
    # Always identify the selected region, even when a custom comment is supplied.
    weighting = request['weighting'].capitalize()
    kind = result.metadata['spectral_type'].upper()
    label = {'CHANNEL': 'Channel', 'FREQ': 'Frequency', 'VRAD': 'Radio velocity',
             'VOPT': 'Optical velocity', 'FELO': 'Optical velocity',
             'VELO': 'Relativistic velocity'}.get(kind, 'Spectral coordinate')
    unit = result.metadata['coordinate_unit']
    ax.set_xlabel(f'{label} [{unit}]' if unit else label)
    ax.set_ylabel(f'Intensity [{display_unit}]')
    from matplotlib.ticker import AutoMinorLocator, NullFormatter, FuncFormatter
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(FuncFormatter(lambda value, position: format_number(value, significant=10)))
    ax.xaxis.set_minor_locator(AutoMinorLocator())
    ax.yaxis.set_minor_locator(AutoMinorLocator())
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.tick_params(which='both', direction='in' if options.internal_ticks else 'out', top=True, right=True)
    ax.tick_params(which='major', length=7)
    ax.tick_params(which='minor', length=4, labelbottom=False, labelleft=False)
    # Mask/profile lines must not expand the selected spectral range.
    limits = request.get('spectral_range')
    low, high = (sorted(map(float, limits)) if limits is not None and any(limits)
                 else (float(np.min(x)), float(np.max(x))))
    if low == high:
        low, high = low-.5, high+.5
    ax.set_xlim(low, high)
    # Annotation visibility must not change automatic Y limits either.
    ax.set_ylim(tuple(v*scale for v in options.ylim) if options.ylim else
                automatic_y_limits(y[y_limit_channels(x, request)]))
    handles = [artist for key in ('spectrum', 'baseline', 'peak', 'widths')
               for artist in groups[key] if artist.get_visible() and not artist.get_label().startswith('_')]
    # borderaxespad is measured in legend-font sizes. Allow for inward major
    # ticks, then a further gap equal to the minor tick length (all in points).
    legend_clearance = (7 if options.internal_ticks else 0)+4
    ax.legend(handles=handles, loc='best', fontsize=8, framealpha=1,
              borderaxespad=legend_clearance/8).set_visible(options.legend)
    from matplotlib.transforms import ScaledTranslation
    description_transform = ax.transAxes+ScaledTranslation(0, -56/72, figure.dpi_scale_trans)
    description = figure.text(0, 0, f'{name}  |  {weighting}  |  '+
        ('Baseline subtracted' if request['subtract_for_display'] and request['baseline_enabled']
         else 'Extracted spectrum')+'\n'+position_description(result, options.sexagesimal), fontsize=9, color='#555555', visible=options.description,
         transform=description_transform, ha='left', va='top')
    parameters = figure.text(1, 0, measurement_description(result), fontsize=9, color='#555555',
         visible=options.description, transform=description_transform, ha='right', va='top')
    figure.subplots_adjust(left=.12, right=.97, bottom=.25 if result.position_fit.get('enabled') else .22, top=.88)
    if options.aspect_ratio is not None:
        ax.set_box_aspect(1/options.aspect_ratio)
    # Keep font choices local to this figure, including scientific-notation offsets.
    from matplotlib.text import Text
    from matplotlib.font_manager import FontProperties
    for text in figure.findobj(match=Text):
        font = FontProperties(fname=publication_font(), size=text.get_fontsize())
        text.set_fontproperties(font)
    # Renderer-measured text widths choose side-by-side or stacked footnotes.
    # Recompute on Qt resizing, and before saves at a different output DPI.
    old_callback = getattr(figure, '_frelled_description_callback', None)
    if old_callback is not None:
        figure.canvas.mpl_disconnect(old_callback)
    def arrange_descriptions(event=None):
        if not options.description:
            return
        renderer = event.renderer if event is not None else figure.canvas.get_renderer()
        previous = (figure.subplotpars.bottom, parameters.get_transform().transform((1, 0)).tolist())
        for _ in range(3):
            ax.apply_aspect()
            parameters.set_transform(description_transform)
            dbox, pbox = description.get_window_extent(renderer), parameters.get_window_extent(renderer)
            stacked = dbox.x1+12*figure.dpi/72 > pbox.x0
            height_points = (dbox.height+pbox.height+8*figure.dpi/72 if stacked else max(dbox.height, pbox.height))*72/figure.dpi
            bottom = min(.60, max(.22, (56+height_points+14)/(figure.get_figheight()*72)))
            if abs(figure.subplotpars.bottom-bottom) > 1e-8:
                figure.subplots_adjust(bottom=bottom)
            ax.apply_aspect()
            if stacked:
                parameters.set_transform(ax.transAxes+ScaledTranslation(0, -(56+dbox.height*72/figure.dpi+8)/72, figure.dpi_scale_trans))
        current = (figure.subplotpars.bottom, parameters.get_transform().transform((1, 0)).tolist())
        if event is not None and previous != current and not figure.canvas.is_saving():
            figure.canvas.draw_idle()
    arrange_descriptions()
    figure._frelled_description_callback = figure.canvas.mpl_connect('draw_event', arrange_descriptions)
    return ax, groups


def make_figure(entry, options=None):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    figure = Figure(figsize=(10, 6), dpi=120)
    FigureCanvasAgg(figure)
    draw_spectrum(figure, entry, options)
    return figure


def save_figure(figure, path, *, overwrite=False):
    """Explicit format, exclusive creation by default, cleanup on write failure."""
    path = Path(path)
    formats = {'.png': 'png', '.ps': 'ps', '.pdf': 'pdf', '.svg': 'svg'}
    if path.suffix.lower() not in formats:
        raise ValueError('Choose PNG, Postscript (.ps), PDF or SVG.')
    # Render before opening the destination, preserving an existing file if rendering fails.
    from io import BytesIO
    buffer = BytesIO()
    figure.savefig(buffer, format=formats[path.suffix.lower()], dpi=150, facecolor='white')
    created = False
    try:
        with path.open('wb' if overwrite else 'xb') as stream:
            created = not overwrite
            stream.write(buffer.getvalue())
    except Exception:
        if created and path.exists():
            path.unlink()
        raise
    return str(path.resolve())


def automatic_plot(entry, mode, directory, output_name=None):
    if mode == 'none':
        return None  # No Matplotlib or Qt import, figure, backend, or output directory.
    if mode not in ('png', 'postscript'):
        raise ValueError('Automatic plot mode must be png, postscript or none.')
    name = product_name(output_name or entry.name)
    path = Path(directory)/(name+('.png' if mode == 'png' else '.ps'))
    if path.exists():
        raise FileExistsError('Plot already exists: '+str(path))
    figure = make_figure(entry)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        return save_figure(figure, path)
    finally:
        figure.clear()


def show_graphical(entries, directory):
    if not entries:
        return
    from .spectrum_plot_window import run_window
    run_window(entries, directory)
