"""M33-only Navigation science and Blender lifecycle checks, no network needed."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import json, sys
import numpy as np
import bpy
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy import units as u
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/navigation'); OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import navigation as nav, navigation_coordinates as nc, coordinates, modes, analysis
from viewer.resolve_source import parse_simbad
viewer.register();check_setup_project(); s=bpy.context.scene; s['frelled_viewer']=True
a=s.frelled_analysis; p=s.frelled_navigation
s.frelled.filepath=str(check_input('M33.fits'))
s.frelled.spectral_stretch=3.75
report={}
def check(name, value):
    assert value,name
    report[name]=True
def close(actual, expected, atol=1e-3):
    assert np.allclose(actual,expected,atol=atol,rtol=0),(actual,expected)

with fits.open(a.filepath) as hdus: data=np.asarray(hdus[0].data)
src=nav.source(s)
for sky in ('ICRS','GALACTIC'):
    p.sky=sky
    for convention in ('DEFAULT','FELO','VELO','RELATIVISTIC','FREQ','REDSHIFT','PIXELS'):
        a.convention=convention
        src=nav.source(s)
        assert src.celestial is not None and src.spec_wcs is not None
        for pixel in ((150,135,40),(0,0,0),(299,269,79)):
            physical=src.evaluate([pixel])[0]
            close(nc.inverse(src,physical,[140,130,30]),pixel,1e-5)
        check('inverse_'+sky+'_'+convention,True)
        check('spectral_label_'+convention,p.spectral_title==src.spec_title)
a.convention='DEFAULT';p.sky='ICRS'
pixels=np.array([150.,135.,40.])
for projection in ('XY','XZ','ZY'):
    s['frelled_projection']=projection
    p.pixels=pixels
    close(s.cursor.location,nav.to_world(s,pixels))
    close(nav.cursor_pixels(s),pixels)
    old_cursor=tuple(s.cursor.location)
    nav.where(s)
    close(s.cursor.location,old_cursor)
    nav.take(s)
    close(nav.cursor_pixels(s),pixels,.003)
    check('cursor_roundtrip_'+projection,True)
    # Direct cursor movement is intentionally not a callback into the fields.
    before=tuple(p.pixels)
    s.cursor.location.x+=10
    check('cursor_does_not_update_fields_'+projection,tuple(p.pixels)==before)
    nav.centre(s)
    close(s.cursor.location,(150,150,135))
    check('centre_'+projection,True)
    result=nc.peak(nav.source(s),pixels,projection)
    axis={'XY':2,'XZ':1,'ZY':0}[projection]
    selection=[int(pixels[2]),int(pixels[1]),int(pixels[0])];selection[2-axis]=slice(None)
    line=data[tuple(selection)]; finite=np.isfinite(line)
    assert result[axis]==np.argmax(np.where(finite,line,-np.inf))
    close(np.delete(result,axis),np.delete(pixels,axis))
    check('peak_'+projection,True)
    outside=pixels.copy();outside[(axis+1)%3]=-10
    try: nc.peak(nav.source(s),outside,projection)
    except ValueError: pass
    else: raise AssertionError('Outside peak accepted')

cursor=tuple(s.cursor.location)
p.longitude=15.5;p.latitude=-.25
close((p.lon_major,p.lon_minute,p.lon_second),(1,2,0))
check('negative_zero_degree_sign',p.lat_negative and p.lat_major==0 and p.lat_minute==15)
p.lat_minute=30;close(p.latitude,-.5,1e-6)
p.lon_second=30;close(p.longitude,15.625,1e-6)
check('sexagesimal_edits_do_not_move_cursor',tuple(s.cursor.location)==cursor)
sky=SkyCoord(p.longitude*u.deg,p.latitude*u.deg,frame='icrs').galactic
p.sky='GALACTIC';close((p.longitude,p.latitude),(sky.l.deg,sky.b.deg),3e-5)
p.sky='ICRS';close((p.longitude,p.latitude),(15.625,-.5),3e-5)
check('coordinate_switch_preserves_position',tuple(s.cursor.location)==cursor)

saved=(p.longitude,p.latitude,p.spectral,tuple(p.pixels),tuple(s.cursor.location))
nav.apply_lookup(s,{'error':'not found'})
check('lookup_failure_keeps_values',saved==(p.longitude,p.latitude,p.spectral,tuple(p.pixels),tuple(s.cursor.location)))
result=dict(ra=23.4620690622,dec=30.660175112,redshift=None,provider='SIMBAD')
nav.apply_lookup(s,result)
check('lookup_missing_spectral_retains_value',p.spectral==saved[2])
check('lookup_does_not_move_cursor',tuple(s.cursor.location)==saved[-1] and tuple(p.pixels)==saved[-2])
result['redshift']=-.000598
nav.apply_lookup(s,result)
close(p.spectral,-.000598*299792.458,.0001)
check('catalogue_redshift_to_native_optical',True)
a.convention='REDSHIFT';nav.apply_lookup(s,result);close(p.spectral,-.000598,1e-9)
check('catalogue_redshift_output',True)
a.convention='PIXELS';nav.apply_lookup(s,result)
check('pixel_axes_still_use_WCS',p.spectral_title=='Optical velocity [km/s]')
check('SIMBAD_parser',parse_simbad('::data::\nFRELLED_RESULT|23.4620690622|30.660175112|-0.000598')['redshift']==-.000598)
check('SIMBAD_missing_redshift',parse_simbad('FRELLED_RESULT|23.46|30.66|~')['redshift'] is None)

# Original-index mapping is independent of sparse displayed slices.
s['frelled_dataset']='navigation-check'
modes._manifests['navigation-check']=dict(shape=[80,270,300],indices={'XY':[0,20,40,79]},projections={'XY':['a','b','c','d']})
s['frelled_mode']='2D';s['frelled_projection']='XY'
# Do not invoke real slice handlers without geometry; inspect chosen timeline frame.
handlers=list(bpy.app.handlers.frame_change_pre)
bpy.app.handlers.frame_change_pre.clear()
try:
    nav.place(s,[150,135,39]);check('sparse_2d_frame',s.frame_current==3)
finally: bpy.app.handlers.frame_change_pre.extend(handlers)
del s['frelled_dataset'];modes._manifests.pop('navigation-check');s['frelled_mode']='3D'

area=next(ar for ar in bpy.context.screen.areas if ar.type=='VIEW_3D')
region=next(r for r in area.regions if r.type=='WINDOW')
with bpy.context.temp_override(area=area,region=region):
    for projection in ('XY','XZ','ZY'):
        assert bpy.ops.frelled.navigate(action=projection)=={'FINISHED'}
        direction=area.spaces.active.region_3d.view_rotation @ __import__('mathutils').Vector((0,0,1))
        check('view_button_'+projection,abs(direction[{'XY':1,'XZ':2,'ZY':0}[projection]])>.999)
    before=area.spaces.active.region_3d.view_perspective
    bpy.ops.frelled.navigate(action='ORTHO')
    check('ortho_toggle',area.spaces.active.region_3d.view_perspective!=before)
    p.pixels=pixels
    assert bpy.ops.frelled.navigate(action='WHERE')=={'FINISHED'}
    assert bpy.ops.frelled.navigate(action='TAKE')=={'FINISHED'}
    assert bpy.ops.frelled.navigate(action='PEAK')=={'FINISHED'}
    assert bpy.ops.frelled.navigate(action='CENTRE')=={'FINISHED'}
    check('actual_navigation_operators',True)

before=tuple(s.cursor.location);s.frelled.spectral_stretch=0
try:nav.where(s)
except ValueError:pass
else:raise AssertionError('Zero stretch inverse accepted')
check('zero_stretch_clear_error',tuple(s.cursor.location)==before)
nav.centre(s);close(s.cursor.location,(150,0,135))
check('zero_stretch_centre',True)
s.frelled.spectral_stretch=3.75
nav.centre(s)
p.spectral=-123.456
saved=(p.longitude,p.latitude,p.spectral,list(p.pixels),tuple(s.cursor.location))
check_save(filepath=str(OUT/'M33-navigation.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-navigation.blend'))
s=bpy.context.scene;p=s.frelled_navigation
close((p.longitude,p.latitude,p.spectral),saved[:3]);close(p.pixels,saved[3]);close(s.cursor.location,saved[4])
check('save_reopen_fields_and_cursor',True)
viewer.unregister();viewer.register();check('reregistration',True)
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('NAVIGATION CHECKS PASSED',json.dumps(report))
