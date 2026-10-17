"""AGES text products, independent of Blender and plotting.

Layout follows the immutable AGES fixtures and MiriadQuick/FullButton exports.
Fortran-style measurement fields follow supplied mbspect.for. The spectrum uses
the fixtures' newer (1PE12.5,3X,1PE18.9,3X,1PE12.5) layout. Never use the more
readable terminal formatter as this serialization contract.
"""
from dataclasses import asdict
import json
import math
from pathlib import Path
import re

import numpy as np


INPUT_KEYS = ('in', 'out', 'coord', 'width', 'xaxis', 'yaxis', 'xrange',
              'yrange', 'hann', 'order', 'options', 'profile', 'mask',
              'clip', 'device', 'log', 'comment')
AXIS_NAMES = {'CHANNEL': 'channel', 'VOPT': 'FELO', 'VRAD': 'VRAD',
              'VELO': 'VELO', 'FREQ': 'FREQ', 'PIXEL': 'pixel', 'ZOPT': 'ZOPT'}


def intensity_unit(metadata):
    return _line({'Jy/beam': 'Jy/b'}.get(metadata['intensity_unit'], metadata['intensity_unit']))


def spectral_name(result, parameters=None):
    if parameters is not None and parameters.get('xaxis', '').strip():
        return _line(parameters['xaxis'].strip())
    return AXIS_NAMES[result.metadata['spectral_type']]


def product_name(name):
    """Reject ambiguous/path-like names rather than silently renaming regions."""
    if (not isinstance(name, str) or not name or name in ('.', '..')
            or name[-1:] in (' ', '.') or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
            or name.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL',
                *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))}):
        raise ValueError('Region name is not a safe AGES filename.')
    return name


def _line(value):
    value = str(value)
    if any(ord(c) < 32 for c in value):
        raise ValueError('AGES text values must occupy a single line without control characters.')
    return value


def sexagesimal(sky, *, input_style=False):
    """Round with carry and preserve negative sub-degree declinations."""
    ra, dec = map(float, sky)
    # Integer hundredths make carry at 60 seconds/24 hours unambiguous.
    ra_ticks = round((ra % 360)/15*360000) % 8640000
    dec_ticks = round(abs(dec)*360000)
    def parts(ticks):
        degree, rest = divmod(ticks, 360000)
        minute, second = divmod(rest, 6000)
        return degree, minute, second/100
    hh, mm, ss = parts(ra_ticks)
    dd, dm, ds = parts(dec_ticks)
    negative = math.copysign(1, dec) < 0
    if input_style:
        sign = '-' if negative else ''
        degree = '00' if negative and dd == 0 else str(dd)
        return f'{hh}:{mm}:{ss},{sign}{degree}:{dm}:{ds}'
    return (f'{hh:02d}:{mm:02d}:{ss:05.2f}',
            f'{"-" if negative else "+"}{dd:02d}:{dm:02d}:{ds:05.2f}')


def input_parameters(request, result, name, legacy=None):
    """Retain supplied lexical values, deriving native equivalents otherwise.

    Always replace the historical .mir alias with the actual Analysis FITS path.
    Native-only controls belong in provenance, never in the legacy key list.
    """
    name = product_name(name)
    def pair(values):
        return ','.join(str(float(v)) for v in values) if values is not None else ' '
    sky = request.sky_degrees if request.sky_degrees is not None else result.metadata['initial_sky_degrees']
    order = ('-' if request.subtract_for_display else '')+str(request.baseline_degree)
    aliases = {'default': ' ', '': ' ', 'optical': 'FELO', 'felo': 'FELO',
               'radio': 'VRAD', 'vrad': 'VRAD', 'frequency': 'FREQ',
               'freq': 'FREQ', 'vopt': 'VOPT', 'velo': 'VELO',
               'relativistic': 'VELO', 'channel': 'channel', 'pixel': 'pixel', 'redshift': 'ZOPT'}
    params = dict(zip(INPUT_KEYS, [' ']*len(INPUT_KEYS)))
    params.update(coord=sexagesimal(sky, input_style=True),
        width=','.join(str(int(v)) for v in request.widths),
        xaxis=aliases[request.convention.strip().lower()], yaxis=request.weighting.lower(),
        xrange=pair(request.spectral_range), hann=str(request.hanning) if request.hanning else ' ',
        order=order if request.baseline_enabled else ' ',
        options=('posfit,' if request.position_fit else '')+('measure' if request.measure else ''),
        profile=pair(request.profile), mask=','.join(pair(v) for v in request.masks) or ' ',
        log=name+'_log.txt', comment=name)
    params.pop('device')
    params.pop('clip')
    if any(request.clip):
        params['clip'] = pair(request.clip)
    if legacy is not None:
        if set(legacy)-set(INPUT_KEYS):
            raise ValueError('Unknown AGES input keys.')
        params.update({k: _line(v) if str(v).strip() else ' ' for k, v in legacy.items()})
    params['in'] = _line(result.metadata['source'])
    params['out'] = ' '
    params['log'] = name+'_log.txt'
    if not params['comment'].strip() or params['comment'] == 'Comments ?':
        params['comment'] = name
    return {key: _line(params[key]) for key in INPUT_KEYS if key in params}


