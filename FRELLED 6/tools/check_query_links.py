"""Bounded Stage 9 link, footprint and browser-action checks. No live requests."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import url2pathname
import json
import sys
import time

import bpy
import numpy as np
from astropy.io import fits
from astropy import units as u
from astropy.wcs import WCS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/query-links')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

from viewer import query_links, queries, survey_science, navigation_coordinates, coordinates
import viewer

report = {}
def check(name, condition):
    assert condition, name
    report[name] = True


def fixture(name, rotation, longitude):
    w = WCS(naxis=3)
    w.wcs.ctype = ['RA---TAN', 'DEC--TAN', 'FREQ']
    w.wcs.cunit = ['deg', 'deg', 'Hz']
    w.wcs.crval = [longitude, 47.1952, 1.42e9]
    w.wcs.crpix = [20.5, 16.5, 1]
    w.wcs.cdelt = [-1/3600, 1/3600, 1e5]
    a = np.deg2rad(rotation)
    w.wcs.pc = [[np.cos(a), -np.sin(a), 0],
                [np.sin(a), np.cos(a), 0], [0, 0, 1]]
    path = OUT/(name+'.fits')
    fits.writeto(path, np.zeros((3, 32, 40), dtype='f4'), w.to_header(), overwrite=True)
    return path, w.celestial


bounds = [[3, 5, 0], [35, 28, 3]]
source, wcs = fixture('rotated', 35, 202.4696)
field = query_links.footprint(wcs, bounds)
check('rectangle', 0 < field['width'] < .03 and 0 < field['height'] < .03 and field['width'] != field['height'])
xx, yy = np.meshgrid(np.linspace(2.5, 34.5, 17), np.linspace(4.5, 27.5, 17))
offset = wcs.pixel_to_world(xx, yy).icrs.transform_to(wcs.pixel_to_world(18.5, 16).icrs.skyoffset_frame())
check('rotated_enclosed', np.max(np.abs(offset.lon.wrap_at(180*u.deg).deg)) <= field['width']/2+1e-9 and
      np.max(np.abs(offset.lat.deg)) <= field['height']/2+1e-9)
_, wrap_wcs = fixture('wrap', 70, .0001)
wrapped = query_links.footprint(wrap_wcs, bounds)
check('ra_wrap', wrapped['width'] < .03 and 0 <= wrapped['ra'] < 360)
arcsec = query_links.footprint(wcs, bounds, 90, 'ARCSEC')
arcmin = query_links.footprint(wcs, bounds, 1.5, 'ARCMIN')
degrees = query_links.footprint(wcs, bounds, .025, 'DEGREES')
check('fov_units', all(abs(part['width']-.025) < 1e-12 and part['width'] == part['height']
                       for part in (arcsec, arcmin, degrees)))
check('circle_encloses', field['radius'] >= max(field['width'], field['height'])/2)
cursor = query_links.cursor_field(wcs, [18.5, 16, 1])
check('cursor_centre', abs(cursor['ra']-wcs.pixel_to_world(18.5,16).ra.deg) < 1e-10)
check('cursor_default_arcmin', abs(cursor['width']-3.5/60) < 1e-12)
check('cursor_explicit_units', abs(query_links.cursor_field(wcs,[18.5,16,1],90,'ARCSEC')['width']-.025) < 1e-12)
real_wcs, _ = survey_science.celestial(check_input('AGESM33_Smaller.fits'))
real_field = query_links.footprint(real_wcs, [[80, 60, 0], [120, 100, 3]])
check('bounded_m33_header', 0 <= real_field['ra'] < 360 and -90 < real_field['dec'] < 90 and
      0 < real_field['width'] < 1 and 0 < real_field['height'] < 1)

settings = dict(ned=True, simbad=True, images=True, ned_mode='MODERN',
                redshifts_only=True, image_server='SDSS', types=['GROUPS:GALAXIES'])
for server in ('SDSS', 'LEGACY', 'GALEX', 'PANSTARRS', 'DSS2', 'DSS2_COLOR', '2MASS', '2MASS_COLOR', 'CUSTOM'):
    settings['image_server'] = server
    links = query_links.links(field, settings, 'CDS/P/DSS2/color')
    check(server+'_three_links', len(links) == 3 and all(urlparse(link['url']).scheme == 'https' for link in links))
    check(server+'_type_warning', any('Selected SIMBAD types applied' in note for note in links[1]['notes']) and
          any('Catalogue filters are not applied' in note for note in links[2]['notes']) and
          '/conesearch' in links[0]['url'])
    if server == 'SDSS':
        params = parse_qs(urlparse(links[-1]['url']).query)
        check('sdss_rectangle', int(params['width'][0]) != int(params['height'][0]) and
              float(params['scale'][0])*int(params['width'][0]) >= field['width']*3600)
    if server in ('DSS2', '2MASS'):
        params = parse_qs(urlparse(links[-1]['url']).query)
        check(server+'_irsa', params['mode'] == ['getResult'] and 'subsetsize' in params and
              params['locstr'] == [f"{field['ra']:.8f} {field['dec']:+.8f}"] and params['reproject'] == ['true'])
    if server in ('DSS2_COLOR', '2MASS_COLOR'):
        check(server+'_hips_colour', '/color' in parse_qs(urlparse(links[-1]['url']).query)['survey'][0])
    if server == 'GALEX':
        check('galex_fov_aspect', float(parse_qs(urlparse(links[-1]['url']).query)['fov'][0]) >= field['height']*2.5-1e-8)
    if server == 'CUSTOM':
        check('custom_hips', parse_qs(urlparse(links[-1]['url']).query)['survey'] == ['CDS/P/DSS2/color'])
settings['images'] = False
ned, simbad = query_links.links(field, settings)
check('ned_redshift', parse_qs(urlparse(ned['url']).query)['z_constraint'] == ['Available'])
check('modern_standard_page', '/conesearch' in ned['url'] and '/tap/' not in ned['url'])
check('simbad_redshift', 'redshift > -1' in parse_qs(urlparse(simbad['url']).query)['Criteria'][0])
check('simbad_forced_html', parse_qs(urlparse(simbad['url']).query)['output.format'] == ['HTML'])
check('simbad_galaxy_excludes_qso', "'QSO'" not in parse_qs(urlparse(simbad['url']).query)['Criteria'][0] and "'GiG'" in parse_qs(urlparse(simbad['url']).query)['Criteria'][0])
for group, _, _ in query_links.query_types.GROUPS:
    predicate, warning = query_links.simbad_type_filter(['GROUPS:'+group])
    check('simbad_group_'+group, not warning and (bool(predicate) or group == 'ALL'))
predicate, warning = query_links.simbad_type_filter(['SIMBAD:G', 'SIMBAD:PN'])
check('simbad_native_or', all("'"+code+"'" in predicate for code in ('G','Sy2','PN')) and "'QSO'" not in predicate and not warning)
predicate, warning = query_links.simbad_type_filter(['NED:G'])
check('simbad_ned_not_mapped', not predicate and 'not applied' in warning)
predicate, warning = query_links.simbad_type_filter(['NED:G', 'SIMBAD:G'])
check('simbad_mixed_no_warning', "'Sy2'" in predicate and not warning)
predicate, warning = query_links.simbad_type_filter(['NED:G', 'GROUPS:GALAXIES'])
check('simbad_basic_no_warning', "'Sy2'" in predicate and not warning)
predicate, warning = query_links.simbad_type_filter(['SIMBAD:G', 'SIMBAD:invalid'])
check('simbad_unknown_not_narrowed', not predicate and 'cannot express' in warning)
plain = query_links.links(field, dict(settings, redshifts_only=False, types=[]))[1]
check('simbad_coordinate_html', '/sim-coo?' in plain['url'] and parse_qs(urlparse(plain['url']).query)['output.format'] == ['HTML'])
only_types = query_links.links(field, dict(settings, redshifts_only=False, types=['SIMBAD:G']))[1]
check('simbad_types_without_z', "'Sy2'" in parse_qs(urlparse(only_types['url']).query)['Criteria'][0] and 'redshift' not in parse_qs(urlparse(only_types['url']).query)['Criteria'][0])
settings['ned_mode'] = 'CLASSIC'
check('classic_link', '/cgi-bin/objsearch' in query_links.links(field, settings)[0]['url'])
classic = query_links.links(field, settings)[0]
classic_params = parse_qs(urlparse(classic['url']).query)
check('classic_galaxy_filter', classic_params['ot_include'] == ['ANY'] and
      'Galaxies' in classic_params['in_objtypes1'] and 'PofG' in classic_params['in_objtypes3'] and
      'QSO' in classic_params['ex_objtypes1'] and 'ex_objtypes3' not in classic_params)
range_field = dict(field, redshift_range=(-.005, .012))
settings['in_range'] = True
range_links = query_links.links(range_field, settings)
check('ned_range', parse_qs(urlparse(range_links[0]['url']).query)['z_constraint'] == ['Between'] and
      parse_qs(urlparse(range_links[0]['url']).query)['z_value2'] == ['0.012'])
check('simbad_range', 'redshift >= -0.005 & redshift <= 0.012' in parse_qs(urlparse(range_links[1]['url']).query)['Criteria'][0])
settings['in_range'] = False
spec = coordinates.Source(source, '1.42 GHz')
for z in (-.01, 0, .03):
    check('inverse_redshift_'+str(z), abs(navigation_coordinates.to_redshift(spec,
          navigation_coordinates.from_redshift(spec,z))-z) < 1e-9)
settings['types'] = ['NED:G_Lens', 'NED:G']
classic = query_links.links(field, settings)[0]
check('classic_unsupported_not_narrowed', 'in_objtypes1' not in parse_qs(urlparse(classic['url']).query) and
      any('cannot express every selected type' in note for note in classic['notes']))
settings['types'] = ['GROUPS:GALAXIES']

settings['ned'] = settings['simbad'] = False
settings['images'] = True
settings['image_server'] = 'PANSTARRS'
large = dict(field, width=2, height=1.4, radius=1.2)
check('panstarrs_large_fallback', 'AladinLite' in query_links.links(large, settings)[0]['url'])
settings['image_server'] = 'DSS2'
check('irsa_large_fallback', 'AladinLite' in query_links.links(large, settings)[0]['url'])
tiny = dict(field, width=1/600, height=1/600, radius=.0012)
check('irsa_minimum', parse_qs(urlparse(query_links.links(tiny, settings)[0]['url']).query)['subsetsize'] == ['0.100000'])
settings['ned'] = True; settings['images'] = False; settings['ned_mode'] = 'MODERN'
try: query_links.links(large, settings)
except ValueError as exc: check('ned_radius_limit', '60 arcmin' in str(exc))
else: raise AssertionError('NED oversized radius accepted.')

target = query_links.index(OUT, [('<Unsafe & name>', field, [ned, simbad]), ('second', wrapped, [ned])])
html = target.read_text(encoding='utf-8')
check('index_escaped', '&lt;Unsafe &amp; name&gt;' in html and '<Unsafe & name>' not in html)
check('index_links', html.count('target="_blank"') == 4 and 'Other SIMBAD site' in html and 'second' in html)

check('overview_once', html.count('No redshift filter.') <= 2 and html.count('Object-type choices are not applied') == 1 and 'Read the notes' not in html)

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled_analysis.filepath = str(source)
p = scene.frelled_queries
p.ned = True; p.simbad = True; p.images = False
bpy.ops.mesh.primitive_cube_add()
owner = bpy.context.object
owner['frelled_region'] = 'CUBOID'
opened = []
queries.webbrowser.open = lambda url: opened.append(url) or True
original_select=queries.simbad_service.select
queries.simbad_service.select=lambda:queries.simbad_service.ROOTS[0]
def run_query():
    result=bpy.ops.frelled.query_placeholder(action='RUN')
    deadline=time.monotonic()+2
    while queries._web_job is not None and time.monotonic()<deadline:
        queries.poll_web()
        time.sleep(.001)
    assert queries._web_job is None
    return result
check('run_operator', run_query() == {'FINISHED'} and len(opened) == 2)
check('single_region_direct', all(url.startswith('https:') for url in opened))
check('run_no_import', 'PLACEHOLDER' not in p.status)
p.redshifts_only = True
check('redshift_direct_pages', run_query() == {'FINISHED'} and
      len(opened) == 4 and opened[-1].startswith('https:') and 'external page' in p.status)
p.redshifts_only = False
p.import_objects = True
started = []
original_start = queries.query_import.start
queries.query_import.start = lambda context, entries, settings, **kwargs: started.append((entries, settings))
check('import_started', run_query() == {'FINISHED'} and
      len(started) == 1 and len(started[0][0]) == 1 and started[0][1]['ned'] and
      started[0][1]['simbad'] and len(opened) == 5)
check('import_enables_redshifts', started[0][1]['redshifts_only'])
queries.query_import.start = original_start
check('run_index', Path(url2pathname(urlparse(opened[-1]).path)).exists())
pending_html = Path(url2pathname(urlparse(opened[-1]).path)).read_text(encoding='utf-8')
check('import_notice_in_index', 'Catalogue import requested' in pending_html)
p.ned = p.simbad = p.images = False
p.object_provider = 'NED'; p.fov = 150
queries.query_import.start = lambda context, entries, settings, **kwargs: started.append((entries, settings))
check('objects_only_large_field', run_query() == {'FINISHED'} and
      len(opened) == 5 and len(started) == 2 and started[-1][0][0][2]['radius'] > 1 and
      started[-1][1]['object_provider'] == 'NED')
queries.query_import.start = original_start
p.ned = p.simbad = True; p.fov = 0; p.object_provider = 'BOTH'
p.import_objects = False
p.redshifts_only = False  # The remaining browser-only cases deliberately request all objects.
bpy.ops.mesh.primitive_cube_add(location=(5, 0, 5))
second = bpy.context.object
second['frelled_region'] = 'CUBOID'
owner.select_set(True)
check('multi_region_one_index', run_query() == {'FINISHED'} and
      len(opened) == 6 and '2 region(s)' in p.status and
      Path(url2pathname(urlparse(opened[-1]).path)).read_text(encoding='utf-8').count('<section>') == 2)
bpy.ops.object.select_all(action='DESELECT')
scene.cursor.location = (20, 1, 16)
check('cursor_query', run_query() == {'FINISHED'} and
      len(opened) == 8 and '3D cursor' in p.status)
scene.frelled_analysis.filepath = str(check_input('AGESM33_Smaller.fits'))
bpy.ops.mesh.primitive_cube_add(location=(100, 300, 80))
real_owner = bpy.context.object
real_owner.scale = (5, 2, 5)
real_owner['frelled_region'] = 'CUBOID'
p.types.clear(); p.ned = True; p.simbad = False; p.images = False
p.redshifts_only = True
check('m33_range_auto', p.in_range and run_query() == {'FINISHED'} and
      len(opened) == 9)
real_params = parse_qs(urlparse(opened[-1]).query)
check('m33_range_link', real_params['z_constraint'] == ['Between'] and
      float(real_params['z_value1'][0]) < float(real_params['z_value2'][0]))
queries.simbad_service.select=original_select
viewer.unregister()

(OUT/'checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('QUERY_LINK_CHECKS', len(report), sorted(report))
