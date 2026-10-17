"""Apply requested empty-viewer defaults, preserving the previous template."""
from pathlib import Path
import shutil
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'FRELLED 6/work/phase2-ux/gui'
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.save_version = 0
source = ROOT/'FRELLED 6/FRELLED_v6.0.0_dev.blend'
assert Path(bpy.data.filepath) == source
backup = OUT.parent/'template-before.blend'
if not backup.exists(): shutil.copyfile(source, backup)
review_only = '--review-only' in sys.argv
import viewer
window = bpy.context.window
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
state = {'step': 0}
def tick():
    try:
        with bpy.context.temp_override(window=window, area=area):
            step = state['step']
            if step == 0:
                viewer.runtime.setup()
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Analysis'
            elif step == 1:
                if not review_only:
                    tools = next(r for r in area.regions if r.type == 'TOOLS')
                    x, y = tools.x+16, area.y+area.height-18
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
                    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
                    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
            elif step == 2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'template-defaults.png'))
                # The coordinate header is the sole previously-expanded target
                # in the maintained template. Other requested panels are closed.
                if not review_only:
                    bpy.ops.wm.save_as_mainfile(filepath=str(source))
            elif step == 3:
                # A compact view lets the normal Spectral analysis panel fit.
                for cls in (viewer.regions.FRELLED_PT_regions, viewer.mapping.FRELLED_PT_mapping):
                    cls.poll = classmethod(lambda cls, context: False)
                area.tag_redraw()
            elif step == 4:
                bpy.ops.screen.screenshot(filepath=str(OUT/'template-compact.png'))
                state['step'] = 5
                return 1
            elif step == 5:
                action = OUT/'expand-spectra.json'
                if not action.exists(): return 1
                import json
                point = json.loads(action.read_text()); action.unlink()
                window.event_simulate(type='MOUSEMOVE', value='NOTHING', **point)
                window.event_simulate(type='LEFTMOUSE', value='PRESS', **point)
                window.event_simulate(type='LEFTMOUSE', value='RELEASE', **point)
            elif step == 6:
                bpy.ops.screen.screenshot(filepath=str(OUT/'spectra-sidebar.png'))
                bpy.ops.wm.quit_blender()
                return None
            state['step'] += 1
        return 2
    except Exception:
        (OUT/'template-failure.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None
bpy.app.timers.register(tick, first_interval=3)
