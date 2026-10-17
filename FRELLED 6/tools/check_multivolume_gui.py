"""Visible production controls/orbit/playback, M33 and one bounded NGC subset."""
from pathlib import Path
import sys,time,json,traceback
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));OUT=ROOT/'work/viewer-checks/multi-volume-implementation'
import viewer
from viewer import jobs,modes,geometry,volumes,runtime,ui,gpu_preparation
viewer.register();scene=bpy.context.scene;scene['frelled_viewer']=True
for ob in list(scene.objects):bpy.data.objects.remove(ob,do_unlink=True)
runtime.configure_render_defaults(scene)
bpy.utils.unregister_class(ui.FRELLED_PT_volumes);ui.FRELLED_PT_volumes.bl_options=set();bpy.utils.register_class(ui.FRELLED_PT_volumes)
phase=0;step=0;start=time.monotonic();report={'gpu_restores':[]}
original_views=gpu_preparation.views
def area():return max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
def view():return area().spaces.active.region_3d
def framing():r=view();return (tuple(r.view_rotation),tuple(r.view_location),r.view_distance,r.view_perspective)
def counts():return {k:len(getattr(bpy.data,k)) for k in ('objects','meshes','materials','images','node_groups')}
def observe(s):
    before=framing();original_views(s);assert framing()==before
    report['gpu_restores'].append(dict(mode=modes.current(s),volumes=len(volumes.entries(s))))
gpu_preparation.views=observe
def tick():
    global phase,step,baseline,frame0
    try:
        assert time.monotonic()-start<240,'GUI timeout'
        s=bpy.context.scene;p=s.frelled
        if jobs.active or modes.active_build:return .1
        if phase==0:
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/blender.json').read_text())['cache_root'])
            p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits');p.data_min=.001;p.data_max=1.;p.log_scale=True;p.sparse_factor=2
            for axis in ('xy','xz','zy'):setattr(p,'export_'+axis,False);setattr(p,'import_'+axis,True)
            jobs.start_job(s,'export');assert jobs.active['process'] is None;phase=1
        elif phase==1:
            assert modes.ready(s,'3D');p.scheme='hot';p.spectral_stretch=3.75;baseline=framing()
            bpy.ops.frelled.add_volume(filepath=p.filepath);assert jobs.active['process'] is None;phase=2
        elif phase==2:
            assert len(volumes.entries(s))==2,p.status
            assert framing()==baseline and p.spectral_stretch==3.75
            p.volume_items[0].name='M33 bright';p.volume_items[1].name='M33 faint'
            p.scheme='cold';p['live_high']=.08;geometry.set_appearance(s)
            baseline=counts();step=0;phase=3
        elif phase==3:
            axes=('XY','XZ','ZY','XY','XZ','ZY')
            if step:
                assert s['frelled_projection']==axes[step-1]
                assert bool(s.get('frelled_negative'))==(step-1>=3)
            if step==6:
                p.volume_index=0;p['live_high']=.7;geometry.set_appearance(s)
                assert counts()==baseline
                bpy.ops.screen.screenshot(filepath=str(OUT/'M33-multiple-3D.png'))
                report['m33_orbit_and_selected_controls']=True
                modes.request_mode(s,'2D');phase=4
            else:
                direction=Vector((0,0,0));direction[geometry.AXES[axes[step]]]=1 if step<3 else -1;view().view_rotation=direction.to_track_quat('Z','Y');step+=1
            return .3
        elif phase==4:
            assert modes.ready(s,'2D');p.opacity=.65;p['live_high']=.08;geometry.set_appearance(s)
            # Native sky/front orientation, then real timeline playback.
            view().view_rotation=Vector((0,-1,0)).to_track_quat('Z','Y');phase=5;return .4
        elif phase==5:
            assert s['frelled_projection']=='XY'
            frame0=s.frame_current;a=next(a for a in bpy.context.screen.areas if a.type=='DOPESHEET_EDITOR')
            with bpy.context.temp_override(area=a):bpy.ops.screen.animation_play()
            phase=6;return 1
        elif phase==6:
            assert bpy.context.screen.is_animation_playing and s.frame_current!=frame0
            modes.pause(s);p.volume_items[1].visible=False;phase=7;return .4
        elif phase==7:
            assert not volumes.entries(s)[1]['visible'];p.volume_items[1].visible=True
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-multiple-2D.png'))
            report['m33_playback_and_visibility']=True
            # Remove duplicate before replacing the whole single-volume grid.
            p.volume_index=1;bpy.ops.frelled.volume_list(action='remove');phase=8
        elif phase==8:
            assert len(volumes.entries(s))==1;modes.request_mode(s,'3D');phase=9
        elif phase==9:
            jobs.CACHE_ROOT=Path(json.loads((ROOT/'work/viewer-checks/advanced/gui.json').read_text())['ngc_cache'])
            p.filepath=str(ROOT.parent/'NGC2903_CO_21_p2_SN.fits');p.data_min=1;p.data_max=5;p.log_scale=False;p.sparse_factor=4
            for axis in ('xy','xz','zy'):setattr(p,'import_'+axis,axis=='xz')
            jobs.start_job(s,'export');assert jobs.active['process'] is None;phase=10
        elif phase==10:
            assert set(modes.manifest(s)['projections'])=={'XZ'} and p.spectral_stretch==1
            bpy.ops.frelled.add_volume(filepath=p.filepath);assert jobs.active['process'] is None;phase=11
        elif phase==11:
            assert len(volumes.entries(s))==2 and len(modes.manifest(s)['indices']['XZ'])==69
            p.scheme='viridis';p['live_high']=3.5;geometry.set_appearance(s);baseline=counts();phase=12;return .5
        elif phase==12:
            p['live_high']=4.1;geometry.set_appearance(s);assert counts()==baseline
            modes.request_mode(s,'2D');phase=13
        elif phase==13:
            assert modes.ready(s,'2D');s.frame_set(12);assert not s.get('frelled_slice_error')
            bpy.ops.screen.screenshot(filepath=str(OUT/'NGC2903-multiple-subset.png'))
            report.update(success=True,ngc_two_entries_one_xz_subset=69,no_export_workers=True,no_fps_suite=True)
            (OUT/'gui.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.quit_blender();return None
        return .15
    except Exception:
        report['error']=traceback.format_exc();print(report['error'],flush=True);(OUT/'gui.json').write_text(json.dumps(report,indent=2));bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=2)
