"""Region footprints and human-facing external search links.

No network requests are made here. Browser destinations may have different
footprint and filter controls, so every link carries an explicit limitation.
"""
from html import escape
from math import ceil, isfinite
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from uuid import uuid4

import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord

from . import query_types, simbad_types, survey_catalog, simbad_service, survey_sources


def simbad_type_filter(chosen):
    """One OR predicate on primary types, leaving room for sky/z criteria."""
    if not chosen or 'GROUPS:ALL' in chosen:
        return '', ''
    codes = set()
    native = {code for code, _ in query_types.SIMBAD}
    ned_choices = False
    for key in chosen:
        source, _, value = key.partition(':')
        if source == 'NED':
            ned_choices = True
        elif source == 'SIMBAD' and value in native:
            # A Seyfert (e.g. NGC 4698, Sy2) is still a galaxy. Match its
            # primary subtype without admitting unrelated secondary types.
            codes.update(simbad_types.GALAXY_TYPES if value == 'G' else (value,))
        elif source == 'GROUPS' and value in simbad_types.GROUPS:
            codes.update(simbad_types.GROUPS[value])
        else:
            return '', 'SIMBAD cannot express every selected type. No object-type filter was applied.'
    warning = ('Only NED object types were selected. They are not applied to SIMBAD.'
               if ned_choices and not codes else '')
    predicate = "maintype IN (" + ','.join("'"+code+"'" for code in sorted(codes)) + ')' if codes else ''
    return predicate, warning

# Values exposed by NED's Classic Near Position form. A code with no exact
# equivalent must not silently narrow a user's OR selection.
CLASSIC_TYPES = {
    'G': ('in_objtypes1', 'Galaxies'), 'GPair': ('in_objtypes1', 'GPairs'),
    'GTrpl': ('in_objtypes1', 'GTriples'), 'GGroup': ('in_objtypes1', 'GGroups'),
    'GClstr': ('in_objtypes1', 'GClusters'), 'QSO': ('in_objtypes1', 'QSO'),
    'QGroup': ('in_objtypes1', 'QSOGroups'), 'PofG': ('in_objtypes3', 'PofG'),
    '*': ('in_objtypes3', 'Star'), '**': ('in_objtypes3', 'DblStar'),
    '*Ass': ('in_objtypes3', 'StarAssoc'), '*Cl': ('in_objtypes3', 'StarClust'),
    'EmObj': ('in_objtypes3', 'EmissnObj'), 'HII': ('in_objtypes3', 'HIIregion'),
    'MCld': ('in_objtypes3', 'MolCloud'), 'Neb': ('in_objtypes3', 'EmissnNeb'),
    'PN': ('in_objtypes3', 'PN'), 'RfN': ('in_objtypes3', 'ReflNeb'),
    'Nova': ('in_objtypes3', 'Nova'), 'SN': ('in_objtypes3', 'Supernovae'),
    'SNR': ('in_objtypes3', 'SNR'), 'Psr': ('in_objtypes3', 'Pulsar'),
    'WD*': ('in_objtypes3', 'WhiteDwarf'), 'V*': ('in_objtypes3', 'VarStar'),
    'RadioS': ('in_objtypes2', 'Radio'), 'XrayS': ('in_objtypes2', 'Xray'),
    'UvS': ('in_objtypes2', 'UvSource'), 'IrS': ('in_objtypes2', 'Infrared'),
    'Other': ('in_objtypes3', 'Other'),
}
CLASSIC_GROUPS = {
    'GALAXIES': ('G', 'PofG', 'GPair', 'GTrpl', 'GGroup', 'GClstr'),
}


def classic_types(chosen):
    """Map an OR selection only when every relevant NED choice is supported."""
    if 'GROUPS:ALL' in chosen:
        return [], ''
    codes = set()
    unsupported = []
    for key in chosen:
        source, _, value = key.partition(':')
        if source == 'SIMBAD': continue
        if source == 'NED':
            codes.add(value)
        elif source == 'GROUPS' and value in CLASSIC_GROUPS:
            codes.update(CLASSIC_GROUPS[value])
        else:
            unsupported.append(key)
    unsupported.extend('NED:'+code for code in codes if code not in CLASSIC_TYPES)
    if unsupported:
        return [], 'Classic NED cannot express every selected type ('+', '.join(sorted(unsupported))+'). No object-type filter was applied.'
    if not codes:
        return [], 'No NED-compatible type was selected. Classic NED shows all types.' if chosen else ''
    return sorted({CLASSIC_TYPES[code] for code in codes}), ''


