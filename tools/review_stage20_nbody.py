"""Native-window N-body visual checks. Open the trusted template before this script."""
import json
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Euler

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage20 N-body')
if '--reopen' not in sys.argv:
    for name in ('gui-error.txt', 'gui-checks.json'):
        (OUT/name).unlink(missing_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import particles, particle_runtime as rt, runtime, saving
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
state = {'step': 0, 'checks': []}


def shot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
    state['checks'].append(name)


def tick():
    try:
        window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'VIEW_3D' for a in w.screen.areas))
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            scene = bpy.context.scene
            step = state['step']
            c = particles.active(scene)
            if step == 0:
                runtime.setup()
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                bpy.ops.frelled.particle_add()
                c = particles.active(scene)
                c.name = 'M33 synthetic halo'
                c.animation_source = 'SEQUENCE'
                assert bpy.ops.frelled.particle_source(filepath=str(OUT/'M33 halo sequence/halo_001.txt')) == {'FINISHED'}
                area.spaces.active.region_3d.view_rotation = Euler((1.1, 0, .3)).to_quaternion()
                area.spaces.active.region_3d.view_distance = 620
                state['viewport'] = [region.x, region.y, region.width, region.height]
            elif step == 1:
                assert not c.status, c.status
                renderer = rt.entries[rt.key(c)]['renderer']
                assert renderer.shader is not None and len(renderer.textures) == 2
                shot('gpu-frame001')
                scene.frame_set(100)
                c.colour_source = 'COLUMN_5'
            elif step == 2:
                assert not c.status, c.status
                shot('gpu-frame100-colour')
                c.opacity = 0
            elif step == 3:
                shot('gpu-opacity-zero')
                c.opacity = .25
            elif step == 4:
                shot('gpu-opacity-quarter')
                c.opacity = 1
                c.display_method = 'NATIVE'
            elif step == 5:
                state['native_waits'] = state.get('native_waits', 0) + 1
                if state['native_waits'] < 4:
                    return 2.
                assert not c.status, c.status
                shot('native-frame100')
                c.opacity = 0
            elif step == 6:
                shot('native-opacity-zero')
                c.opacity = .25
            elif step == 7:
                shot('native-opacity-quarter')
                c.opacity = 1
                c.display_method = 'GPU'
                scene.frelled.spectral_stretch = 3
            elif step == 8:
                assert not c.status, c.status
                shot('gpu-stretch3')
                scene.frelled.spectral_stretch = 1
                bpy.ops.screen.animation_play()
            elif step == 9:
                assert bpy.context.screen.is_animation_playing
                bpy.ops.screen.animation_cancel(restore_frame=False)
                assert not c.status, c.status
                state['playback_frame'] = scene.frame_current
                shot('gpu-playback')
                # Real Blender undo/redo, including renderer resource rebuild.
                bpy.ops.ed.undo_push(message='N-body before edit')
                c.size_source = 'CUSTOM'
                c.size = 3
                bpy.ops.ed.undo_push(message='N-body size edit')
                bpy.ops.ed.undo()
            elif step == 10:
                c = particles.active(bpy.context.scene)
                assert c.loaded and rt.entries[rt.key(c)]['renderer'] is not None
                assert c.size_source == 'COLUMN_4', c.size_source
                bpy.ops.ed.redo()
            elif step == 11:
                c = particles.active(bpy.context.scene)
                assert c.loaded and c.size_source == 'CUSTOM' and c.size == 3
                state['checks'].append('undo-redo-restores-renderer')
                c.size_source = 'COLUMN_4'
                c.size = 1
                bpy.context.scene.frame_set(1)
                demo = OUT/'Demo'/'M33 N-body demo.blend'
                demo.parent.mkdir(exist_ok=True)
                assert saving.save_project(str(demo)) == {'FINISHED'}
                state['demo'] = str(demo)
                (OUT/'gui-checks.json').write_text(json.dumps(state, indent=2))
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for a in window.screen.areas:
            a.tag_redraw()
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None


def reopen():
    try:
        if not state.get('reopen_redraw'):
            runtime.setup()
            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    area.tag_redraw()
            state['reopen_redraw'] = True
            return 2.
        c = particles.active(bpy.context.scene)
        assert c.loaded and c.particle_count == 10000 and not c.status
        assert (bpy.context.scene.frame_start, bpy.context.scene.frame_end, bpy.context.scene.frame_current) == (1, 100, 1)
        assert rt.entries[rt.key(c)]['renderer'].shader is not None
        bpy.ops.screen.screenshot(filepath=str(OUT/'demo-reopened.png'))
        (OUT/'reopen-check.json').write_text(json.dumps(dict(passed=True, count=c.particle_count, frame=1)))
    except Exception:
        (OUT/'reopen-error.txt').write_text(traceback.format_exc())
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(reopen if '--reopen' in sys.argv else tick, first_interval=3.)
