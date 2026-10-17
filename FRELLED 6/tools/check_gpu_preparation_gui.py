"""Real GUI import preparation, state preservation, boundaries and recovery."""
from pathlib import Path
import sys,json,time,traceback
import bpy
from mathutils import Euler
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'work/viewer-checks/gpu-preparation'
sys.path.insert(0,str(ROOT)); import viewer
from viewer import jobs,modes,geometry,runtime,gpu_preparation as prep
viewer.register(); report={'calls':[]}; phase=0; start=time.monotonic()
original_views=prep.views; original_draw=prep.draw

def state(scene):
    area=next(a for a in bpy.context.window.screen.areas if a.type=='VIEW_3D'); rv=area.spaces.active.region_3d
    return dict(rotation=list(rv.view_rotation),location=list(rv.view_location),distance=rv.view_distance,
                perspective=rv.view_perspective,shading=area.spaces.active.shading.type,
                frame=scene.frame_current,frames=scene.get('frelled_slice_frames'),
                projection=scene.get('frelled_projection'),negative=scene.get('frelled_negative'),
                banks=scene.get('frelled_display_banks'),appearance=modes.snapshot(scene),show=scene.frelled.show_fits)

def observe(scene):
    before=state(scene); draws=[]
    def draw(*args):
        draws.append(scene['frelled_projection']); original_draw(*args)
    prep.draw=draw; begun=time.monotonic()
    try: original_views(scene)
    finally: prep.draw=original_draw
    assert before==state(scene),(before,state(scene))
    axes=list(modes.manifest(scene)['projections'])
    assert draws==axes*2+[before['projection']],draws
    report['calls'].append(dict(mode=modes.current(scene),axes=axes,draws=draws,seconds=time.monotonic()-begun,state_restored=True))
prep.views=observe

def choices(p,axes):
    for axis in ('xy','xz','zy'):
        setattr(p,'export_'+axis,False); setattr(p,'import_'+axis,axis.upper() in axes)

def check():
    global phase
    try:
        assert time.monotonic()-start<150
        scene=bpy.context.scene; p=scene.frelled
        for callback in (runtime.setup,runtime.tick):
            if bpy.app.timers.is_registered(callback): bpy.app.timers.unregister(callback)
        if phase==0:
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
            p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'); p.data_min=.001; p.data_max=1.; p.sparse_factor=2; p.log_scale=True
            area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
            area.spaces.active.region_3d.view_rotation=Euler((.6,.2,.4)).to_quaternion()
            choices(p,['XY','XZ','ZY']); jobs.start_job(scene,'export'); phase=1
        elif phase==1:
            jobs.poll_job()
            if jobs.active is None:
                assert p.status=='Loaded XY, XZ, ZY' and len(report['calls'])==1,p.status
                bpy.ops.screen.screenshot(filepath=str(OUT/'prepared-M33.png'))
                modes.request_mode(scene,'2D'); phase=2
        elif phase==2:
            modes.poll()
            if modes.active_build is None:
                assert len(report['calls'])==2
                choices(p,['ZY']); jobs.start_job(scene,'export'); phase=3
        elif phase==3:
            jobs.poll_job()
            if jobs.active is None:
                assert p.status=='Loaded ZY' and report['calls'][-1]['axes']==['ZY']
                # No work when returning to an already prepared mode.
                token=scene['frelled_dataset']; scene['test_previous_token']=token
                report['cancel_resources']={k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','images','node_groups')}
                choices(p,['XY','XZ']); jobs.start_job(scene,'export'); phase=4
        elif phase==4:
            jobs.poll_job()
            if p.status.startswith('Preparing GPU textures:'):
                jobs.cancel_job(); assert scene['frelled_dataset']==scene['test_previous_token']
                assert report['cancel_resources']=={k:len(getattr(bpy.data,k)) for k in report['cancel_resources']}
                report['cancel_during_gpu_upload']=True; phase=5
        elif phase==5:
            # Best-effort preparation failure still restores all view/slice settings.
            before=state(scene)
            def fail(*args): raise RuntimeError('injected unavailable draw')
            prep.draw=fail
            original_views(scene)
            prep.draw=original_draw
            assert state(scene)==before and not prep.drawing
            report['failed_draw_restored']=True
            # Hidden and plain displays retain their settings; no cycling.
            p.show_fits=False; before=state(scene); original_views(scene); assert state(scene)==before
            p.show_fits=True
            area=next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D'); area.spaces.active.shading.type='SOLID'
            before=state(scene); original_views(scene); assert state(scene)==before
            area.spaces.active.shading.type='MATERIAL'
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'prepared-subset.blend'))
            report.update(success=True,hidden_and_plain_unchanged=True)
            (OUT/'gui.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender(); return None
        return .05
    except Exception:
        report['error']=traceback.format_exc(); print(report['error'],flush=True)
        (OUT/'gui.json').write_text(json.dumps(report,indent=2)); bpy.ops.wm.quit_blender(); return None
bpy.app.timers.register(check,first_interval=2)
