"""Visible 2D Timeline padding, maximum slice coverage and restoration."""
import json
from pathlib import Path
import sys
import traceback
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, camera_animation as animation, modes, runtime
OUT = work_paths.directory('Stage15 Timeline UI checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.temporary_directory = str(OUT)
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Stage15 refinement checks')/'Project/refinements.blend'), use_scripts=True)
for cb in (runtime.setup, runtime.tick):
    if bpy.app.timers.is_registered(cb): bpy.app.timers.unregister(cb)
checks, evidence = [], []
state = {'step':0}

def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def bounds(scene, end):
    area = next(a for a in bpy.context.window.screen.areas if a.type=='DOPESHEET_EDITOR')
    region = next(r for r in area.regions if r.type=='WINDOW')
    left, right = region.view2d.region_to_view(0,0)[0], region.view2d.region_to_view(region.width,0)[0]
    padding = (end-1)*.1
    evidence.append(dict(end=end,left=left,right=right))
    return abs(left-(1-padding))<.3 and abs(right-(end+padding))<.3

def step():
    try:
        scene = bpy.context.scene
        p = scene.camera.data.frelled_animation
        i = state['step']
        if i==0:
            modes.enter_timeline(scene)
            scene['frelled_mode']='2D'
            scene['frelled_projection']='XY'
            animation.sync(scene)
            modes.sync_slice(scene)
        elif i==1:
            check('2D Timeline uses the longer rotation period', scene.frame_end==20)
            check('Longer rotation has ten percent view padding', bounds(scene,20))
            p.turn_frames=8
            scene.frame_set(9)
        elif i==2:
            check('2D Timeline uses longest imported projection', scene.frame_end==11)
            check('Slice-driven interval also has ten percent padding', bounds(scene,11))
            check('Timeline frame can exceed the active projection slice count', scene.frame_current==9)
            bpy.ops.screen.screenshot(filepath=str(OUT/'2d-max-slices.png'))
            p.turn_frames=20
        elif i==3:
            check('Changing period reframes the Timeline', scene.frame_end==20 and bounds(scene,20))
            bpy.ops.screen.screenshot(filepath=str(OUT/'2d-max-rotation.png'))
            p.turn_frames=0
        elif i==4:
            check('Disabling rotation restores the active slice interval', scene.frame_end==7 and scene.frame_current==7)
            check('Usual slice interval is visible after disabling rotation', bounds(scene,7))
            scene['frelled_mode']='3D'
            modes.leave_timeline(scene)
            animation.sync(scene)
            check('Original 3D playback range is retained', (scene.frame_start,scene.frame_end)==(17,310))
            (OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks,evidence=evidence),indent=2))
            bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
            return None
        state['step']+=1
        return .3
    except Exception:
        (OUT/'error.txt').write_text(traceback.format_exc())
        traceback.print_exc()
        bpy.app.timers.register(lambda:bpy.ops.wm.quit_blender() and None,first_interval=.3)
        return None

bpy.app.timers.register(step,first_interval=2)
