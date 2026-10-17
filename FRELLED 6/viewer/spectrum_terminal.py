"""Readable mb­spect-style terminal diagnostics, not the M4 AGES file writer."""
from astropy.coordinates import Angle
from astropy import units as u


def position_lines(diagnostics):
    p = diagnostics.get('physical')
    if not p:
        return []
    ra, dec = p['sky_degrees']
    ra = Angle(ra*u.deg).wrap_at(360*u.deg).to_string(unit=u.hourangle, sep=':', precision=2, pad=True)
    dec = Angle(dec*u.deg).to_string(unit=u.deg, sep=':', precision=2, pad=True, alwayssign=True)
    def fixed(value, width, precision):
        text = f'{value:{width}.{precision}f}'
        return text if len(text) <= width else '*'*width
    return [
        '#     POSITION FITTING'+(' (REJECTED ATTEMPT)' if not diagnostics.get('accepted') else ''),
        f"#P1   Peak value: {p['peak']:.4g} +/- {p['peak_error']:.5g}",
        f"#P2   Total integrated flux: {p['integrated_flux']:.4g}" if p['integrated_flux'] is not None else '#P2   Total integrated flux: unavailable',
        '#P3   Positional errors (arcsec): '+''.join(f'{v:10.3f}' for v in p['positional_errors_arcsec']),
        '#P4   Right Ascension:                '+ra,
        '#P5   Declination:                    '+dec,
        f"#P6   Major axis (arcsec): {p['major_fwhm_arcsec']:16.3f} +/-{fixed(p['major_error_arcsec'], 7, 3)}",
        f"#P6   Minor axis (arcsec): {p['minor_fwhm_arcsec']:16.3f} +/-{fixed(p['minor_error_arcsec'], 7, 3)}",
        f"#P7   Position angle (degrees): {p['angle_degrees']:11.2f} +/-{p['angle_error_degrees']:11.2f}",
        f"#P8   Offset Level: {p['offset']:.4f} +/- {p['offset_error']:.3g}",
    ]


def measurement_lines(result):
    m, meta = result.measurements, result.metadata
    lines = []
    if meta['baseline_rms'] is not None:
        lines += [f"#FR   Clipped rms: {meta['baseline_rms']:9.4f} {meta['intensity_unit']}",
                  f'#FN   ({int(result.baseline_fit_used.sum()):4d} out of {len(result.channels):4d} channels)']
    if not m.get('available'):
        return lines+['Spectral measurements unavailable: '+m.get('reason', 'No result.')]
    lines += ['#     SPECTRAL FITTING', '#MC   xaxis: '+meta['spectral_type']]
    for tag, name in [('MX', 'maximum'), ('MN', 'minimum')]:
        v = m[name]
        lines.append(f"#{tag}   {name.capitalize()}: {v['value']:10.3f} {m['intensity_unit']}   at {v['coordinate']:10.3f} {m['coordinate_unit']}")
    lines.append(f"#NP   Number of spectral points: {m['samples']:5d}")
    if m['peak_snr'] is not None:
        lines.append(f"#SN1  Peak S/N ratio = {m['peak_snr']:10.2f}")
    snr = m.get('integrated_snr', {})
    if snr.get('available'):
        lines.append(f"#SN3  Integrated S/N (ALFALFA) = {snr['value']:10.2f} (resolution {snr['resolution_kms']:.4g} km/s)")
    elif snr:
        lines.append('#SN3  Integrated S/N (ALFALFA) unavailable: '+snr.get('reason', 'No result.'))
    lines.append(f"#CL   Clipping inside range ({m['clip'][0]:9.3f},{m['clip'][1]:9.3f}) {m['intensity_unit']}")
    for tag, key, label in [('MM', 'moments', 'Moment'), ('MR', 'robust_moments', 'Robust moments')]:
        v = m.get(key, {})
        lines.append(f'      {label}:         0               1               2')
        if v.get('available'):
            lines.append('#'+tag+'       '+''.join(f'{v[k]:16.3f}' for k in ('integral', 'centre', 'dispersion')))
        else:
            lines.append('#'+tag+'   unavailable: '+v.get('reason', 'No result.'))
        if tag == 'MM' and m['mean_snr'] is not None:
            lines.append(f"#SN2  Mean S/N ratio = {m['mean_snr']:10.2f}")
    lines.append(f"      units: {m['integral_unit']}, {m['coordinate_unit']}, {m['coordinate_unit']}")
    for mode, tag, label in [('maximised', 'MX', 'max'), ('minimised', 'MN', 'min')]:
        widths = m['widths'][mode]
        for fraction in ('50', '20'):
            if not widths[fraction]['available']:
                lines.append(f'Unable to determine {fraction}% {label} '+('point' if fraction == '50' else 'width'))
        if any(w['available'] for w in widths.values()):
            lines += ['      Width '+('maximiser:' if mode == 'maximised' else 'minimiser:'),
                      '                             50%            20%']
            for field, suffix, description in [('centre', 'C', 'Line centre:'), ('width', 'W', 'Line width: ')]:
                values = ''.join(f"{widths[f][field]:16.3f}" if widths[f]['available'] else '     unavailable' for f in ('50', '20'))
                lines.append(f'#{tag}{suffix}  {description}'+values)
    return lines