def footprint(wcs, bounds, fov=0, units='ARCMIN'):
    """Enclose a region's projected XY bounds in a sky-aligned rectangle."""
    bounds = np.asarray(bounds, dtype=float)
    if bounds.shape != (2, 3) or not np.isfinite(bounds).all() or np.any(bounds[1, :2] <= bounds[0, :2]):
        raise ValueError('The selected region needs finite, nonzero XY bounds.')
    x, y = (bounds[0, :2] + bounds[1, :2]) / 2 - .5
    centre = wcs.pixel_to_world(x, y).icrs
    if not isfinite(centre.ra.deg) or not isfinite(centre.dec.deg):
        raise ValueError('The region centre is outside the valid sky projection.')
    if fov:
        factor = {'ARCSEC': 1/3600, 'ARCMIN': 1/60, 'DEGREES': 1}.get(units)
        if factor is None or not isfinite(fov) or fov <= 0:
            raise ValueError('Set a positive, finite "FOV" and select angular units.')
        width = height = fov * factor
    else:
        xx, yy = np.meshgrid(np.linspace(bounds[0, 0]-.5, bounds[1, 0]-.5, 17),
                             np.linspace(bounds[0, 1]-.5, bounds[1, 1]-.5, 17))
        sky = wcs.pixel_to_world(xx, yy).icrs.transform_to(centre.skyoffset_frame())
        lon = sky.lon.wrap_at(180*u.deg).deg
        lat = sky.lat.deg
        if not np.isfinite(lon).all() or not np.isfinite(lat).all():
            raise ValueError('The region crosses an invalid sky projection.')
        width, height = 2*float(np.max(np.abs(lon))), 2*float(np.max(np.abs(lat)))
    if not 0 < width < 180 or not 0 < height < 180:
        raise ValueError('The requested sky field must be between 0 and 180 degrees per side.')
    # A spherical offset frame retains RA wrapping and works near the poles.
    frame = centre.skyoffset_frame()
    corner = SkyCoord(lon=[width/2, -width/2]*u.deg,
                      lat=[height/2, -height/2]*u.deg, frame=frame)
    radius = float(np.max(corner.separation(centre).deg))
    return dict(ra=float(centre.ra.deg), dec=float(centre.dec.deg),
                width=width, height=height, radius=radius)


def cursor_field(wcs, pixels, fov=0, units='ARCMIN'):
    """A square sky field centred on the 3D cursor when no region is selected."""
    x, y = np.asarray(pixels, dtype=float)[:2]
    if not np.isfinite([x, y]).all():
        raise ValueError('Place the 3D cursor at a finite position.')
    # navigation.cursor_pixels already returns Astropy's zero-based pixel axes.
    centre = wcs.pixel_to_world(x, y).icrs
    if not np.isfinite([centre.ra.deg, centre.dec.deg]).all():
        raise ValueError('The cursor is outside the valid sky projection.')
    size = (fov*{'ARCSEC': 1/3600, 'ARCMIN': 1/60, 'DEGREES': 1}.get(units, 0)
            if fov else 3.5/60)
    if not 0 < size < 180:
        raise ValueError('The cursor query FOV must be between 0 and 180 degrees.')
    corner = SkyCoord(lon=[size/2, -size/2]*u.deg, lat=[size/2, -size/2]*u.deg,
                      frame=centre.skyoffset_frame())
    return dict(ra=float(centre.ra.deg), dec=float(centre.dec.deg),
                width=size, height=size, radius=float(np.max(corner.separation(centre).deg)))


def _url(base, **params):
    return base + '?' + urlencode(params, doseq=True)


def _position(field):
    return f"{field['ra']:.8f} {field['dec']:+.8f}"


def _link(label, url, notes=()):
    params = parse_qs(urlparse(url).query)
    extent = ''
    if 'AladinLite' in url:
        extent = f"Horizontal FOV {float(params['fov'][0])*60:.4f}′ (height depends on window)"
    elif 'chartinfo' in url:
        scale = float(params['scale'][0])/60
        extent = f"{int(params['width'][0])*scale:.4f} × {int(params['height'][0])*scale:.4f}′"
    elif 'subsetsize' in params:
        extent = f"{float(params['subsetsize'][0]):.4f}′ square"
    elif 'ps1cutouts' in url:
        extent = f"{int(params['size'][0])*.25/60:.4f}′ square"
    elif 'pixscale' in params:
        extent = f"{float(params['pixscale'][0]):.4f}″ per pixel (FOV depends on window)"
    return dict(label=label, url=url, notes=list(notes), extent=extent)


