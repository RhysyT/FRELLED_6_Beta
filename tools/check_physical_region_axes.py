"""Physical offsets, spectral preservation, units, systemic distance and lifecycle."""
from regression_paths import input_fits as check_input
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
import numpy as np
from astropy import units as u
from astropy.constants import c
from astropy.coordinates import SkyCoord
from astropy.io import fits
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Physical region axes')
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import coordinates as co, physical_axes as ph, axes, regions, region_axes, analysis, region_history, saving, project_folder

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def fails(label, function):
    try: function()
    except ValueError: checks.append(label)
    else: raise AssertionError(label)

def select(*objects):
    for ob in bpy.context.selected_objects: ob.select_set(False)
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0] if objects else None

rest = 1420405750.
z = .02
speed = c.to_value(u.km/u.s)
options = dict(distance=1., distance_unit='Mpc', use_systemic=False, hubble=71.)
bounds = np.array([[4.5,4.5,3.],[28.5,28.5,13.]])
centre = bounds.mean(axis=0)
base_header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='FREQ',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='Hz', CRPIX1=17., CRPIX2=17., CRPIX3=9.,
    CRVAL1=359.99, CRVAL2=75., CRVAL3=rest/(1+z), CDELT1=-.01, CDELT2=.01,
    CDELT3=-10000., RESTFRQ=rest))
angle = math.radians(25)
base_header.update(PC1_1=math.cos(angle), PC1_2=-math.sin(angle),
                   PC2_1=math.sin(angle), PC2_2=math.cos(angle))
source_path = OUT/'rotated-wrap.fits'
fits.writeto(source_path, np.zeros((16,32,32), dtype=np.float32), base_header, overwrite=True)
source = co.Source(source_path, '1420.40575 MHz')
adapter = ph.PhysicalSource(source, *bounds, options)
model = co.build_model(source_path, bounds=bounds, physical=options)
wcs = co.build_model(source_path, bounds=bounds)
check('Both physical axes share suitable offset units', model['titles'][:2] == ['RA offset [kpc]', 'Dec offset [kpc]'])

def expected_offsets(sky, origin):
    # Independent spherical rotation into the centre's east/north frame.
    lon, lat = np.deg2rad(sky).T
    lon0, lat0 = np.deg2rad(origin)
    delta = lon-lon0
    east = np.arctan2(np.cos(lat)*np.sin(delta),
        np.sin(lat0)*np.sin(lat)+np.cos(lat0)*np.cos(lat)*np.cos(delta))
    north = np.arcsin(np.sin(lat)*np.cos(lat0)-np.cos(lat)*np.sin(lat0)*np.cos(delta))
    return np.column_stack((east,north))*1e6/ph.UNITS[adapter.unit]

for projection, offset in co.OFFSETS.items():
    adapter.set_projection(offset)
    check(projection+' centre is zero', np.allclose(adapter.evaluate([centre-offset])[0,:2], 0, atol=1e-9))
    original = [e for e in wcs['projections'][projection]['edges'] if e['axis']==2]
    spectral = [e for e in model['projections'][projection]['edges'] if e['axis']==2]
    check(projection+' spectral world ticks unchanged', original == spectral)
    errors = []
    for edge in model['projections'][projection]['edges']:
        if edge['coordinate'] == 2: continue
        for tick in edge['ticks']:
            sky = source.evaluate([np.array(tick['anchor'])-offset])[:,:2]
            origin = source.evaluate([centre-offset])[0,:2]
            expected = expected_offsets(sky, origin)[0,edge['coordinate']]
            errors.append(abs(expected-tick['value'])/edge['step'])
    check(projection+' ticks match independent spherical offsets across RA wrap at high declination', bool(errors) and max(errors)<1e-5)
    # Retain Astropy as an independent oracle for the cached rotation used by
    # the production tick solver. Cover vector and scalar evaluation paths.
    points=np.random.default_rng(17).uniform(bounds[0],bounds[1],size=(257,3))-offset
    sky=source.evaluate(points)[:,:2]
    origin=source.evaluate([centre-offset])[0,:2]
    reference=SkyCoord(*origin,unit=u.deg,frame=adapter.frame)
    lon,lat=reference.spherical_offsets_to(SkyCoord(sky[:,0],sky[:,1],unit=u.deg,frame=adapter.frame))
    expected=np.column_stack((lon.rad,lat.rad))*adapter.distance/ph.UNITS[adapter.unit]
    check(projection+' cached batch rotation matches Astropy',np.allclose(adapter.evaluate(points)[:,:2],expected,rtol=1e-10,atol=1e-9))
    check(projection+' cached scalar rotation matches Astropy',np.allclose(adapter.evaluate(points[:1])[0,:2],expected[0],rtol=1e-10,atol=1e-9))
