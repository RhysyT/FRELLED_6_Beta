"""Legacy mask detection, independent WCS expectations and Blender imports."""
import hashlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch
import bpy
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from mathutils import Vector
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
bpy.context.preferences.use_preferences_save=False
if not bpy.app.background:
    assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.view.show_splash=False
    bpy.context.preferences.view.smooth_view=0
import viewer
from viewer import project_folder, region_masks as masks, regions, saving, work_paths
OUT=work_paths.directory('Stage29 legacy regions');checks=[]
os.environ['FRELLED_IMAGE_REPOSITORY']=str(OUT/'Images')
os.environ['FRELLED_MANAGEMENT_SETTINGS']=str(OUT/'management.json')
def check(label,condition):
    assert condition,label
    checks.append(label)
def close(a,b):return np.allclose(a,b,atol=2e-6,rtol=1e-8)
def fails(label,fn,text=None):
    try:fn()
    except ValueError as exc:check(label,text is None or text in str(exc))
    else:raise AssertionError(label)
def file(name,content):
    path=OUT/name;path.write_text(content,encoding='utf-8-sig');return path
def choose(*objects):
    for ob in bpy.context.selected_objects:ob.select_set(False)
    for ob in objects:ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[-1] if objects else None
def state():return (tuple(bpy.context.scene.cursor.location),tuple(bpy.context.scene.frelled_navigation.pixels))
viewer.register();bpy.context.preferences.use_preferences_save=False
s=bpy.context.scene;s['frelled_viewer']=True
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
project_folder.set_directory(s,str(OUT/'Project'),adopt=False)
s.frelled.spectral_stretch=2.5
header=fits.Header(dict(CTYPE1='RA---TAN',CTYPE2='DEC--TAN',CTYPE3='VOPT',
                        CUNIT1='deg',CUNIT2='deg',CUNIT3='m/s',CRPIX1=20.5,CRPIX2=12.5,CRPIX3=1.,
                        CRVAL1=359.998,CRVAL2=-10.,CRVAL3=1e6,CDELT1=-.001,CDELT2=.001,CDELT3=-20000.,
                        RESTFRQ=1420405751.77,RADESYS='ICRS'))
source=OUT/'cube.fits';fits.writeto(source,np.zeros((32,24,40),dtype='f4'),header,overwrite=True)
s.frelled_analysis.filepath=str(source)
source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
pixel=np.array([12.25,8.75,9.5])
sky=WCS(header).all_pix2world([pixel],0)[0]
velocity=sky[2]/1000.
row=f'World_007_RegionWire {sky[0]:.17g} {sky[1]:.17g} {velocity:.17g} 80'
expected=(pixel+np.array([.5,.5,0]))[[0,2,1]]

# Literal old Blender X/Y/Z: Y is spectral, Z is the other sky coordinate.
blender=file('BlenderMask_001.txt','#Name Xpixel Ypixel Zpixel SizeX SizeY SizeZ\nPixel_003_RegionWire 12 9 8 4 6 10 # note\n')
record=masks.read(blender)[0]
check('Legacy Blender axes and full widths preserved',close(record[3],[12,9,8]) and close(record[4],np.diag([4,6,10])))
check('Display suffix stripped and cuboid inferred',record[:3]==('Pixel_003','CUBOID','PIXEL'))
for name,text in [('BlenderMask_headerless.txt','Pixel_3 12 9 8 4 6 10'),
                  ('blendermask_commas.txt','Name,Xpixel,Ypixel,Zpixel,SizeX,SizeY,SizeZ\nPixel_3_RegionWire,12,9,8,4,6,10'),
                  ('BlenderMask_tabs.txt','Pixel_003_RegionWire\t12\t9\t8\t4\t6\t10')]:
    r=masks.read(file(name,text))[0]
    check(name+' auto-detected',r[:3]==record[:3] and close(r[3],record[3]) and close(r[4],record[4]))
