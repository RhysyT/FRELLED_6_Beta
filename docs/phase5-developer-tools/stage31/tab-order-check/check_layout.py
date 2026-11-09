import json
import os
from pathlib import Path
import sys
import traceback
import bpy
ROOT = Path('C:\\Users\\rhysy\\Documents\\Codex\\FRELLED 6\\FRELLED-dev')
OUT = Path(os.environ['FRELLED_WORK_DIR']) / 'tab-order'
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT / 'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.ui_scale = 0.8
sys.path.insert(0, str(ROOT / 'FRELLED 6'))
import viewer
from viewer import work_paths
assert work_paths.directory('tab-order') == OUT
bpy.context.scene['frelled_viewer'] = True
viewer.register()
state = {'step': 0}
def tick():
    try:
        area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'UI')
        step = state['step']
        if step == 0:
            region.active_panel_category = 'FITS Display'
        elif step == 1:
            bpy.ops.screen.screenshot(filepath=str(OUT / 'display.png'))
            region.active_panel_category = 'FITS Management'
        elif step == 2:
            bpy.ops.screen.screenshot(filepath=str(OUT / 'management.png'))
            from viewer import project_management, recreation, safety_limits, encoding_controls, blender_controls, component_controls
            panels = [project_management.FRELLED_PT_project_management, recreation.FRELLED_PT_recreation, safety_limits.FRELLED_PT_safety_limits, encoding_controls.FRELLED_PT_encoding, blender_controls.FRELLED_PT_blender_controls, component_controls.FRELLED_PT_components]
            assert [p.bl_order for p in panels] == list(range(10,16))
            assert ['DEFAULT_CLOSED' in getattr(p, 'bl_options', set()) for p in panels] == [False, False, True, True, True, True]
            (OUT / 'result.json').write_text(json.dumps({'panel_metadata': 'passed', 'screenshots': ['display.png', 'management.png']}, indent=2))
            bpy.ops.wm.quit_blender()
            return None
        state['step'] += 1
        area.tag_redraw()
        return 2.0
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None
bpy.app.timers.register(tick, first_interval=3.0)
