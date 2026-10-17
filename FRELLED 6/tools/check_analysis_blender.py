"""Real-worker lifecycle and render acceptance for Analysis axes, in a disposable scene."""
from pathlib import Path
import sys, json, time, copy
import numpy as np
from astropy.io import fits
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/analysis-axes/blender';OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import analysis,axes,coordinates,jobs,modes,volumes,geometry,loading_shortcuts
viewer.register()
s=bpy.context.scene;s['frelled_viewer']=True;p=s.frelled;a=s.frelled_analysis
jobs.CACHE_ROOT=OUT/'cache'
report={}
def check(name, value):
    assert value,name
    report[name]=True

def finish():
    deadline=time.monotonic()+100
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline,'Worker timed out'
        jobs.poll_job();modes.poll();time.sleep(.005)

def counts():
    return {name:len(getattr(bpy.data,name)) for name in ('objects','curves','meshes','materials','images','collections')}

def selection():
    return ([ob.name for ob in bpy.context.selected_objects],bpy.context.view_layer.objects.active.name,
            tuple(s.cursor.location))

def settings():return (a.filepath,a.rest_frequency,a.convention,a.sky,a.hide,round(a.label_size,6))

science=ROOT/'work/viewer-checks/analysis-axes/science'
path=OUT/'display.fits'
fits.writeto(path,np.arange(7*13*17,dtype='f4').reshape(7,13,17),fits.getheader(science/'freq.fits'),overwrite=True)
override=str(science/'freq.fits')
p.filepath=str(path)
check('display_selection_copies_analysis',a.filepath==p.filepath and coordinates.frequency(a.rest_frequency).to_value('Hz')==1420405750.)
a.filepath=override
check('analysis_selection_independent',p.filepath==str(path))
a.rest_frequency='1.5 GHz';a.convention='RELATIVISTIC';a.sky='GALACTIC';a.label_size=1.2
chosen=settings();original_selection=selection()
jobs.start_job(s,'auto');finish()
check('auto_load_success',bool(s.get('frelled_dataset')))
check('auto_preserves_analysis',settings()==chosen)
check('auto_generates_analysis_axes',axes.model(s)['source']==str(Path(override).resolve()) and not a.pending)
check('analysis_dimensions',axes.model(s)['shape']==[9,17,21] and modes.manifest(s)['shape']==[7,13,17])
check('construction_preserves_selection',selection()==original_selection)

for mode in ('2D','3D'):
    modes.request_mode(s,mode);finish()
    check('mode_'+mode+'_preserves_analysis',settings()==chosen)
    for projection in ('XY','XZ','ZY'):
        for negative in (False,True):
            modes.project(s,projection,negative)
            check(mode+'_'+projection+'_'+str(negative),axes._signatures[s.as_pointer()][1:3]==(projection,negative))

before=counts();token=s['frelled_axes_token'];elapsed=[]
original_build=coordinates.build_model;original_read=coordinates.read_header;original_eval=coordinates.Source.evaluate
def unexpected(*args,**kwargs):raise AssertionError('Scientific work during live display update')
coordinates.build_model=coordinates.read_header=coordinates.Source.evaluate=unexpected
try:
    for stretch in (0.,.25,1.,3.75,12.5):
        start=time.perf_counter();p.spectral_stretch=stretch;elapsed.append(time.perf_counter()-start)
        for ob in axes.collection(s).objects:
            check('unit_object_scales',tuple(ob.scale)==(1.,1.,1.))
            if ob.get('axes_part')=='spectral_ticks':check('zero_stretch_spectral_visibility_'+str(stretch),ob.hide_render==(stretch==0))
        a.label_size=.8;a.label_size=1.2
    modes.request_mode(s,'2D');finish()
    for projection in ('XY','XZ','ZY'):
        modes.project(s,projection,True)
        coll=axes.collection(s)
        initial={ob.name:(tuple(ob.location),tuple(ob.rotation_quaternion)) for ob in coll.objects if ob.type=='FONT'}
        for frame in (1,len(modes.manifest(s)['indices'][projection])):
            s.frame_set(frame);modes.sync_slice(s)
            check('whole_box_playback_'+projection,initial=={ob.name:(tuple(ob.location),tuple(ob.rotation_quaternion)) for ob in coll.objects if ob.type=='FONT'})
    check('live_axes_no_science',True)
finally:coordinates.build_model=original_build;coordinates.read_header=original_read;coordinates.Source.evaluate=original_eval
check('live_fixed_axes_resources',counts()==before and s['frelled_axes_token']==token)
report['stretch_update_seconds']=elapsed
check('label_size_persisted',abs(a.label_size-1.2)<1e-6)
check('selection_after_live',selection()==original_selection)

a.hide=True;axes.update(s)
check('hide_axes',all(ob.hide_render and ob.hide_get() for ob in axes.collection(s).objects))
p.show_fits=False;a.hide=False;axes.update(s)
check('show_fits_independent',any(not ob.hide_render for ob in axes.collection(s).objects))
p.show_fits=True