def render_inputs(parameters):
    return '#INPUT PARAMETERS\n'+''.join(f'{key}={_line(parameters[key])}\n'
                                       for key in INPUT_KEYS if key in parameters)


def fixed(value, width, precision):
    """Fortran F field including overflow stars. None is an explicit NaN."""
    if value is None:
        return 'NaN'.rjust(width)
    text = f'{float(np.float32(value)):{width}.{precision}f}'
    return text if len(text) <= width else '*'*width


def general(value, width, precision):
    """Fortran 1PG: fixed significant figures or scaled exponential notation."""
    value = float(np.float32(value))
    # G editing selects the fixed form using the rounded magnitude.
    magnitude = abs(float(f'{value:.{precision}g}'))
    if magnitude == 0 or .1 <= magnitude < 10**precision:
        digits = 1 if magnitude == 0 else math.floor(math.log10(magnitude))+1
        return fixed(value, width-4, precision-digits)+' '*4
    text = f'{value:{width}.{precision}E}'
    return text if len(text) <= width else '*'*width


def position_lines(diagnostics):
    if not diagnostics.get('enabled'):
        return []
    if not diagnostics.get('accepted'):
        raise ValueError('A rejected position fit cannot produce AGES products.')
    p = diagnostics['physical']
    ra, dec = sexagesimal(p['sky_degrees'])
    lines = ['#     POSITION FITTING',
        '#P1   Peak value:'+general(p['peak'], 27, 4)+' +/- '+general(p['peak_error'], 12, 4)]
    if p['integrated_flux'] is not None:
        lines.append('#P2   Total integrated flux:'+general(p['integrated_flux'], 16, 4))
    lines += ['#P3   Positional errors (arcsec):'+''.join(fixed(v, 10, 3) for v in p['positional_errors_arcsec']),
        '#P4   Right Ascension:                '+ra,
        '#P5   Declination:                    '+dec]
    for label, key in [('Major', 'major'), ('Minor', 'minor')]:
        lines.append('#P6   '+label+' axis (arcsec):'+fixed(p[key+'_fwhm_arcsec'], 16, 3)
                     +' +/-'+fixed(p[key+'_error_arcsec'], 7, 3))
    lines += ['#P7   Position angle (degrees):'+fixed(p['angle_degrees'], 11, 2)
              +' +/-'+fixed(p['angle_error_degrees'], 11, 2),
              '#P8   Offset Level:'+fixed(p['offset'], 26, 4)+' +/-'+general(p['offset_error'], 9, 2)]
    return [line.rstrip() for line in lines]


def measurement_lines(result, *, axis=None):
    meta, m = result.metadata, result.measurements
    unit = intensity_unit(meta)
    axis = axis or spectral_name(result)
    coord_unit = 'chan' if axis == 'channel' else meta['coordinate_unit']
    integral_unit = unit+'*chan' if axis == 'channel' else unit+' '+coord_unit
    lines = []
    if 'Extraction footprint clipped to the image boundary.' in meta['warnings']:
        lines.append('### Warning:  Region partially outside image - adjusting spatial range')
    if meta['spectral_range_clipped']:
        lines.append('### Warning:  Region partially outside image - adjusting spectral range')
    lines.extend(position_lines(result.position_fit))
    if meta['baseline_rms'] is not None:
        lines += ['#FR   Clipped rms: '+fixed(meta['baseline_rms'], 9, 4)+' '+unit,
                  f'#FN   ({int(result.baseline_fit_used.sum()):4d} out of {len(result.channels):4d} channels)']
    if result.position_fit.get('accepted'):
        lines.append('#     ...updating position')
    if not m.get('available'):
        raise ValueError('No spectral measurements available for AGES products.')
    lines += ['#     SPECTRAL FITTING', '#MC   xaxis: '+axis]
    for tag, key in [('MX', 'maximum'), ('MN', 'minimum')]:
        v = m[key]
        lines.append(f'#{tag}   {key.capitalize()}: '+fixed(v['value'], 10, 3)+' '+unit
                     +'   at '+fixed(v['coordinate'], 10, 3)+' '+coord_unit)
    lines.append(f"#NP   Number of spectral points: {m['samples']:5d}")
    if m['peak_snr'] is not None:
        lines.append('#SN1  Peak S/N ratio = '+fixed(m['peak_snr'], 10, 2))
    # MIRIAD's default/single-valued clip sets its lower limit to -abs(upper).
    clip = list(m['clip'])
    if clip == [0., 0.]:
        clip[0] = -0.
    lines.append('#CL   Clipping inside range ('+fixed(clip[0], 9, 3)+','+fixed(clip[1], 9, 3)+') '+unit)
    for tag, key, label in [('MM', 'moments', 'Moment:         '),
                            ('MR', 'robust_moments', 'Robust moments: ')]:
        v = m[key]
        lines.append('#      '+label+'0               1               2')
        lines.append('#'+tag+'       '+''.join(' '*6+fixed(v[k] if v['available'] else None, 10, 3)
                                             for k in ('integral', 'centre', 'dispersion')))
        if tag == 'MM' and m['mean_snr'] is not None:
            lines.append('#SN2  Mean S/N ratio = '+fixed(m['mean_snr'], 10, 2))
    lines.append('#      units:        '+''.join(v[:16].ljust(16) for v in (integral_unit, coord_unit, coord_unit)))
    for mode, tag, short, label in [('maximised', 'MX', 'max', 'maximiser'),
                                    ('minimised', 'MN', 'min', 'minimiser')]:
        widths = m['widths'][mode]
        for f in ('50', '20'):
            if not widths[f]['available']:
                lines.append(f'#Unable to determine {f}% {short} '+('point' if f == '50' else 'width'))
        # Source prints a partial maximiser, but only a complete minimiser.
        available = [widths[f]['available'] for f in ('50', '20')]
        if (any(available) if mode == 'maximised' else all(available)):
            lines += ['#', '#      Width '+label+':', '#                             50%            20%']
            for field, suffix, description in [('centre', 'C', 'Line centre:'), ('width', 'W', 'Line width: ')]:
                lines.append('#'+tag+suffix+'  '+description+''.join(' '*6+fixed(
                    widths[f][field] if widths[f]['available'] else None, 10, 3) for f in ('50', '20')))
            lines.append('#      units:                '+coord_unit.ljust(16)+coord_unit.ljust(16))
    return [line.rstrip() for line in lines]


