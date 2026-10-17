from pathlib import Path
import sys, json, traceback
import bpy

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (ROOT/'work/stage10b/final-2026-10-13/config').resolve()
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import geometry, runtime
viewer.register()
stage = 0

def tick():
    global stage
    try:
        s = bpy.context.scene
        p = s.frelled
        if stage == 0:
            if bpy.app.timers.is_registered(runtime.tick):
                bpy.app.timers.unregister(runtime.tick)
            s['frelled_viewer'] = True
            s['frelled_dataset'] = 'layout-fixture'
            s['frelled_manifest'] = json.dumps({'settings': {'low': 0., 'high': 100.}})
            geometry.reset_live_range(s)
            p['live_low'] = 23.148148
            geometry.set_appearance(s)
        elif stage == 1:
            bpy.ops.screen.screenshot(filepath=str(OUT/'linked.png'))
            p.independent_colours = True
            p['colour_low'] = 0.
            geometry.set_appearance(s)
        elif stage == 2:
            bpy.ops.screen.screenshot(filepath=str(OUT/'different.png'))
            p['live_low'] = 0.
            p['live_high'] = 1.
            geometry.set_appearance(s)
        elif stage == 3:
            bpy.ops.screen.screenshot(filepath=str(OUT/'fine-range.png'))
            (OUT/'properties.json').write_text(json.dumps({key: p.id_properties_ui(key).as_dict() for key in ('live_low', 'live_high', 'colour_low', 'colour_high')}, indent=2))
            viewer.unregister()
            bpy.ops.wm.quit_blender()
            return None
        for area in bpy.context.screen.areas:
            area.tag_redraw()
        stage += 1
        return 1
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()

bpy.app.timers.register(tick, first_interval=3)
