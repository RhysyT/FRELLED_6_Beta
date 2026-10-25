"""Inspect static frame bounds and the revised particle tooltips in Blender."""
import json
from pathlib import Path
import sys
import traceback

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage20 Single UX')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_tooltips = True
from viewer import particles, runtime
state = {'step': 0, 'views': []}
for name in ('gui-checks.json', 'gui-error.txt'):
    (OUT/name).unlink(missing_ok=True)


def shot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
    state['views'].append(name)


def tick():
    try:
        window = bpy.context.window
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            c = particles.active(bpy.context.scene)
            step = state['step']
            if step == 0:
                runtime.setup()
                source = work_paths.directory('Stage20 N-body')/'M33 halo sequence/halo_042.txt'
                data = OUT/'gui-data'
                data.mkdir(exist_ok=True)
                for name in ('halo_000.txt', 'halo.txt'):
                    (data/name).write_bytes(source.read_bytes())
                c.animation_source = 'SEQUENCE'
                c.filepath = str(source)
                c.particles_per_frame = 1
                c.animation_source = 'SINGLE'
                c.colour_source = 'CUSTOM'
                assert c.loaded and not c.status and c.particles_per_frame == 0
                assert (c.start_frame, c.end_frame, bpy.context.scene.frame_current) == (42, 42, 42)
                area.spaces.active.region_3d.view_distance = 620
            elif step == 1:
                shot('single-suffix42')
                window.cursor_warp(395, window.height-489)
            elif step == 2:
                shot('colour-tooltip')
                window.cursor_warp(145, window.height-602)
            elif step == 3:
                shot('single-tooltip')
                window.cursor_warp(1000, 200)
                c.filepath = str(OUT/'gui-data/halo_000.txt')
            elif step == 4:
                assert c.loaded and not c.status and (c.start_frame, c.end_frame, bpy.context.scene.frame_current) == (0, 0, 0)
                shot('single-frame-zero')
                c.filepath = str(OUT/'gui-data/halo.txt')
            elif step == 5:
                assert c.loaded and not c.status and (c.start_frame, c.end_frame, bpy.context.scene.frame_current) == (1, 1, 1)
                shot('single-default-one')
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


bpy.app.timers.register(tick, first_interval=3.)
