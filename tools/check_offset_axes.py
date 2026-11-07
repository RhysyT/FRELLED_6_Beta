"""Main/region offset axes: independent sky oracle, saved controls and snapshots."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import bpy
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import (analysis, axes, coordinates as co, physical_axes as ph,
                    project_folder, region_axes, region_history, regions, saving, work_paths)
OUT = work_paths.directory('Offset axes')
bpy.context.preferences.use_preferences_save = False
checks = []


def check(name, condition):
    assert condition, name
    checks.append(name)


def select(*objects):
    for ob in bpy.context.selected_objects: ob.select_set(False)
    for ob in objects: ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]


header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='FREQ',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='Hz', CRPIX1=17., CRPIX2=17., CRPIX3=9.,
    CRVAL1=359.99, CRVAL2=75., CRVAL3=1420405750./1.02,
    CDELT1=-.01, CDELT2=.01, CDELT3=-10000., RESTFRQ=1420405750.,
    PC1_1=.8, PC1_2=-.6, PC2_1=.6, PC2_2=.8))
path = OUT/'rotated-wrap.fits'
fits.writeto(path, np.zeros((16,32,32), dtype=np.float32), header, overwrite=True)
lower, upper = np.array([4.5,4.5,3.]), np.array([28.5,28.5,13.])
centre = (lower+upper)/2
options = dict(distance=.84, distance_unit='Mpc', use_systemic=False, hubble=71.)

for sky in ('NATIVE', 'ICRS', 'GALACTIC'):
    base = co.Source(path, '1420.40575 MHz', sky=sky)
    adapter = ph.AngularSource(base, lower, upper)
    model = co.build_model(path, sky=sky, bounds=(lower,upper), angular=True)
    world = co.build_model(path, sky=sky, bounds=(lower,upper))
    check(sky+' uses arcmin for this footprint', adapter.unit == 'arcmin')
    for projection, offset in co.OFFSETS.items():
        adapter.set_projection(offset)
        check(sky+' '+projection+' origin is zero',
              np.allclose(adapter.evaluate([centre-offset])[0,:2],0,atol=1e-9))
        points = np.random.default_rng(23).uniform(lower,upper,size=(257,3))-offset
        origin = base.evaluate([centre-offset])[0,:2]
        sky_values = base.evaluate(points)[:,:2]
        reference = SkyCoord(*origin, unit=u.deg, frame=adapter.frame)
        lon,lat = reference.spherical_offsets_to(SkyCoord(*sky_values.T, unit=u.deg, frame=adapter.frame))
        expected = np.column_stack((lon.to_value(u.arcmin),lat.to_value(u.arcmin)))
        check(sky+' '+projection+' matches Astropy spherical offsets',
              np.allclose(adapter.evaluate(points)[:,:2], expected, rtol=1e-10,atol=1e-9))
        edges = model['projections'][projection]['edges']
        check(sky+' '+projection+' retains spectral ticks',
              [e for e in edges if e['axis']==2] == [e for e in world['projections'][projection]['edges'] if e['axis']==2])
        errors = []
        for edge in edges:
            if edge['coordinate']==2: continue
            for tick in edge['ticks']:
                sky_tick = base.evaluate([np.array(tick['anchor'])-offset])[0,:2]
                lon,lat = reference.spherical_offsets_to(SkyCoord(*sky_tick,unit=u.deg,frame=adapter.frame))
                errors.append(abs((lon,lat)[edge['coordinate']].to_value(u.arcmin)-tick['value'])/edge['step'])
        check(sky+' '+projection+' tick solver agrees with Astropy', bool(errors) and max(errors)<1e-5)
    labels = [t['label'] for e in model['projections']['XY']['edges'] if e['coordinate']<2 for t in e['ticks'] if t['major']]
    check(sky+' labels contain negative, zero and explicit positive offsets',
          '0' in labels and any(s.startswith('-') for s in labels) and any(s.startswith('+') for s in labels))

for scale, unit in ((1e-6,'arcsec'),(.01,'arcmin'),(1.,'deg')):
    h = header.copy(); h['CDELT1']=-scale; h['CDELT2']=scale
    scaled = OUT/(unit+'.fits'); fits.writeto(scaled,np.zeros((16,32,32),dtype=np.float32),h,overwrite=True)
    check('Automatic angular units '+unit, co.build_model(scaled,angular=True)['angular']['offset_unit']==unit)

pixel = co.build_model(path,convention='PIXELS',angular=True)
check('Angular axes retain pixel spectral mode',pixel['titles'][2]=='Z [pixels]' and pixel['titles'][0]=='RA offset [arcmin]')
for sky in ('ANGULAR','PHYSICAL'):
    normal = co.Source(path,'1420.40575 MHz')
    other = co.Source(path,'1420.40575 MHz',sky=sky)
    check(sky+' leaves absolute coordinates for other analysis tasks',np.array_equal(normal.evaluate([centre]),other.evaluate([centre])))

viewer.register()
scene = bpy.context.scene; scene['frelled_viewer']=True
project_folder.set_directory(scene,str(OUT/'Project'))
p = scene.frelled_analysis; p.filepath=str(path)
check('Default main axes draw',analysis.redraw(scene))
world = axes.model(scene)
p.sky='PHYSICAL'; p.distance=.84
check('Main physical axes draw',analysis.redraw(scene))
physical = axes.model(scene)
check('Main physical model records cube centre',physical['physical']['centre']==[16.,16.,8.])
check('Main physical model matches direct region science',physical['projections']==co.build_model(path,physical=ph.settings(p))['projections'])
p.distance=1.68
check('Distance change marks pending',p.pending)
check('Distance change rebuilds main model',analysis.redraw(scene) and np.isclose(axes.model(scene)['physical']['distance_pc'],1680000.))
p.use_systemic=True
check('Main systemic distance draws',analysis.redraw(scene))
distance = axes.model(scene)['physical']['distance_pc']
p.hubble=142
check('H0 change rebuilds main model',analysis.redraw(scene) and np.isclose(axes.model(scene)['physical']['distance_pc'],distance/2))
previous = axes.model(scene)
p.use_systemic=False; p.distance=0
check('Invalid main distance retains applied model',not analysis.redraw(scene) and axes.model(scene)==previous)
p.distance=.84; p.hubble=71

a = regions.create(bpy.context,'Offset_001','CUBOID',(16,8,16),np.diag((24,10,24)))
b = regions.create(bpy.context,'Offset_002','CUBOID',(12,7,12),np.diag((8,4,8)))
select(a,b)
q = scene.frelled_mapping.axes
check('Region defaults retain absolute WCS',q.coordinate_mode=='WCS' and not q.angular_offset)
region_axes.generate(bpy.context)
check('Main physical selection leaves WCS regions absolute',all('physical' not in json.loads(c['frelled_region_axes_model']) and 'angular' not in json.loads(c['frelled_region_axes_model']) for c in region_axes.collections(scene)))
q.angular_offset=True
region_axes.generate(bpy.context)
coll = next(c for c in region_axes.collections(scene) if c['frelled_mapping_region']==a)
other = next(c for c in region_axes.collections(scene) if c['frelled_mapping_region']==b)
saved = json.loads(other['frelled_region_axes_model'])
check('Each region uses its own centre',json.loads(coll['frelled_region_axes_model'])['angular']['centre'] != saved['angular']['centre'])
select(a); axes.set_view(scene,Vector((0,0,1)))
with patch.object(axes,'capture_view'): region_axes.redraw(bpy.context)
check('Region angular snapshot supports XZ redraw',json.loads(coll['frelled_region_axes_layout'])[0]=='XZ')
q.coordinate_mode='PHYSICAL'; q.distance=.84
region_axes.generate(bpy.context)
check('Physical mode ignores remembered angular checkbox','physical' in json.loads(next(c for c in region_axes.collections(scene) if c['frelled_mapping_region']==a)['frelled_region_axes_model']))
check('Unselected region retains angular snapshot',json.loads(other['frelled_region_axes_model'])==saved)
q.coordinate_mode='WCS'; region_axes.generate(bpy.context)
check('History records angular choice',region_history.map_parameters(scene,'AXES')['map']['angular_offset'] is True)

p.sky='ANGULAR'
check('Main angular axes draw',analysis.redraw(scene))
check('Main angular model has no physical parameters','angular' in axes.model(scene) and 'physical' not in axes.model(scene))
p.sky='NATIVE'
check('Native main model remains unchanged',analysis.redraw(scene) and axes.model(scene)==world)
p.sky='PHYSICAL'; analysis.redraw(scene)
scene.frelled_mapping.product='AXES'
fixture = OUT/'Project/offset-axes.blend'
check('Save through project saver',saving.save_project(str(fixture))=={'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(fixture),use_scripts=False)
scene=bpy.context.scene; p=scene.frelled_analysis; q=scene.frelled_mapping.axes
check('Main physical settings and model survive reopen',p.sky=='PHYSICAL' and np.isclose(p.distance,.84) and axes.model(scene)['physical']['offset_unit']=='kpc')
check('Region angular setting and models survive reopen',q.angular_offset and all('angular' in json.loads(c['frelled_region_axes_model']) for c in region_axes.collections(scene)))
with patch.object(co,'build_model',side_effect=AssertionError('Unexpected rebuild')):
    check('Reopened main physical model reuses its settings',analysis.redraw(scene))
viewer.unregister()
check('Registration cleans up offset properties',not hasattr(bpy.types.Scene,'frelled_analysis'))
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2))
print(f'{len(checks)} offset axes checks passed. Evidence: {OUT}',flush=True)
