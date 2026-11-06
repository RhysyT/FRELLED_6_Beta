"""Bounded TAP catalogue requests for Stage 9 marker imports.

This module has no Blender dependency and runs in a separate Python process.
The browser links deliberately remain independent of these table requests.
"""
import csv
from io import StringIO
import math
from urllib.parse import urlencode

from . import query_footprint, query_transport, query_types, simbad_types, simbad_service

LIMIT = 1000
PAGE_SIZE = 1000
SURVEY_PREFIXES = {
    'exclude_sdss': ('SDSS',),
    'exclude_wise': ('WISE', 'AllWISE', 'ALLWISE', 'CatWISE', 'CATWISE', 'unWISE', 'UNWISE'),
}
ENDPOINTS = {
    'NED': 'https://ned.ipac.caltech.edu/tap/sync',
    'SIMBAD': 'https://simbad.cds.unistra.fr/simbad/sim-tap/sync',
}
NED_GROUPS = {
    'GALAXIES': ('G', 'PofG', 'GPair', 'GTrpl', 'GGroup', 'GClstr', 'G_Lens'),
    'QUASARS': ('QSO', 'QGroup', 'Q_Lens'),
    'STARS': ('*', '**', 'V*', 'Nova'),
    'CLUSTERS': ('*Ass', '*Cl'),
    'NEBULAE': ('EmObj', 'HII', 'MCld', 'Neb', 'PN', 'RfN'),
    'SUPERNOVAE': ('SN', 'SNR'),
    'COMPACT': ('Psr', 'WD*'),
    'OTHER': ('RadioS', 'XrayS', 'UvS', 'IrS', 'Other'),
}


def type_codes(provider, chosen):
    """Apply compatible primary types; a foreign-only choice means all types."""
    if not chosen or 'GROUPS:ALL' in chosen:
        return None
    native = {code for code, _ in (query_types.NED if provider == 'NED' else query_types.SIMBAD)}
    groups = NED_GROUPS if provider == 'NED' else simbad_types.GROUPS
    codes = set()
    for key in chosen:
        source, _, value = key.partition(':')
        if source == provider and value in native:
            codes.update(simbad_types.GALAXY_TYPES if provider == 'SIMBAD' and value == 'G' else (value,))
        elif source == 'GROUPS' and value in groups:
            codes.update(groups[value])
        elif source in ('NED', 'SIMBAD') and source != provider:
            continue
        else:
            raise ValueError('Unknown object type: '+key)
    return sorted(codes) if codes else None


def adql(provider, field, settings, after=None, page_size=None):
    ra, dec, radius = (float(field[key]) for key in ('ra', 'dec', 'radius'))
    if not all(math.isfinite(v) for v in (ra, dec, radius)) or not 0 <= ra < 360 or not -90 <= dec <= 90 or not 0 < radius < 180:
        raise ValueError('Invalid catalogue search field.')
    if provider == 'NED':
        table, columns, type_column, z_column, frame, id_column, name_column = (
            'objdir', 'prefname,ra,dec,prefphytype,z', 'prefphytype', 'z', 'J2000', 'objid', 'prefname')
    elif provider == 'SIMBAD':
        table, columns, type_column, z_column, frame, id_column, name_column = (
            'basic', 'main_id,ra,dec,otype,rvz_redshift', 'otype', 'rvz_redshift', 'ICRS', 'oid', 'main_id')
    else:
        raise ValueError('Unknown catalogue provider.')
    clauses = [f"CONTAINS(POINT('{frame}',ra,dec),CIRCLE('{frame}',{ra:.10f},{dec:.10f},{radius:.10f}))=1"]
    if field.get('polygon'):
        points = field['polygon']
        if len(points) < 3 or not all(len(point)==2 and all(math.isfinite(float(v)) for v in point)
                                    for point in points):
            raise ValueError('Invalid catalogue query polygon.')
        vertices = ','.join(f'{float(v):.12f}' for point in points for v in point)
        clauses = [f"CONTAINS(POINT('{frame}',ra,dec),POLYGON('{frame}',{vertices}))=1"]
    for option, prefixes in SURVEY_PREFIXES.items():
        if settings.get(option):
            clauses.extend(f"{name_column} NOT LIKE '{prefix}%'" for prefix in prefixes)
    codes = type_codes(provider, settings.get('types', []))
    if codes:
        clauses.append(type_column+' IN ('+','.join("'"+code.replace("'", "''")+"'" for code in codes)+')')
    if settings.get('redshifts_only'):
        # Reject missing values and the nonphysical sentinel used by some
        # catalogue views, while retaining zero and approaching velocities.
        clauses.append(z_column+' > -1')
        if settings.get('in_range') and field.get('redshift_range') is not None:
            low, high = map(float, field['redshift_range'])
            if not all(math.isfinite(v) for v in (low, high)) or low > high:
                raise ValueError('Invalid region redshift interval.')
            clauses.extend((f'{z_column} >= {low:.12g}', f'{z_column} <= {high:.12g}'))
    if after is not None:
        clauses.append(f'{id_column} > {int(after)}')
    size = PAGE_SIZE if page_size is None else int(page_size)
    if size < 1: raise ValueError('Invalid catalogue page size.')
    return (f'SELECT TOP {size} {columns},{id_column} AS catalogue_id FROM {table} WHERE '+
            ' AND '.join(clauses)+f' ORDER BY {id_column}')


