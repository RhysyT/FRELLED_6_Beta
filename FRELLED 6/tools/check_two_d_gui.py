"""Actual viewer startup, playback and angle/mode switching; no FPS benchmark."""
from pathlib import Path
import json
import time
import traceback
import bpy
from math import pi
from mathutils import Euler, Quaternion

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/viewer-checks/two-d'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'M33-2D-viewer.blend'),use_scripts=True)
from viewer import modes
scene=bpy.context.scene
phase=0
started=time.monotonic()
report={}


def view():
    return next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')


def play():
    area=next(a for a in bpy.context.screen.areas if a.type=='DOPESHEET_EDITOR')
    with bpy.context.temp_override(area=area):
        bpy.ops.screen.animation_play()


def check():
    global phase
    try:
        assert time.monotonic()-started<180,'GUI timeout'
        if phase==0:
            assert modes.current(scene)=='2D' and modes.ready(scene,'2D')
            view().spaces.active.region_3d.view_rotation=Quaternion((1,0,0,0))
            view().spaces.active.region_3d.view_perspective='ORTHO'
            view().spaces.active.region_3d.view_distance=4
            scene.frame_set(40)
            phase=1
            return 12
        if phase==1:
            assert scene['frelled_projection']=='XY' and scene.frame_end==80
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-2D-XY-ui.png'))
            report['initial_frame']=scene.frame_current
            play();phase=2
            return 1
        if phase==2:
            assert bpy.context.screen.is_animation_playing
            report['playing_frame']=scene.frame_current
            assert scene.frame_current!=report['initial_frame']
            view().spaces.active.region_3d.view_rotation=Euler((pi/2,0,0)).to_quaternion()
            phase=3
            return 2
        if phase==3:
            assert bpy.context.screen.is_animation_playing
            assert scene['frelled_projection']=='XZ' and scene.frame_end==270
            modes.pause(scene)
            report['xz_frame']=scene.frame_current
            plane=next(o for o in scene.objects if o.get('frelled_mode')=='2D' and 'XZ' in o.name)
            assert plane['frelled_frame']==scene.frame_current
            phase=4
            return 1
        if phase==4:
            bpy.ops.screen.screenshot(filepath=str(OUT/'M33-2D-XZ-ui.png'))
            play()
            assert bpy.ops.frelled.mode(target='3D')=={'FINISHED'}
            assert not bpy.context.screen.is_animation_playing
            assert modes.current(scene)=='3D'
            assert bpy.ops.frelled.mode(target='2D')=={'FINISHED'}
            assert scene.frame_current==report['xz_frame']
            report.update(success=True,angle_switch_during_playback=True,mode_switch_pauses=True,
                          saved_two_d_startup=True)
            (OUT/'gui.json').write_text(json.dumps(report,indent=2))
            bpy.ops.wm.quit_blender()
            return None
        return .5
    except Exception:
        report['error']=traceback.format_exc()
        (OUT/'gui.json').write_text(json.dumps(report,indent=2))
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(check,first_interval=3)
