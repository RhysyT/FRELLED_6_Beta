"""Native material-preview channel changes from the focused saved fixture."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
import bpy
from mathutils import Vector
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT=work_paths.directory('Stage29 renzogram GUI')
config=Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==config
bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.view.show_splash=False
bpy.context.preferences.view.smooth_view=0
import viewer
viewer.register()
from viewer import geometry, modes, regions, renzograms as r, runtime
saved=work_paths.directory('Stage29 renzogram checks')/'Project/Animations/Display/renzograms.blend'
bpy.ops.wm.open_mainfile(filepath=str(saved),use_scripts=False)
bpy.context.preferences.use_preferences_save=False
scene=bpy.context.scene
checks=[];timings=[]
def scenario():
    yield 3.
    window=bpy.context.window_manager.windows[0]
    scene=window.scene
    area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
    area.spaces.active.shading.type='MATERIAL'
    view=area.spaces.active.region_3d
    view.view_perspective='ORTHO';view.view_rotation=Vector((0,1,0)).to_track_quat('Z','Y')
    view.view_location=(12,3,8);view.view_distance=30
    for ob in r.objects(scene):
        if not ob.get('frelled_renzogram_combined') or ob.get('frelled_mapping_region').name!='Zeta_001':
            ob['frelled_mapping_hidden']=True
    for ob in regions.regions(scene):ob.select_set(False)
    owner=next(o for o in regions.regions(scene) if o.name=='Zeta_001')
    owner.select_set(True);bpy.context.view_layer.objects.active=owner
    p=scene.frelled_mapping.renzogram;p.palette='jet';p.thickness=.12
    scene.frelled.height_lock=False
    modes.project(scene,'XY',False)
    r.update(scene)
    yield 1.
    for frame,channel in ((1,0),(3,6),(4,9)):
        start=time.perf_counter();scene.frame_set(frame)
        # Native timer contexts need the window's view layer after file loading.
        window.view_layer.update()
        ob=next(o for o in r.objects(scene) if o.get('frelled_renzogram_combined') and o.get('frelled_mapping_region')==owner)
        with bpy.context.temp_override(window=window,area=area):
            mesh=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            actual={d.value for d in mesh.attributes['frelled_renzogram_channel'].data}
        assert actual=={channel},(actual,channel,scene.frame_current,scene.get('frelled_mode'),scene.get('frelled_projection'),scene.get('frelled_slice_error'),scene.frelled.status)
        timings.append(time.perf_counter()-start)
        yield 1.
        with bpy.context.temp_override(window=window):bpy.ops.screen.screenshot(filepath=str(OUT/f'xy-channel-{channel}.png'))
        checks.append(f'Native XY frame {frame} shows only original channel {channel}')
    modes.project(scene,'XZ',False)
    view.view_rotation=Vector((0,0,1)).to_track_quat('Z','Y')
    yield 1.
    bpy.ops.screen.screenshot(filepath=str(OUT/'xz-all-channels.png'))
    checks.append('Native XZ retains all channels')
    modes.request_mode(scene,'3D')
    while modes.active_build: modes.poll();yield .1
    view.view_rotation=Vector((1,-1,1)).to_track_quat('Z','Y')
    yield 1.
    bpy.ops.screen.screenshot(filepath=str(OUT/'3d-all-channels.png'))
    checks.append('Native 3D restores all channels')
    (OUT/'checks.json').write_text(json.dumps(dict(checks=checks,frame_evaluation_seconds=timings),indent=2))
    bpy.ops.wm.quit_blender()

steps=scenario()
def tick():
    try:return next(steps)
    except StopIteration:return None
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc());bpy.ops.wm.quit_blender();return None
bpy.app.timers.register(tick,first_interval=1.)
