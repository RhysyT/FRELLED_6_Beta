"""Portable table display coordinates, derived from the explicit source mapping."""
import math
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from . import catalogue_results as results, coordinates


def axes_spectral(redshifts, source):
    """Vector form of navigation_coordinates.from_redshift, with identical units."""
    z = np.asarray(redshifts, dtype=float)
    if source.convention == 'REDSHIFT': return z
    rest = source.rest
    if source.convention == 'DEFAULT':
        hz = coordinates.header_rest(source.header)
        if hz: rest = hz*u.Hz
    freq = rest/(1+z)
    if source.convention in coordinates.CONVENTIONS:
        return freq.to_value(source.spec_unit, equivalencies=coordinates.CONVENTIONS[source.convention][1](rest))
    if source.spec_unit.is_equivalent(u.Hz): return freq.to_value(source.spec_unit)
    native = source.spec_wcs.wcs.ctype[source.spec_wcs.wcs.spec][:4]
    if native == 'ZOPT': return z
    if native == 'BETA': return np.tanh(np.log1p(z))
    equivalency = {'VOPT':u.doppler_optical, 'VRAD':u.doppler_radio, 'VELO':u.doppler_relativistic}.get(native)
    if equivalency: return freq.to_value(source.spec_unit, equivalencies=equivalency(rest))
    if native == 'WAVE': return freq.to_value(source.spec_unit, equivalencies=u.spectral())
    raise ValueError('Unsupported native spectral display.')


def prepare(table, mapping, indices, settings=None, source_path=None):
    """Keep raw cells intact. Embed canonical values for offline browser choices."""
    settings = settings or {}
    source_path=settings.get('filepath') or source_path
    names = table.colnames
    roles = {role:names.index(mapping[role]) for role in ('ra','dec','spectral') if mapping.get(role) in names}
    output = dict(columns=roles, defaults=dict(sky='SOURCE',format='SEXAGESIMAL',spectral='SOURCE'),
                  sky=False, spectral=False, notes=[], reference_frame=mapping.get('spectral_frame') or 'Catalogue reference frame')
    rows = [dict(sky={},z=None,axes_spectral=None) for _ in indices]
    subset = table[indices]
    source = None
    if settings and source_path:
        try:
            source = coordinates.Source(source_path,settings['rest_frequency'],settings.get('convention','DEFAULT'),settings.get('sky','NATIVE'))
        except (ValueError,OSError,KeyError) as exc:
            output['notes'].append('Axes display unavailable: '+str(exc))
    try:
        rest = coordinates.frequency(settings.get('rest_frequency',''))
        output['rest'] = dict(hz=float(rest.to_value(u.Hz)),unit=str(rest.unit),scale=float((1*u.Hz).to_value(rest.unit)))
    except ValueError:
        output['rest'] = None
    if 'ra' in roles and 'dec' in roles:
        try:
            loncol, latcol = subset[mapping['ra']], subset[mapping['dec']]
            if loncol.ndim!=1 or latcol.ndim!=1: raise ValueError('Mapped sky columns must contain scalar values.')
            lon = np.ma.asarray(loncol,dtype=float).filled(np.nan)*u.Unit(mapping.get('ra_unit') or loncol.unit or 'deg')
            lat = np.ma.asarray(latcol,dtype=float).filled(np.nan)*u.Unit(mapping.get('dec_unit') or latcol.unit or 'deg')
            good = np.isfinite(lon.value)&np.isfinite(lat.value)&(np.abs(lat.to_value(u.deg))<=90)
            sky = SkyCoord(lon[good],lat[good],frame=mapping.get('sky_frame','icrs'))
            modes = dict(ICRS=sky.icrs,GALACTIC=sky.galactic)
            output['sky'] = True
            output['defaults']['sky'] = 'ICRS'
            if settings.get('sky')=='GALACTIC': output['defaults']['sky']='GALACTIC'
            if source and source.celestial is not None and settings.get('sky')=='NATIVE':
                modes['AXES'] = sky.transform_to(source.frame)
                titles = source.sky_titles()
                frame_label=source.frame.name.upper()
                if hasattr(source.frame,'equinox'): frame_label+=' '+str(source.frame.equinox)
                output['sky_axes'] = dict(label='FRELLED axes ('+frame_label+')',
                    titles=titles,equatorial=source.equatorial)
                output['defaults']['sky']='AXES'
            for mode, coords in modes.items():
                for index, a, b in zip(np.flatnonzero(good),coords.spherical.lon.deg,coords.spherical.lat.deg):
                    rows[index]['sky'][mode]=[float(a)%360,float(b)]
        except (ValueError,TypeError,u.UnitsError) as exc:
            output['notes'].append('Sky display conversion unavailable: '+str(exc))
            output['sky']=False;output['defaults']['sky']='SOURCE'
    if 'spectral' in roles:
        try:
            spectral_mapping=dict(mapping)
            spectral_mapping['spectral_unit']=mapping.get('spectral_unit') or str(subset[mapping['spectral']].unit or 'km/s')
            for row, value in zip(rows,subset[mapping['spectral']]):
                row['z']=results.spectral_redshift(results.scalar(value),spectral_mapping)
            output['spectral']=True
            output['defaults']['spectral']='REDSHIFT'
            if source and source.spec_wcs is not None:
                good = [i for i,row in enumerate(rows) if row['z'] is not None]
                values = axes_spectral([rows[i]['z'] for i in good],source)
                for index, value in zip(good,values):
                    rows[index]['axes_spectral']=float(value) if math.isfinite(value) else None
                output['spectral_axes']=dict(label='FRELLED axes: '+source.spec_title,unit=str(source.spec_unit) if source.spec_unit!=u.one else '')
                output['defaults']['spectral']='AXES'
        except (ValueError,TypeError,u.UnitsError) as exc:
            output['notes'].append('Spectral display conversion unavailable: '+str(exc))
            if not output['spectral']: output['defaults']['spectral']='SOURCE'
    if settings.get('sky') in ('PHYSICAL','ANGULAR') or settings.get('convention')=='PIXELS':
        output['notes'].append('Sky display choices use absolute celestial coordinates. Pixel and offset axes are not applied to this table.')
    return output, rows