zero=masks.read(file('BlenderMask_zero.txt','My_Source_000_RegionWire 1 2 3 4 5 6'))[0]
check('Legacy zero counter becomes current 001',zero[0]=='My_Source_001')
whole=masks.read(file('BlenderMask_whole.txt','WholeCube_001_RegionWire 20 16 12 40 32 24'))[0]
check('WholeCube retains reserved current shape',whole[1]=='WHOLE_CUBE')
fails('Legacy rows require a recognised filename prefix',lambda:masks.read(file('arbitrary.txt','Pixel_001 1 2 3 4 5 6')))
fails('Wrong legacy structure rejected with line number',lambda:masks.read(file('BlenderMask_bad.txt','# header\nPixel_001 1 2 3')), 'Line 2')
fails('Nonfinite legacy values rejected',lambda:masks.read(file('BlenderMask_nan.txt','Pixel_001 1 nan 3 4 5 6')),'finite')
fails('Zero size rejected',lambda:masks.read(file('BlenderMask_flat.txt','Pixel_001 1 2 3 4 0 6')),'nonzero')
fails('Reserved names still rejected',lambda:masks.read(file('BlenderMask_reserved.txt','AxesLabel_001_RegionWire 1 2 3 4 5 6')),'reserved')

# Existing current formats and arbitrary filenames remain untouched.
modern=('Modern_002','CUBOID','PIXEL',np.array([3.,4.,5.]),np.diag([6.,7.,8.]))
for filename in ('current.txt','BlenderMask_current.txt','WCSMask_current.txt'):
    path=file(filename,masks.text([modern]));r=regions.prepare(s,path)[0]
    check(filename+' current format retained',r[:3]==modern[:3] and close(r[3],modern[3]) and close(r[4],modern[4]))

for filename,content in [('WCSMask_001.txt','#Name, RA, Dec, Velocity, VelWidth\n'+row),
                         ('WCSMask_headerless.txt',row),
                         ('wcsmask_commas.txt','Name,RA,Dec,Velocity,VelWidth\n'+','.join(row.split()))]:
    p=file(filename,content);before=state();r=regions.prepare(s,p)[0]
    check(filename+' sky/optical velocity centre',r[:3]==('World_007','CUBOID','PIXEL') and close(r[3],expected))
    check(filename+' 5x5 sky pixels and full spectral width',close(r[4],np.diag([5.,4.,5.])))
    check(filename+' preserves cursor/navigation',state()==before)
    for convention in ('PIXELS','VELO','FREQ'):
        s.frelled_analysis.convention=convention
        check(filename+' ignores display convention '+convention,close(regions.prepare(s,p)[0][3],expected))

# A frequency-axis cube has nonlinear optical velocities. Compute its expected
# channel endpoints analytically, independently of the import converter.
frequency=header.copy();frequency['CTYPE3']='FREQ';frequency['CUNIT3']='Hz'
frequency['CRVAL3']=1.42e9;frequency['CDELT3']=-1e5
freq_path=OUT/'frequency.fits';fits.writeto(freq_path,np.zeros((32,24,40),dtype='f4'),frequency,overwrite=True)
freq_world=WCS(frequency).all_pix2world([pixel],0)[0]
rest=frequency['RESTFRQ'];c=299792.458
v=c*(rest/freq_world[2]-1)
width=100.
freq_row=f'Frequency_001_RegionWire {freq_world[0]:.17g} {freq_world[1]:.17g} {v:.17g} {width}'
s.frelled_analysis.filepath=str(freq_path)
r=regions.prepare(s,file('WCSMask_frequency.txt',freq_row))[0]
channels=[(rest/(1+(v+d)/c)-frequency['CRVAL3'])/frequency['CDELT3'] for d in (-width/2,width/2)]
check('Frequency cube uses optical input and nonlinear width',close(r[3],expected) and close(r[4],np.diag([5.,abs(channels[1]-channels[0]),5.])))
s.frelled_analysis.filepath=str(source)
converter=regions.world(s);world=converter.export(modern,'ZY')
r=regions.prepare(s,file('WCSMask_modern_world.txt',masks.text([world])))[0]
check('Current WCS projection round trip unchanged',close(r[3],modern[3]) and close(r[4],modern[4]))
fails('Legacy WCS still requires usable Analysis WCS',lambda:regions.prepare(s,file('WCSMask_invalid_sky.txt','Invalid_001_RegionWire 20 95 1000 80')),'Latitude')