check('Physical ticks include both signs and zero', all(
    {np.sign(t['value']) for e in model['projections']['XY']['edges'] if e['coordinate']==axis for t in e['ticks'] if t['major']} >= {-1,0,1}
    for axis in (0,1)))

for unit, value in [('pc', 1e6), ('kpc', 1000), ('Mpc', 1), ('Gpc', .001)]:
    other = ph.PhysicalSource(source, *bounds, dict(options, distance=value, distance_unit=unit))
    other.set_projection(co.OFFSETS['XY']); adapter.set_projection(co.OFFSETS['XY'])
    points = np.array([[8.,12.,6.], [25.,22.,9.]])
    check(unit+' distance converts consistently', np.allclose(other.evaluate(points), adapter.evaluate(points)))
double = ph.PhysicalSource(source, *bounds, dict(options, distance=2))
double.set_projection(co.OFFSETS['XY'])
check('Offsets scale linearly with manual distance', np.allclose(double.evaluate(points)[:,:2], adapter.evaluate(points)[:,:2]*2))
pixel_model=co.build_model(source_path,bounds=bounds,convention='PIXELS',physical=options)
check('Physical spatial axes also work with pixel spectral labels',pixel_model['titles'][:2]==model['titles'][:2] and pixel_model['titles'][2]=='Z [pixels]')
galactic=ph.PhysicalSource(co.Source(source_path,'1420.40575 MHz',sky='GALACTIC'),*bounds,options)
galactic.set_projection(co.OFFSETS['XY'])
check('Galactic Analysis coordinates retain a zero-centred physical frame',galactic.sky_titles()[0].startswith('Longitude offset') and np.allclose(galactic.evaluate([centre-co.OFFSETS['XY']])[0,:2],0,atol=1e-9))
sky=galactic.spatial.evaluate(points)[:,:2]
origin=galactic.spatial.evaluate([centre-co.OFFSETS['XY']])[0,:2]
reference=SkyCoord(*origin,unit=u.deg,frame='galactic')
lon,lat=reference.spherical_offsets_to(SkyCoord(sky[:,0],sky[:,1],unit=u.deg,frame='galactic'))
expected=np.column_stack((lon.rad,lat.rad))*galactic.distance/ph.UNITS[galactic.unit]
check('Cached Galactic rotation matches Astropy',np.allclose(galactic.evaluate(points)[:,:2],expected,rtol=1e-10,atol=1e-9))
for unit, distance in [('pc',1e-6),('Mpc',1e3),('Gpc',1e6)]:
    large=ph.PhysicalSource(source,*bounds,dict(options,distance=distance))
    check('Automatic offset units '+unit,large.unit==unit)

systemic = dict(options, use_systemic=True)
for convention in ('DEFAULT','FELO','VELO','RELATIVISTIC','FREQ','REDSHIFT','PIXELS'):
    alternate = co.Source(source_path, '1420.40575 MHz', convention)
    result = ph.PhysicalSource(alternate, *bounds, systemic)
    check(convention+' systemic distance uses cz/H0', np.isclose(result.distance, speed*z/71*1e6, rtol=1e-10))
check('H0 changes distance inversely', np.isclose(ph.distance_pc(source, centre, dict(systemic, hubble=142)), speed*z/142*1e6))
for kind, unit, value, increment in [
    ('VRAD', 'm/s', speed*z/(1+z)*1000, 1000), ('VOPT','m/s',speed*z*1000,1000),
    ('VELO','m/s', speed*((1+z)**2-1)/((1+z)**2+1)*1000,1000),
    ('ZOPT','',z,.00001), ('BETA','',((1+z)**2-1)/((1+z)**2+1),.00001),
    ('WAVE','m',(rest*u.Hz).to_value(u.m,equivalencies=u.spectral())*(1+z),.000001)]:
    header = base_header.copy(); header['CTYPE3']=kind; header['CUNIT3']=unit
    header['CRVAL3']=value; header['CDELT3']=increment
    path = OUT/(kind+'.fits'); fits.writeto(path, np.zeros((16,32,32),dtype=np.float32),header,overwrite=True)
    native = co.Source(path, '1420.40575 MHz')
    check(kind+' native spectral WCS gives equivalent Hubble distance', np.isclose(ph.distance_pc(native,centre,systemic),speed*z/71*1e6,rtol=1e-9))