def parse(provider, body):
    if len(body) > 8*1024*1024:
        raise ValueError(provider+' returned more than 8 MB of catalogue data.')
    try:
        reader = csv.DictReader(StringIO(body.decode('utf-8-sig')))
        expected = (('prefname', 'ra', 'dec', 'prefphytype', 'z') if provider == 'NED' else
                    ('main_id', 'ra', 'dec', 'otype', 'rvz_redshift'))
        names = tuple(name.lower() for name in reader.fieldnames or [])
        if names not in (expected, expected+('catalogue_id',)):
            raise ValueError(provider+' returned an unexpected table or service error.')
        result = []
        for row in reader:
            name = row[expected[0]].strip()
            ra, dec = float(row['ra']), float(row['dec'])
            if not name or not math.isfinite(ra) or not math.isfinite(dec) or not -90 <= dec <= 90:
                raise ValueError(provider+' returned an invalid catalogue name or sky position.')
            raw_z = row[expected[4]].strip()
            z = float(raw_z) if raw_z else None
            if z is not None and (not math.isfinite(z) or z <= -1): z = None
            result.append(dict(provider=provider, name=name, ra=ra%360, dec=dec,
                               object_type=row[expected[3]].strip(), redshift=z))
            if 'catalogue_id' in names:
                result[-1]['catalogue_id'] = int(row['catalogue_id'])
        return result
    except (UnicodeError, csv.Error, KeyError, TypeError) as exc:
        raise ValueError(provider+' returned an unreadable catalogue table.') from exc


def fetch_page(provider, field, settings, after=None, status=None, job_state=None):
    parameters=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',MAXREC=PAGE_SIZE+1,
                    QUERY=adql(provider,field,settings,after))
    if provider=='NED' and field['radius']>=1:
        body=query_transport.async_ned(parameters,status,job_state)
    elif provider=='SIMBAD':
        body,_=simbad_service.sync(urlencode(parameters).encode(),status=status)
    else:
        body,_=query_transport.request(ENDPOINTS[provider],data=urlencode(parameters).encode(),status=status)
    rows=parse(provider, body)
    if provider=='SIMBAD':
        for row in rows: row['simbad_root']=simbad_service.current()
    return rows


def fetch(provider, field, settings, sky_wcs=None, limit=LIMIT, progress=None,status=None,job_state=None):
    with simbad_service.session():
        return _fetch(provider,field,settings,sky_wcs,limit,progress,status,job_state)


def _fetch(provider, field, settings, sky_wcs=None, limit=LIMIT, progress=None,status=None,job_state=None):
    """Page by stable catalogue ID until exhausted or too many importable rows.

    Spatial/survey rejects do not consume the Blender object allowance. Each
    response stays bounded without imposing a total raw-catalogue row limit.
    """
    result = []
    after = None
    retrieved = 0
    prefixes = tuple(prefix.casefold() for option, values in SURVEY_PREFIXES.items()
                     if settings.get(option) for prefix in values)
    while True:
        page_number=retrieved//PAGE_SIZE+1
        def page_status(message):
            status(f'{provider}, page {page_number} ({len(result)} retained): {message}')
        if status: page_status('Requesting catalogue page...')
        options=dict(status=page_status if status else None,job_state=job_state) if status or job_state else {}
        page = fetch_page(provider,field,settings,after,**options)
        if not page: return result
        if len(page) > PAGE_SIZE:
            raise ValueError(provider+' exceeded the requested catalogue page size.')
        ids = [row['catalogue_id'] for row in page]
        if any(b <= a for a,b in zip(ids,ids[1:])) or (after is not None and ids[0] <= after):
            raise ValueError(provider+' returned an unordered catalogue page.')
        retrieved += len(page)
        accepted = query_footprint.filter_rows(page,field,sky_wcs)
        if prefixes:
            accepted = [row for row in accepted if not row['name'].casefold().startswith(prefixes)]
        result.extend(accepted)
        if limit is not None and len(result) > limit:
            raise ValueError(provider+f': more than {limit} objects fit the remaining import allowance. Narrow the field or filters, or delete earlier objects.')
        if progress: progress(retrieved,len(result))
        if len(page) < PAGE_SIZE: return result
        after = ids[-1]