# Conversion/validation preflight must not create a partial import.
before=set(bpy.data.objects)
mixed=file('WCSMask_bad_second.txt',row+'\nBroken_001_RegionWire 20 95 1000 80')
fails('Later bad WCS row preflight identifies its line',lambda:regions.prepare(s,mixed),'Line 2')
check('Failed preflight preserves scene',set(bpy.data.objects)==before)
no_wcs=OUT/'no-wcs.fits';fits.writeto(no_wcs,np.zeros((4,8,8),dtype='f4'),overwrite=True)
s.frelled_analysis.filepath=str(no_wcs)
fails('WCS-less Analysis rejected for legacy WCS',lambda:regions.prepare(s,OUT/'WCSMask_001.txt'),'celestial and spectral WCS')
check('Legacy Blender needs no WCS',close(regions.prepare(s,blender)[0][3],[12,9,8]))
s.frelled_analysis.filepath=str(source)

records=regions.prepare(s,blender)
made=regions.import_records(bpy.context,records,{})
check('Imported Blender mesh uses saved pixel coordinates and current stretch',len(made)==1 and close(made[0].location,[12,22.5,8]) and close(made[0].dimensions,[4,15,10]))
before=state()
check('Legacy WCS imports through the existing operator',bpy.ops.frelled.region_import(filepath=str(OUT/'WCSMask_001.txt'))=={'FINISHED'})
ob=bpy.data.objects['World_007']
check('Operator creates one mesh with the 5x5 sky footprint',ob.type=='MESH' and close(ob.location,expected*[1,2.5,1]) and close(ob.dimensions,[5,10,5]))
check('Operator keeps navigation and selects imported region',state()==before and ob.select_get() and bpy.context.view_layer.objects.active==ob)
collision=bpy.data.objects.new('World_008',None);s.collection.objects.link(collision)
check('Existing global conflict rule applies after suffix removal',regions.conflicts(regions.prepare(s,OUT/'WCSMask_001.txt'))==[0])
check('Default conflict skip preserves existing objects',regions.import_records(bpy.context,regions.prepare(s,OUT/'WCSMask_001.txt'),{})==[])
renamed=regions.import_records(bpy.context,regions.prepare(s,OUT/'WCSMask_001.txt'),{0:'RENAME'})
check('Existing renumber rule skips unrelated objects',renamed[0].name=='World_009' and bpy.data.objects['World_008']==collision)
check('Source FITS bytes preserved',hashlib.sha256(source.read_bytes()).hexdigest()==source_hash)
choose(*regions.regions(s))
saved=OUT/'Project/Animations/Display/legacy-regions.blend';saved.parent.mkdir(parents=True,exist_ok=True)
saving.save_project(filepath=str(saved));bpy.ops.wm.open_mainfile(filepath=str(saved))
s=bpy.context.scene
check('Imported regions survive save/reopen',len(regions.regions(s))==3 and close(bpy.data.objects['World_007'].dimensions,[5,10,5]))
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2),encoding='utf-8')
print('STAGE29_LEGACY_REGION_CHECKS',len(checks))
if not bpy.app.background:
    def snapshot():
        window=bpy.context.window_manager.windows[0]
        area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
        view=area.spaces.active.region_3d;view.view_perspective='ORTHO'
        view.view_rotation=Vector((1,-1,1)).to_track_quat('Z','Y');view.view_location=(12,23.75,9);view.view_distance=24
        area.spaces.active.shading.type='SOLID'
        area.spaces.active.overlay.show_stats=True
        def capture():
            with bpy.context.temp_override(window=window):bpy.ops.screen.screenshot(filepath=str(OUT/'imported-regions.png'))
            bpy.ops.wm.quit_blender()
        bpy.app.timers.register(capture,first_interval=2.)
    bpy.app.timers.register(snapshot,first_interval=2.)