last=s['frelled_axes_token'];saved=counts()
a.rest_frequency='invalid'
check('pending_settings_marked',a.pending and any('[previous axes]' in ob.data.body for ob in axes.collection(s).objects if ob.type=='FONT'))
check('invalid_keeps_previous',not analysis.redraw(s) and s['frelled_axes_token']==last and counts()==saved)
a.rest_frequency='1.5 GHz'
original_write=axes.write_lines
axes.write_lines=unexpected
try:check('staging_failure_preserves',not analysis.redraw(s) and s['frelled_axes_token']==last and counts()==saved)
finally:axes.write_lines=original_write
check('redraw_recovers',analysis.redraw(s))
counts_before=counts();check('repeat_redraw',analysis.redraw(s) and counts()==counts_before)

# A failing axes update after a completed load cannot roll back the displayed data.
a.filepath=str(OUT/'missing.fits')
old_display=s['frelled_dataset'];jobs.start_job(s,'preview');finish()
check('failed_axes_does_not_fail_import',s['frelled_dataset']!=old_display and a.pending and modes.ready(s,modes.current(s)))
a.filepath=override;a.rest_frequency='1.5 GHz';analysis.redraw(s)
chosen=settings()

# Restore internal selected-volume fields without copying their paths into Analysis.
jobs.start_job(s,'export',volume_action='add',source=str(path));finish()
volumes.select(s,0);volumes.select(s,1)
check('volume_selection_preserves_analysis',settings()==chosen)
before_settings=settings();original_activate=volumes.activate
def fail_activate(scene):original_activate(scene);raise RuntimeError('Injected activation failure')
volumes.activate=fail_activate
try:jobs.start_job(s,'auto');finish()
finally:volumes.activate=original_activate
check('display_rollback_preserves_analysis',settings()==before_settings)

# Explicitly choosing the Display file again must replace an Analysis override.
p.filepath=str(path)
check('explicit_display_resets_override',a.filepath==str(path))
a.filepath=override;a.rest_frequency='1.5 GHz'
old_open=analysis.webbrowser.open;opened=[]
analysis.webbrowser.open=lambda url:opened.append(url)
try:a.preset='SPLAT';a.preset='SPLAT'
finally:analysis.webbrowser.open=old_open
check('splatalogue_repeat_no_frequency_change',opened==['https://splatalogue.online/']*2 and a.rest_frequency=='1.5 GHz' and a.preset=='HI')
for preset,value in analysis.PRESETS.items():
    a.preset=preset
    check('preset_'+preset,a.rest_frequency==value)
a.sky='ICRS';a.convention='DEFAULT';analysis.redraw(s)
chosen=settings();saved_model=s['frelled_axes_model'];saved_count=len(axes.collection(s).objects)
blend=OUT/'lifecycle.blend';bpy.ops.wm.save_as_mainfile(filepath=str(blend))
# Missing Analysis source at reopen: use a temporary task-owned rename, restore in finally.
source=Path(override);temporary=source.with_suffix('.held')
source.rename(temporary)
try:
    bpy.ops.wm.open_mainfile(filepath=str(blend),use_scripts=False)
    s=bpy.context.scene;p=s.frelled;a=s.frelled_analysis
    check('reopen_missing_source',settings()==chosen and s['frelled_axes_model']==saved_model)
    check('reopen_no_duplicate_axes',len(axes.collection(s).objects)==saved_count)
    p.spectral_stretch=.7
    check('reopen_can_stretch_missing_source',s['frelled_axes_model']==saved_model)
finally:temporary.rename(source)
viewer.unregister();viewer.register();analysis.ensure(s)
p=s.frelled;a=s.frelled_analysis  # Registration replaces RNA types; never reuse old PropertyGroup wrappers.
check('registration_idempotent',len(axes.collection(s).objects)==saved_count and settings()==chosen)

# Save a clean single-M33 axes-only scene for controlled renders and GUI inspection.
for ob in list(s.objects):
    if not any(c.get('frelled_axes_owner') for c in ob.users_collection):bpy.data.objects.remove(ob,do_unlink=True)
s.pop('frelled_dataset',None)
a.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits');a.sky='NATIVE';a.convention='DEFAULT';a.label_size=1
p.spectral_stretch=3.75;check('m33_redraw',analysis.redraw(s))
camera=bpy.data.cameras.new('Axes review camera');cam=bpy.data.objects.new('Axes review camera',camera);s.collection.objects.link(cam);s.camera=cam
s.render.engine='BLENDER_EEVEE';s.eevee.taa_render_samples=1
s.render.resolution_x=1000;s.render.resolution_y=850;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.world.color=(0,0,0)
s.view_settings.view_transform='Standard'
centre=Vector((150,150,135));camera.type='ORTHO';camera.ortho_scale=490
for projection,normal in [('XY',(0,1,0)),('XZ',(0,0,1)),('ZY',(1,0,0))]:
    for sign in (-1,1):
        direction=Vector(normal)*sign
        cam.location=centre+direction*1000
        cam.rotation_euler=(centre-cam.location).to_track_quat('-Z','Y').to_euler()
        s['frelled_projection']=projection;s['frelled_negative']=sign<0
        axes.update(s,force=True)
        s.render.filepath=str(OUT/f'M33-{projection}-{sign}.png')
        bpy.ops.render.render(write_still=True)
report['six_principal_renders']=True
cam.location=centre+Vector((450,-750,500));cam.rotation_euler=(centre-cam.location).to_track_quat('-Z','Y').to_euler()
s['frelled_projection']='XY';s['frelled_negative']=True;axes.update(s,force=True)
s.render.filepath=str(OUT/'M33-oblique.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'M33-axes-review.blend'))
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('ANALYSIS_CHECKS',json.dumps(report))