def links(field, settings, custom_hips=''):
    """Return destination links and honest per-destination limitations."""
    ra, dec = field['ra'], field['dec']
    radius_arcmin = field['radius'] * 60
    width_arcsec, height_arcsec = field['width']*3600, field['height']*3600
    chosen_types = list(settings.get('types', ()))
    type_note = ('Object-type choices are not applied to this web page.'
                 if chosen_types and chosen_types != ['GROUPS:ALL'] else '')
    result = []
    in_range = bool(settings.get('redshifts_only') and settings.get('in_range'))
    redshift_range = field.get('redshift_range') if in_range else None
    range_note = ('"Range" is not applied without a selected region. Only redshift availability is requested.'
                  if in_range and redshift_range is None else '')
    z_params = ({'z_constraint': 'Between', 'z_value1': f'{redshift_range[0]:.10g}',
                 'z_value2': f'{redshift_range[1]:.10g}', 'z_unit': 'z'}
                if redshift_range else
                {'z_constraint': 'Available' if settings['redshifts_only'] else 'Unconstrained'})
    z_note = ('Redshift restricted to each region’s interval.' if redshift_range else
              'Measured redshift or radial velocity required.' if settings['redshifts_only'] else
              'No redshift filter.')
    if settings['ned']:
        limit = 300 if settings['ned_mode'] == 'CLASSIC' else 60
        if radius_arcmin > limit:
            raise ValueError(f'NED {settings["ned_mode"].title()} accepts an enclosing radius up to {limit} arcmin. Reduce "FOV", deselect NED, or use "Advanced query".')
        if settings['ned_mode'] == 'CLASSIC':
            mapped, warning = classic_types(chosen_types)
            params = dict(search_type='Near Position Search', in_csys='Equatorial',
                in_equinox='J2000.0', lon=f'{ra:.8f}d', lat=f'{dec:+.8f}d',
                radius=f'{radius_arcmin:.6f}', **z_params,
                out_csys='Equatorial', out_equinox='J2000.0', of='pre_text')
            if mapped:
                params['ot_include'] = 'ANY'
                for name in ('in_objtypes1', 'in_objtypes2', 'in_objtypes3'):
                    values = [value for field_name, value in mapped if field_name == name]
                    if values: params[name] = values
                if 'GROUPS:GALAXIES' in chosen_types and not {'NED:QSO', 'NED:QGroup'} & set(chosen_types):
                    # Classic matches types attached to names, not just the
                    # preferred type printed in results. Exclude both explicitly.
                    params['ex_objtypes1'] = ['QSO', 'QSOGroups']
            url = _url('https://ned.ipac.caltech.edu/cgi-bin/objsearch', **params)
            note = 'Classic NED is unreliable (slow or HTTP 503) and stopped receiving new data in January 2026.'
        else:
            url = _url('https://ned.ipac.caltech.edu/conesearch',
                search_type='Near Position Search', in_csys='Equatorial',
                in_equinox='J2000', ra=f'{ra:.8f}d', dec=f'{dec:+.8f}d',
                radius=f'{radius_arcmin:.6f}', **z_params)
            note = ''
            warning = type_note
        result.append(_link('NED ('+settings['ned_mode'].title()+')', url,
            [x for x in (note, 'Circular search enclosing the requested rectangle.',
                         z_note, range_note, warning,
                         'Selected object types applied (OR).' if settings['ned_mode'] == 'CLASSIC' and mapped else '') if x]))
    if settings['simbad']:
        type_filter, type_warning = simbad_type_filter(chosen_types)
        # Explicit on both paths: never inherit a saved ASCII output option.
        output = {'output.format': 'HTML', 'output.file': 'off', 'output.compressed': 'off'}
        if settings['redshifts_only'] or type_filter:
            criteria = f'region(CIRCLE, ICRS, {_position(field)}, {radius_arcmin:.6f}m)'
            if type_filter:
                criteria += ' & ' + type_filter
            if redshift_range:
                criteria += f' & redshift >= {redshift_range[0]:.10g} & redshift <= {redshift_range[1]:.10g}'
            elif settings['redshifts_only']:
                # Physical redshifts satisfy z > -1. This includes zero and
                # negative measurements while excluding missing values.
                criteria += ' & redshift > -1'
            url = _url('https://simbad.cds.unistra.fr/simbad/sim-sam',
                       Criteria=criteria, OutputMode='LIST',
                       **output, rvDisplay='Z', **{'list.rvsel': 'on'})
        else:
            url = _url('https://simbad.cds.unistra.fr/simbad/sim-coo',
                       Coord=_position(field), Radius=f'{radius_arcmin:.6f}',
                       **{'Radius.unit': 'arcmin', 'CooFrame': 'ICRS'}, **output)
        notes = ['Circular search enclosing the requested rectangle.', z_note]
        if range_note: notes.append(range_note)
        if type_filter:
            notes.append('Selected SIMBAD types applied (OR, primary classification). Basic categories and Galaxy include subtypes and candidates. Galaxy excludes quasars. Other native types match exactly.')
        if type_warning: notes.append(type_warning)
        link=_link('SIMBAD', url, notes)
        link['alternate_url']=simbad_service.route(url,simbad_service.ROOTS[1])
        result.append(link)
    if settings['images']:
        server = settings['image_server']
        notes = []
        if server == 'SDSS':
            release = int(settings.get('sdss_release', survey_sources.SDSS_RELEASES[0]))
            if release not in survey_sources.SDSS_RELEASES:
                raise ValueError('Choose an available SDSS data release in "Survey mirrors".')
            scale = max(.396127, width_arcsec/2048, height_arcsec/2048)
            width = max(64, min(2048, ceil(width_arcsec/scale)))
            height = max(64, min(2048, ceil(height_arcsec/scale)))
            page = 'VisualTools/explore/chartinfo' if release >= 17 else 'en/tools/chart/chartinfo.aspx'
            url = _url(f'https://skyserver.sdss.org/dr{release}/'+page,
                       ra=f'{ra:.8f}', dec=f'{dec:.8f}', scale=f'{scale:.7f}',
                       width=width, height=height, opt='GL')
            if width*scale > width_arcsec*1.02 or height*scale > height_arcsec*1.02:
                notes.append('SDSS minimum 64-pixel chart size enlarges this small field.')
            label = f'SDSS DR{release} finding chart'
        elif server == 'LEGACY':
            scale = max(.262, max(width_arcsec, height_arcsec)/1024)
            url = _url('https://www.legacysurvey.org/viewer', ra=f'{ra:.8f}',
                       dec=f'{dec:.8f}', layer='ls-dr10', pixscale=f'{scale:.7f}')
            notes.append('The Legacy interactive viewer scales with the browser window; exact rectangular dimensions are not preserved.')
            label = 'Legacy Survey Viewer'
        elif server in ('GALEX', 'CUSTOM'):
            hips = (survey_catalog.CATALOG['GALEX']['root']+'/color' if server == 'GALEX'
                    else custom_hips.strip())
            if not hips: raise ValueError('Enter a Custom HiPS dataset in "Region mapping" first.')
            url = _url('https://aladin.cds.unistra.fr/AladinLite/',
                       target=_position(field), fov=f'{max(field["width"], field["height"]*2.5):.8f}',
                       survey=hips)
            notes.append('Aladin Lite sets horizontal field width. The link allows for a wide browser window so the requested vertical field remains visible; exact dimensions depend on window shape.')
            label = 'GALEX in Aladin Lite' if server == 'GALEX' else 'Custom HiPS in Aladin Lite'
        elif server == 'PANSTARRS':
            size = ceil(max(width_arcsec, height_arcsec)/.25)
            if size <= 6000:
                url = _url('https://ps1images.stsci.edu/cgi-bin/ps1cutouts',
                           pos=_position(field), filter='color', filetypes='stack',
                           size=max(1, size), output_size=min(1024, max(1, size)))
                notes.append('The MAST Pan-STARRS cutout is square; it encloses the requested rectangle.')
                label = 'Pan-STARRS / MAST cutouts'
            else:
                url = _url('https://aladin.cds.unistra.fr/AladinLite/',
                           target=_position(field), fov=f'{max(field["width"], field["height"]*2.5):.8f}',
                           survey=survey_catalog.CATALOG['PANSTARRS']['root']+'/color-i-r-g')
                notes.append('The requested field exceeds MAST’s 6000-pixel cutout limit. Aladin Lite displays the Pan-STARRS HiPS instead; exact dimensions are not preserved.')
                label = 'Pan-STARRS in Aladin Lite'
        elif server in ('DSS2_COLOR', '2MASS_COLOR'):
            survey = 'DSS2' if server == 'DSS2_COLOR' else '2MASS'
            hips = survey_catalog.CATALOG[survey]['root']+'/color'
            url = _url('https://aladin.cds.unistra.fr/AladinLite/',
                       target=_position(field), fov=f'{max(field["width"], field["height"]*2.5):.8f}',
                       survey=hips)
            notes.append('Aladin Lite shows the colour HiPS centred on the requested position. Its visible field depends on browser window shape.')
            label = survey+' colour in Aladin Lite'
        elif server in ('DSS2', '2MASS'):
            size = max(field['width'], field['height'])*60
            if size > 60:
                hips = survey_catalog.CATALOG[server]['root']+'/color'
                url = _url('https://aladin.cds.unistra.fr/AladinLite/',
                           target=_position(field), fov=f'{max(field["width"], field["height"]*2.5):.8f}',
                           survey=hips)
                notes.append('The requested field exceeds IRSA Finder Chart’s 60 arcmin limit. Aladin Lite displays the same survey HiPS instead; exact dimensions are not preserved.')
                label = server+' in Aladin Lite'
            else:
                if size < .1:
                    size = .1
                    notes.append('IRSA Finder Chart’s 0.1 arcmin minimum enlarges this small field.')
                params = dict(mode='getResult', locstr=_position(field), reproject='true',
                              survey='DSS' if server == 'DSS2' else '2MASS',
                              subsetsize=f'{size:.6f}')
                url = _url('https://irsa.ipac.caltech.edu/applications/finderchart/servlet/api', **params)
                notes.append('IRSA Finder Chart uses a square cutout enclosing the requested rectangle.')
                label = server+' in IRSA Finder Chart'
        else:
            raise ValueError('Unknown image server.')
        if settings['redshifts_only'] or type_note:
            notes.append('Catalogue filters are not applied to survey images.')
        result.append(_link(label, url, notes))
    return result


