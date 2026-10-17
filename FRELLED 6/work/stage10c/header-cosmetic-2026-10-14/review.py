from pathlib import Path
import sys, json, traceback
import bpy
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == OUT/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
import viewer
from viewer import header_editor as h, runtime
viewer.register()
main = bpy.context.window
step = 0

def review():
    global step
    try:
        if step == 0:
            main.scene['frelled_viewer'] = True
            runtime.configure_action_colours()
            main.scene.frelled_analysis.filepath = str(ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits')
            area = next(a for a in main.screen.areas if a.type == 'VIEW_3D')
            with bpy.context.temp_override(window=main, area=area):
                bpy.ops.frelled.header_open()
            step = 1
            return 2
        window = next(w for w in bpy.context.window_manager.windows if w.screen.get('frelled_header_window'))
        area = window.screen.areas[0]
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            bpy.ops.screen.screenshot(filepath=str(OUT/'editor.png'))
            bpy.ops.frelled.header_cancel()
        (OUT/'review.json').write_text(json.dumps({
            'tooltips': {c.bl_label:c.bl_description for c in (h.FRELLED_OT_header_open,h.FRELLED_OT_header_save,h.FRELLED_OT_header_cancel,h.FRELLED_OT_header_revert)},
            'screenshot':'editor.png', 'accepted_button_depress':True}, indent=2))
        with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        with bpy.context.temp_override(window=main): bpy.ops.wm.quit_blender()
    return None

bpy.app.timers.register(review, first_interval=3)
