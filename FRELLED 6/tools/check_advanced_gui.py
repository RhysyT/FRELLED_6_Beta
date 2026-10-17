"""Visible M33 UI/playback and one bounded NGC2903 subset load; no FPS test."""
from pathlib import Path
import json
import sys
import time
import traceback
import uuid
from math import pi
import bpy
from mathutils import Euler,Quaternion
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/advanced'
sys.path.insert(0,str(ROOT))
import viewer
from viewer import jobs,modes,geometry,runtime
viewer.register()
scene=bpy.context.scene
p=scene.frelled
report={}; phase=0; started=time.monotonic(); first_frame=0

def view(): return max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
def choose(export,imp):
    for kind,selected in (('export',export),('import',imp)):
        for axis in ('XY','XZ','ZY'): setattr(p,kind+'_'+axis.lower(),axis in selected)
def play():
    area=next(a for a in bpy.context.screen.areas if a.type=='DOPESHEET_EDITOR')
    with bpy.context.temp_override(area=area): bpy.ops.screen.animation_play()

def check():
    global phase,first_frame
    try:
        assert time.monotonic()-started<240,'GUI check timeout'
        if phase==0:
            jobs.CACHE_ROOT=Path(json.loads((OUT/'blender.json').read_text())['cache_root'])
            p.filepath=str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
            p.data_min=.001; p.data_max=1.; p.log_scale=True; p.sparse_factor=2
            choose([],['XY','XZ','ZY'])
            bpy.ops.frelled.job(operation='export'); phase=1
        elif phase==1 and jobs.active is None:
            assert modes.ready(scene,'3D'),p.status
            p.independent_colours=True; p.colour_log=False
            p['colour_low']=.001; p['colour_high']=.15; p.scheme='viridis'
            geometry.set_appearance(scene)
            view().spaces.active.region_3d.view_rotation=Euler((.6,.2,.4)).to_quaternion()
            phase=2; return 4
        elif phase==2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-advanced-3D-ui.png'))
            bpy.ops.frelled.mode(target='2D'); phase=3
        elif phase==3 and modes.active_build is None:
            assert modes.ready(scene,'2D')
            view().spaces.active.region_3d.view_rotation=Quaternion((1,0,0,0))
            view().spaces.active.region_3d.view_perspective='ORTHO'
            modes.project(scene,'XY'); scene.frame_set(20); first_frame=scene.frame_current
            play(); phase=4; return 1
        elif phase==4:
            assert bpy.context.screen.is_animation_playing and scene.frame_current!=first_frame
            view().spaces.active.region_3d.view_rotation=Euler((pi/2,0,0)).to_quaternion()
            phase=5; return 1
        elif phase==5:
            assert bpy.context.screen.is_animation_playing and scene['frelled_projection']=='XZ'
            assert scene.frame_end==45
            modes.pause(scene); phase=6; return 1
        elif phase==6:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-advanced-2D-ui.png'))
            report.update(m33_actual_playback=True,angle_switch_while_playing=True,sparse_xz_frames=45)
            bpy.ops.frelled.mode(target='3D')
            assert not bpy.context.screen.is_animation_playing
            p.filepath=str(ROOT.parent/'NGC2903_CO_21_p2_SN.fits')
            p.data_min=1.; p.data_max=5.; p.sparse_factor=4; p.log_scale=False
            p.export_colours=False
            choose(['XZ'],['XZ'])
            jobs.CACHE_ROOT=OUT/('ngc-cache-'+uuid.uuid4().hex[:8])
            bpy.ops.frelled.job(operation='export'); phase=7
        elif phase==7 and jobs.active is None:
            assert modes.ready(scene,'3D'),p.status
            manifest=modes.manifest(scene)
            assert list(manifest['projections'])==['XZ'] and len(manifest['indices']['XZ'])==69
            before=[o.as_pointer() for o in scene.objects if o.get('frelled_owner')==scene['frelled_dataset']]
            p['live_low']=1.2; p['live_high']=4.5; p.log_scale=True
            p.independent_colours=True; p.colour_log=False
            p['colour_low']=1.3; p['colour_high']=3.5
            geometry.set_appearance(scene)
            assert before==[o.as_pointer() for o in scene.objects if o.get('frelled_owner')==scene['frelled_dataset']]
            for direction in ((1,0,0),(0,0,1),(0,-1,0)):
                assert geometry.choose_projection(direction,'XZ',['XZ'])=='XZ'
            view().spaces.active.region_3d.view_rotation=Euler((pi/2,0,0)).to_quaternion()
            report.update(ngc_slices=69,ngc_shape=manifest['shape'],ngc_live_no_object_rebuild=True,
                          ngc_cache=str(jobs.CACHE_ROOT),only_available_projection=True)
            phase=8; return 5
        elif phase==8:
            bpy.ops.screen.screenshot(filepath=str(OUT/'NGC2903-advanced-XZ-ui.png'))
            shading=view().spaces.active.shading
            original=shading.type
            for value in ('WIREFRAME','SOLID','MATERIAL','RENDERED'):
                shading.type=value; assert shading.type==value
            shading.type='SOLID'; runtime.configure_view(view()); assert shading.type=='SOLID'
            runtime.frame_cube(scene,modes.manifest(scene)['shape']); assert shading.type=='SOLID'
            shading.type=original
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'NGC2903-advanced-subset.blend'))
            report.update(success=True,shading_modes=True,shading_preserved=True)
            (OUT/'gui.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender(); return None
        return .3
    except Exception:
        report['error']=traceback.format_exc()
        (OUT/'gui.json').write_text(json.dumps(report,indent=2))
        print(report['error'],flush=True)
        bpy.ops.wm.quit_blender(); return None

bpy.app.timers.register(check,first_interval=3)