def index(path, entries, import_pending=False, target=None):
    """Write one local, inert index for a multi-link request."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    target = Path(target) if target is not None else path / ('query-links-' + uuid4().hex + '.html')
    entries = sorted(entries, key=lambda entry: (entry[0].casefold(), entry[0]))
    # Common provider behaviour belongs in one overview, not below every link.
    overview = {}
    for _, _, destinations in entries:
        for link in destinations:
            notes = overview.setdefault(link['label'], [])
            for note in link['notes']:
                if note not in notes: notes.append(note)
    summary = '<table><tr><th>Destination</th><th>Filters and field of view</th></tr>'
    for label, notes in overview.items():
        summary += '<tr><th>'+escape(label)+'</th><td>'+escape(' '.join(notes))+'</td></tr>'
    summary += '</table>'
    rows = []
    for name, field, destinations in entries:
        rows.append('<section><h2>'+escape(name)+'</h2><p>ICRS centre '+
                    escape(_position(field))+', field '+
                    f'{field["width"]*60:.4f} × {field["height"]*60:.4f} arcmin'+
                    f', enclosing radius {field["radius"]*60:.4f} arcmin'+
                    (f'. Redshift interval {field["redshift_range"][0]:.7g} to {field["redshift_range"][1]:.7g}'
                     if field.get('redshift_range') else '')+'</p><ul>')
        for link in destinations:
            rows.append('<li><a href="'+escape(link['url'], quote=True)+'" target="_blank" rel="noopener noreferrer">'+
                        escape(link['label'])+'</a>')
            if link.get('extent'): rows.append(' — '+escape(link['extent']))
            if link.get('alternate_url'):
                rows.append(' · <a href="'+escape(link['alternate_url'],quote=True)+
                    '" target="_blank" rel="noopener noreferrer">Other SIMBAD site</a>')
            rows.append('</li>')
        rows.append('</ul></section>')
    pending = ('<p><strong>Catalogue import requested.</strong> Progress and results appear in FRELLED.</p>'
               if import_pending else '')
    body = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>FRELLED external links</title>'
            '<style>body{font:16px system-ui,sans-serif;max-width:58rem;margin:2rem auto;padding:0 1rem;line-height:1.45}'
            'section{border-top:1px solid #bbb;padding:1rem 0}li{margin:.8rem 0}li p{margin:.15rem 0;color:#555}'
            'th,td{text-align:left;vertical-align:top;padding:.5rem;border-bottom:1px solid #ddd}'
            'th{white-space:nowrap}a{color:#1557a0}</style><h1>FRELLED external links</h1>'+summary+pending+''.join(rows)+'</html>')
    target.write_text(body, encoding='utf-8')
    return target
