"""Bounded visible controls, playback, GPU preparation and one NGC subset."""
from pathlib import Path
import sys,json,time,traceback
import bpy
from mathutils import Vector,Euler
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'work/viewer-checks/spectral-display';sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs,modes,geometry,runtime,gpu_preparation as prep,ui,spectral
viewer.register();report={'gpu_calls':[]};phase=0;started=time.monotonic();step=0
original_views=prep.views;original_draw=prep.draw

def view():return max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
def camera():
    r=view().spaces.active.region_3d;return (tuple(r.view_rotation),tuple(r.view_location),r.view_distance,r.view_perspective)
def resources():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','images','node_groups')}
def observe(scene):
    before=camera();distances=[]
    def draw(*args):
        distances.append(view().spaces.active.region_3d.view_distance);original_draw(*args)
    prep.draw=draw
    try:original_views(scene)
    finally:prep.draw=original_draw
    assert camera()==before
    expected=spectral.extent(modes.manifest(scene)['shape'],scene.frelled.spectral_stretch)*1.75
    assert all(abs(d-expected)<1e-4 for d in distances[:-1])
    report['gpu_calls'].append(dict(mode=modes.current(scene),stretch=scene.frelled.spectral_stretch,restored=True))
prep.views=observe

def check():
    global phase,step,counts,framing,first_frame
    try:
        assert time.monotonic()-started<240
        scene=bpy.context.scene;p=scene.frelled
        if phase==0:
            # Expand this panel in the disposable check only.
            bpy.utils.unregister_class(ui.FRELLED_PT_display_advanced)
            class FRELLED_PT_spectral_preview(ui.ViewerPanel,bpy.types.Panel):
                bl_label='Advanced display controls';bl_order=3;draw=ui.FRELLED_PT_display_advanced.draw
            bpy.utils.register_class(FRELLED_PT_spectral_preview)
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
            p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits');p.data_min=.001;p.data_max=1.;p.log_scale=True;p.sparse_factor=2
            for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False);setattr(p,'import_'+axis,True)
            jobs.start_job(scene,'export');assert jobs.active['process'] is None;phase=1
        elif phase==1 and not jobs.active:
            assert modes.ready(scene,'3D') and p.spectral_stretch==1
            counts=resources();framing=camera();p.velocity_enabled=True;phase=2
        elif phase==2:
            values=(0.,1.,10.,12.5,3.75);p.spectral_stretch=values[step]
            p.velocity_scheme=('jet','hot','viridis','jet','jet')[step];geometry.set_appearance(scene)
            assert resources()==counts and camera()==framing
            step+=1
            if step==len(values):
                bpy.ops.frelled.stretch_cube();assert p.spectral_stretch==3.75
                view().spaces.active.region_3d.view_rotation=Euler((.6,.2,.4)).to_quaternion();phase=3
            return .5
        elif phase==3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-velocity-3D.png'))
            report['m33_live_stretch_no_reframe']=True;report['m33_live_fixed_resources']=True
            step=0;phase=4
        elif phase==4:
            axes=('XY','XZ','ZY','XY','XZ','ZY')
            if step:
                assert scene['frelled_projection']==axes[step-1]
                assert bool(scene.get('frelled_negative'))==(step-1>=3)
            if step==len(axes):
                report['six_orbit_directions']=True;modes.request_mode(scene,'2D');phase=5
            else:
                direction=Vector((0,0,0));direction[geometry.AXES[axes[step]]]=1 if step<3 else -1
                view().spaces.active.region_3d.view_rotation=direction.to_track_quat('Z','Y');step+=1
            return .4
        elif phase==5 and not modes.active_build:
            assert p.spectral_stretch==3.75;p.velocity_enabled=True;p.velocity_scheme='jet'
            view().spaces.active.region_3d.view_rotation=Vector((0,0,1)).to_track_quat('Z','Y');phase=6
        elif phase==6:
            assert scene['frelled_projection']=='XY'
            first_frame=scene.frame_current;area=next(a for a in bpy.context.screen.areas if a.type=='DOPESHEET_EDITOR')
            with bpy.context.temp_override(area=area):bpy.ops.screen.animation_play()
            phase=7;return .8
        elif phase==7:
            assert bpy.context.screen.is_animation_playing and scene.frame_current!=first_frame
            modes.pause(scene);report['m33_actual_playback']=True
            view().spaces.active.region_3d.view_rotation=Vector((0,1,0)).to_track_quat('Z','Y');phase=8;return .6
        elif phase==8:
            assert scene['frelled_projection']=='XZ';p['live_high']=.15;phase=9;return .7
        elif phase==9:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-velocity-2D.png'))
            modes.request_mode(scene,'3D')
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/gui.json').read_text())['ngc_cache'])
            p.filepath=str(ROOT.parent/'NGC2903_CO_21_p2_SN.fits');p.data_min=1.;p.data_max=5.;p.log_scale=False;p.sparse_factor=4
            for axis in ('xy','xz','zy'):setattr(p,'import_'+axis,axis=='xz')
            jobs.start_job(scene,'export');assert jobs.active['process'] is None;phase=10
        elif phase==10 and not jobs.active:
            assert set(modes.manifest(scene)['projections'])=={'XZ'} and p.spectral_stretch==1
            assert len(modes.manifest(scene)['indices']['XZ'])==69
            counts=resources();framing=camera();p.spectral_stretch=3.;p.velocity_enabled=True;p.velocity_scheme='hot';p['live_high']=3.5
            phase=11;return 1
        elif phase==11:
            assert resources()==counts and camera()==framing
            p.velocity_scheme='jet';phase=12;return 1
        elif phase==12:
            assert resources()==counts
            bpy.ops.screen.screenshot(filepath=str(OUT/'NGC2903-velocity-subset.png'))
            report.update(success=True,ngc_one_cached_xz_subset=69,ngc_live_fixed_resources=True,no_export_workers=True)
            (OUT/'gui.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.quit_blender();return None
        return .2
    except Exception:
        report['error']=traceback.format_exc();print(report['error'],flush=True)
        (OUT/'gui.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(check,first_interval=3)