def render_full(result, parameters):
    inputs = render_inputs(parameters)
    lines = [line if line.startswith('#') else '#'+line for line in inputs.splitlines()]
    axis = spectral_name(result, parameters)
    lines.extend(measurement_lines(result, axis=axis))
    request = result.metadata['request']
    lines += ['#File: '+parameters['in'],
        '#Robust polynomial order: '+(f"{request['baseline_degree']:4d}" if request['baseline_enabled'] else 'none'),
        '#Spectral  axis = '+axis.ljust(9), '#Intensity axis = '+intensity_unit(result.metadata),
        '# '+parameters['comment'], '#  Channel        Spectral axis      Intensity']
    # Values are always residuals, regardless of the display/subtract setting.
    for channel, coordinate, value in zip(result.channels, result.coordinates, result.residual, strict=True):
        if not np.isfinite([channel, coordinate, value]).all():
            raise ValueError('Non-finite spectrum cannot produce AGES products.')
        lines.append(f'{channel:12.5E}   {coordinate:18.9E}   {value:12.5E}')
    return '\n'.join(lines)+'\n'


def save_ages(request, result, directory, name, *, mode, legacy=None, plotting=None, region_label=None):
    """Publish new products only after formatting succeeds. Never overwrite.

    A job's complete status is the commit marker. On write failure, remove only
    files created by this invocation, including any already-written input file.
    """
    if mode not in ('quick', 'full'):
        raise ValueError('AGES mode must be quick or full.')
    if request.position_fit and not result.position_fit.get('accepted'):
        raise ValueError('A rejected position fit cannot produce AGES products.')
    if not request.measure or not result.measurements.get('available'):
        raise ValueError('AGES products require successful spectral analysis.')
    parameters = input_parameters(request, result, name, legacy)
    if region_label is not None:
        parameters['comment'] = _line(region_label)
    products = {name+'_mbspect.txt': render_inputs(parameters)}
    if mode == 'full':
        products[name+'_logspec.txt'] = render_full(result, parameters)
    provenance = dict(format_version=1, save_mode=mode,
        plotting_performed=(None if plotting and plotting.get('mode') == 'graphical'
                            else bool(plotting and plotting.get('path'))),
        request=asdict(request), legacy_parameters=legacy,
        unavailable_numeric_fields='NaN (undefined legacy values are never fabricated)',
        products=list(products))
    if plotting is not None:
        # Graphical is a requested preview, opened after the batch completes.
        provenance['plotting'] = plotting
    if mode == 'full':
        provenance.update(metadata=result.metadata, measurements=result.measurements,
                          position_fit=result.position_fit)
    else:
        # Quick's saved record contains inputs/provenance only, never results.
        provenance['source'] = {key: result.metadata[key] for key in
            ('source', 'source_size', 'source_mtime_ns', 'hdu', 'algorithm_source',
             'helper_revision', 'astropy_version', 'numpy_version')}
    products[name+'_provenance.json'] = json.dumps(provenance, indent=2, allow_nan=False)+'\n'
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    # Both mode variants are checked to prevent a stale Full beside a new Quick.
    for suffix in ('_mbspect.txt', '_logspec.txt', '_provenance.json'):
        if (directory/(name+suffix)).exists():
            raise FileExistsError('AGES output already exists: '+str(directory/(name+suffix)))
    created = []
    try:
        for filename, content in products.items():
            path = directory/filename
            with path.open('xb') as stream:
                created.append(path)
                stream.write(content.replace('\n', '\r\n').encode('utf-8'))
    except Exception:
        for path in created:
            path.unlink()
        raise
    return [str(directory/filename) for filename in products]