for value in (0, -1, float('nan')):
    fails('Reject invalid manual distance '+str(value), lambda value=value: ph.distance_pc(source,centre,dict(options,distance=value)))
    fails('Reject invalid H0 '+str(value), lambda value=value: ph.distance_pc(source,centre,dict(systemic,hubble=value)))
missing=OUT/'missing-wcs.fits'
fits.writeto(missing,np.zeros((16,32,32),dtype=np.float32),overwrite=True)
fails('Reject physical offsets without celestial WCS',lambda: ph.PhysicalSource(co.Source(missing,'1420.40575 MHz'),*bounds,options))
header=base_header.copy();header['CTYPE3']='LINEAR';header['CUNIT3']=''
fits.writeto(missing,np.zeros((16,32,32),dtype=np.float32),header,overwrite=True)
missing_spectral=co.Source(missing,'1420.40575 MHz')
fails('Reject systemic distance without spectral WCS',lambda:ph.distance_pc(missing_spectral,centre,systemic))
check('Manual distance works without spectral WCS',ph.PhysicalSource(missing_spectral,*bounds,options).distance==1e6)

viewer.register()
scene = bpy.context.scene; scene['frelled_viewer'] = True
project_folder.set_directory(scene, str(OUT/'Project'))
scene.frelled_analysis.filepath = str(check_input('M33.fits'))
check('M33 main WCS axes still draw', analysis.redraw(scene))
main_science = axes.model(scene)
a = regions.create(bpy.context, 'Physical_001','CUBOID',(150,80,135),np.diag((120,80,100)))
b = regions.create(bpy.context, 'Physical_002','CUBOID',(110,70,100),np.diag((50,40,60)))
select(a,b)
p = scene.frelled_mapping.axes
check('New controls default to WCS and H0 71', p.coordinate_mode == 'WCS' and p.hubble == 71 and not p.use_systemic)
p.coordinate_mode='PHYSICAL'; p.distance=.84; p.distance_unit='Mpc'
region_axes.generate(bpy.context)
coll = next(v for v in region_axes.collections(scene) if v['frelled_mapping_region']==a)
other = next(v for v in region_axes.collections(scene) if v['frelled_mapping_region']==b)
saved = json.loads(other['frelled_region_axes_model'])
check('M33 manual physical model stores its distance', np.isclose(json.loads(coll['frelled_region_axes_model'])['physical']['distance_pc'],840000.))
select(a); axes.set_view(scene,Vector((0,0,1)))
with patch.object(axes,'capture_view'): bpy.ops.frelled.redraw_axes()
check('Physical axes support selected XZ redraw', json.loads(coll['frelled_region_axes_layout'])[0]=='XZ')
check('Physical axes leave main world model intact', axes.model(scene)==main_science)
scene.frelled_mapping.product = 'AXES'
check('Physical axes fixture saves through project saver', saving.save_project(str(OUT/'Project/physical-axes.blend')) == {'FINISHED'})
p.use_systemic=True
before=set(region_axes.collections(scene))
fails('M33 blueshift requires manual distance',lambda: region_axes.generate(bpy.context))
check('Failed physical generation preserves existing collections', set(region_axes.collections(scene))==before)
p.use_systemic=False; p.coordinate_mode='WCS'
region_axes.generate(bpy.context)
replacement=next(v for v in region_axes.collections(scene) if v['frelled_mapping_region']==a)
check('WCS regeneration restores spatial world coordinates', 'physical' not in json.loads(replacement['frelled_region_axes_model']))
check('Regeneration leaves unselected physical snapshot intact', json.loads(other['frelled_region_axes_model'])==saved)
history = region_history.map_parameters(scene,'AXES')['map']
check('Region history captures physical coordinate controls', all(key in history for key in ('coordinate_mode','distance','distance_unit','use_systemic','hubble')))
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2))
print(f'{len(checks)} checks passed. Evidence: {OUT}',flush=True)
