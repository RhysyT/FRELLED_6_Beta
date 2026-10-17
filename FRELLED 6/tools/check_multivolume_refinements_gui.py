"""Bounded actual-panel and three distinct synthetic cube check; no FPS benchmark."""
from pathlib import Path
import sys,time,json,traceback
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/multi-volume-refinements';OUT.mkdir(parents=True,exist_ok=True)
import viewer
from viewer import jobs,modes,volumes,ui
viewer.register();jobs.CACHE_ROOT=OUT/'sample-cache'
samples=ROOT.parent/'Synthetic FITS samples'
phase=0;started=time.monotonic();checks={}
def tick():
    global phase
    try:
        assert time.monotonic()-started<180
        s=bpy.context.scene;p=s.frelled
        if jobs.active or modes.active_build:return .15
        a=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
        r=next(r for r in a.regions if r.type=='UI')
        with bpy.context.temp_override(area=a,region=r):r.active_panel_category='FITS Display'
        if phase==0:
            phase=1;return .8
        elif phase==1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'panel-defaults.png'))
            # Click the observed collapsed header in this fixed-size disposable window.
            for value in ('PRESS','RELEASE'):
                bpy.context.window.event_simulate(type='LEFTMOUSE',value=value,x=53,y=659)
            p.filepath=str(samples/'Synthetic_M33_shells.fits');p.data_min=0;p.data_max=1;p.log_scale=False;p.sparse_factor=4
            for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,axis=='xy');setattr(p,'import_'+axis,axis=='xy')
            jobs.start_job(s,'export');phase=2
        elif phase==2:
            assert len(volumes.entries(s))==1 and p.spectral_stretch==3.75
            a.spaces.active.region_3d.view_perspective='ORTHO'
            a.spaces.active.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
            p.scheme='hot';p.opacity=.15
            bpy.ops.frelled.add_volume(filepath=str(samples/'Synthetic_M33_filaments.fits'))
            assert not jobs.active and len(volumes.entries(s))==1
            checks['selection_did_not_start_loading']=True
            phase=3;return 20
        elif phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'selected-before-load.png'))
            bpy.ops.frelled.load_volume();phase=4
        elif phase==4:
            assert len(volumes.entries(s))==2;p.scheme='cold';p.opacity=.15
            bpy.ops.frelled.add_volume(filepath=str(samples/'Synthetic_M33_layers.fits'))
            bpy.ops.frelled.load_volume();phase=5
        elif phase==5:
            assert len(volumes.entries(s))==3 and p.spectral_stretch==3.75
            p.scheme='viridis';p.opacity=.15
            a.spaces.active.region_3d.view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y')
            checks['three_different_sample_sources']=True
            phase=6;return 20
        elif phase==6:
            bpy.ops.screen.screenshot(filepath=str(OUT/'three-samples-3D.png'))
            modes.request_mode(s,'2D');phase=7
        elif phase==7:
            assert modes.ready(s,'2D') and not s.get('frelled_slice_error') and p.spectral_stretch==3.75
            checks['both_modes_default_stretch']=True
            phase=8;return 20
        elif phase==8:
            bpy.ops.screen.screenshot(filepath=str(OUT/'three-samples-2D.png'))
            view=a.spaces.active.region_3d
            checks['view']=dict(location=list(view.view_location),distance=view.view_distance,perspective=view.view_perspective,rotation=list(view.view_rotation),clip_end=a.spaces.active.clip_end)
            checks['objects']=[dict(name=o.name,hidden=o.hide_get(),visible=o.visible_get(),location=list(o.location),scale=list(o.scale)) for o in s.objects]
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'three-samples-review.blend'))
            checks['success']=True
            (OUT/'gui.json').write_text(json.dumps(checks,indent=2))
            bpy.ops.wm.quit_blender();return None
        return .15
    except Exception:
        checks['error']=traceback.format_exc();(OUT/'gui.json').write_text(json.dumps(checks,indent=2));print(traceback.format_exc());bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=2)
