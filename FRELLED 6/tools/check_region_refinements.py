"""Bounded M33 region refinement checks, separate from original Stage 7 evidence."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import sys, json, time
import numpy as np
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/region-refinements');OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import regions as r, region_masks as masks, modes, geometry, jobs, coordinates, saving, runtime
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True;p=s.frelled;rp=s.frelled_regions
report={}
def check(name,condition=True):assert condition,name;report[name]=True
def close(a,b,tol=2e-5):assert np.allclose(a,b,rtol=1e-8,atol=tol),(a,b)
def choose(objects):
    for ob in bpy.context.selected_objects:ob.select_set(False)
    for ob in objects:ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[-1] if objects else None
def finish():
    deadline=time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline
        jobs.poll_job();modes.poll();time.sleep(.01)
    assert not p.status.startswith('Failed'),p.status
check('default_black',tuple(rp.colour)==(0,0,0))
for ob in list(s.objects):bpy.data.objects.remove(ob,do_unlink=True)
p.filepath=str(check_input('M33.fits'))
jobs.CACHE_ROOT=OUT/'cache'
p.data_min=0;p.data_max=100;p.log_scale=False;p.sparse_factor=40
for kind in ('export','import'):
    for axis in ('xy','xz','zy'):setattr(p,kind+'_'+axis,True)
jobs.start_job(s,'export');finish()
check('FITS_3D_unselectable',all(ob.hide_select for ob in s.objects if ob.get('frelled_owner')))
plane=next(ob for ob in s.objects if ob.get('frelled_owner') and not ob.hide_get())
plane.hide_select=False;plane.select_set(True)
geometry.apply_projection(s,s['frelled_projection'],False)
check('existing_plane_migration',plane.hide_select and not plane.select_get())
modes.request_mode(s,'2D');finish()
check('FITS_2D_unselectable',all(ob.hide_select for ob in s.objects if ob.get('frelled_owner')))
objects=[]
for index,shape in enumerate(masks.SHAPES[:-1]):
    objects.append(r.create(bpy.context,shape.title()+'_001',shape,(150,0,135),np.eye(3)*5))
objects.append(r.create(bpy.context,'WholeCube_001','WHOLE_CUBE',(150,150,135),np.diag((300,300,270))))
for projection,axis in [('XY',1),('XZ',2),('ZY',0)]:
    modes.project(s,projection);s.frame_set(2)
    index=modes.manifest(s)['indices'][projection][1]
    depth=index*p.spectral_stretch if projection=='XY' else index
    for ob in objects[:-1]:
        ob.location=(150,150,135);ob.location[axis]=depth;ob.rotation_euler=(.2,.4,.7)
    bpy.context.view_layer.update()
    check('intersecting_all_shapes_'+projection,all(not ob.hide_get() for ob in objects))
    for ob in objects[:-1]:ob.location[axis]=depth+50
    bpy.context.view_layer.update()
    check('moved_regions_filter_'+projection,all(ob.hide_get() for ob in objects[:-1]) and not objects[-1].hide_get())
    p.show_fits=False
    check('show_all_without_FITS_'+projection,all(not ob.hide_get() for ob in objects))
    p.show_fits=True
    check('filter_restored_'+projection,all(ob.hide_get() for ob in objects[:-1]))
    modes.request_mode(s,'3D');finish()
    check('3D_reveals_'+projection,all(not ob.hide_get() for ob in objects))
    modes.request_mode(s,'2D');finish()
modes.project(s,'XY');s.frame_set(1)
cube=objects[0];cube.rotation_euler=(0,0,0);cube.location=(150,2.5,135)
bpy.context.view_layer.update();check('touching_plane_visible',not cube.hide_get())
cube.location.y=2.51;bpy.context.view_layer.update();check('just_off_plane_hidden',cube.hide_get())
cube.location.y=0;bpy.context.view_layer.update()
s.frame_set(2);check('sparse_frame_original_index',cube.hide_get())
cube.location.y=40*p.spectral_stretch;bpy.context.view_layer.update();check('sparse_frame_intersection',not cube.hide_get())
p.spectral_stretch=2;bpy.context.view_layer.update();check('stretch_retains_intersection',not cube.hide_get())
cube.location.y+=20;bpy.context.view_layer.update();check('stretch_off_plane_hidden',cube.hide_get())
records_2d=[r.pixel_record(s,objects[0]),r.pixel_record(s,objects[-1])]
imported=r.import_records(bpy.context,records_2d,{0:'RENAME',1:'RENAME'})
check('2D_import_filters_selection',imported[0].hide_get() and not imported[0].select_get()
      and not imported[1].hide_get() and imported[1].select_get())
for ob in imported:r.remove(ob)
modes.request_mode(s,'3D');finish();choose(objects)
paths=r.export(bpy.context,OUT)
check('three_exports',len(paths)==3 and paths[2].name.startswith('QuickCat_') and all(p.exists() for p in paths))
records=[r.pixel_record(s,ob) for ob in r.selected(bpy.context)]
for sky in ('NATIVE','ICRS','GALACTIC'):
    for convention in ('DEFAULT','FELO','VELO','RELATIVISTIC','FREQ','REDSHIFT','PIXELS'):
        s.frelled_analysis.sky=sky;s.frelled_analysis.convention=convention
        cat=r.quick_catalogue(s,records)
        rows=[line.split() for line in cat.splitlines() if not line.startswith('#')]
        src=coordinates.Source(p.filepath,s.frelled_analysis.rest_frequency,
                               'DEFAULT' if convention=='PIXELS' else convention,sky)
        pixels=np.array([rec[3][[0,2,1]]-coordinates.OFFSETS[s['frelled_projection']] for rec in records])
        expected=src.evaluate(pixels)
        if convention=='PIXELS':expected[:,2]=pixels[:,2]
        close([[float(v) for v in row[1:]] for row in rows],expected,.001)
        assert [row[0] for row in rows]==[rec[0] for rec in records]
        assert ('Latitude' in cat) if sky=='GALACTIC' else ('RA [' in cat)
        if convention=='PIXELS':assert 'Z [pixels]' in cat
    check('QuickCat_all_spectral_units_'+sky)
s.frelled_analysis.convention='DEFAULT';s.frelled_analysis.sky='NATIVE'
(OUT/'QuickCat_999.txt').write_text('existing catalogue\n')
paths2=r.export(bpy.context,OUT)
check('QuickCat_counter_participates',int(paths2[0].stem.rsplit('_',1)[1])>=1000)
check('QuickCat_no_overwrite',(OUT/'QuickCat_999.txt').read_text()=='existing catalogue\n')
prior={path.name:path.read_bytes() for path in OUT.glob('*.txt')}
original=Path.open
def fail_write(path,mode='r',*args,**kwargs):
    if path.name.startswith('QuickCat_') and mode=='x':raise OSError('Injected catalogue write failure')
    return original(path,mode,*args,**kwargs)
Path.open=fail_write
try:
    try:r.export(bpy.context,OUT)
    except OSError:pass
    else:raise AssertionError('Expected export failure')
finally:Path.open=original
check('three_file_export_rollback',{path.name:path.read_bytes() for path in OUT.glob('*.txt')}==prior)

rp.colour=(.1,.2,.3)
text=bpy.data.texts.new('FRELLED startup.py');text.from_string((ROOT/'viewer/startup.py').read_text());text.use_module=True
s['frelled_code_root']=str(ROOT)
blend=OUT/'Saved regions.blend'
check_save(filepath=str(blend))
launcher=OUT/'Open_Saved regions.cmd'
check('saved_launcher_created',launcher.is_file() and 'Open_FRELLED_v6.0.0_dev.cmd' in launcher.read_text())
check('saved_launcher_relative_first','set "FRELLED_LAUNCHER=%~dp0' in launcher.read_text())
check('master_launcher_explicit_trust','--enable-autoexec' in (ROOT/'Open_FRELLED_v6.0.0_dev.cmd').read_text())
custom=OUT/'Open_Custom.cmd';custom.write_text('@echo off\necho user-owned\n')
fallback=saving.write_launcher(OUT/'Custom.blend')
check('custom_launcher_preserved',custom.read_text().endswith('echo user-owned\n') and fallback!=custom)
bpy.ops.wm.open_mainfile(filepath=str(blend),use_scripts=True)
s=bpy.context.scene;close(s.frelled_regions.colour,(.1,.2,.3))
check('trusted_reopen_registered',hasattr(s,'frelled_regions') and not bpy.app.autoexec_fail)
viewer.unregister();viewer.register()
check('reregister_handlers',bpy.app.handlers.depsgraph_update_post.count(r.geometry_changed)==1)
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('REGION REFINEMENT CHECKS PASSED',len(report))
