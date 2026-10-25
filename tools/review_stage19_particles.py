"""Inspect the maintained particle panel in an isolated native Blender window."""
import json
from pathlib import Path
import sys
import traceback
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage19 particles')
for name in ('gui-error.txt', 'gui-checks.json'):
    (OUT/name).unlink(missing_ok=True)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import particles, runtime
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
state = {'step': 0}


def tick():
    try:
        step = state['step']
        window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'VIEW_3D' for a in w.screen.areas))
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            if step == 0:
                runtime.setup()
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
            elif step == 1:
                bpy.ops.screen.screenshot(filepath=str(OUT/'empty.png'))
                bpy.ops.frelled.particle_add()
                particles.active(scene).name = 'Stars'
            elif step == 2:
                bpy.ops.screen.screenshot(filepath=str(OUT/'nbody.png'))
                bpy.ops.frelled.particle_add()
                component = particles.active(scene)
                component.name = 'Gas (header preview)'
                component.mode = 'SPH'
                # Explicit test-only header, never supplied to ordinary components.
                particles.set_columns(component, ['x', 'y', 'z', 'h', 'temperature'])
                component.colour_source = 'COLUMN_5'
                component.start_frame = 10
                component.end_frame = 100
            elif step == 3:
                bpy.ops.screen.screenshot(filepath=str(OUT/'sph-columns.png'))
                timeline = next(a for a in window.screen.areas if a.type == 'DOPESHEET_EDITOR' and a.ui_type == 'TIMELINE')
                timeline_region = next(r for r in timeline.regions if r.type == 'WINDOW')
                left = timeline_region.view2d.region_to_view(0, 0)[0]
                right = timeline_region.view2d.region_to_view(timeline_region.width, 0)[0]
                assert -13 < left < -7 and 107 < right < 113, (left, right)
                state['timeline'] = [left, right]
                particles.active(scene).animation_source = 'SEQUENCE'
            elif step == 4:
                bpy.ops.screen.screenshot(filepath=str(OUT/'sequence.png'))
                bpy.ops.frelled.particle_source('INVOKE_DEFAULT')
            elif step == 5:
                browser_window = next(w for w in bpy.context.window_manager.windows if any(a.type == 'FILE_BROWSER' for a in w.screen.areas))
                browser_area = next(a for a in browser_window.screen.areas if a.type == 'FILE_BROWSER')
                with bpy.context.temp_override(window=browser_window, area=browser_area):
                    bpy.ops.screen.screenshot(filepath=str(OUT/'source-browser.png'))
                    bpy.ops.file.cancel()
            elif step == 6:
                assert not any(a.type == 'FILE_BROWSER' for w in bpy.context.window_manager.windows for a in w.screen.areas)
                bpy.ops.frelled.particle_remove()
                bpy.ops.frelled.particle_remove()
                assert particles.active(scene) is None
                (OUT/'gui-checks.json').write_text(json.dumps(dict(
                    passed=6, checks=['Empty panel', 'N-body controls', 'SPH and test header columns',
                        'Timeline framed from zero with 10% padding', 'Sequence controls', 'File browser opens and cancels'],
                    visible_timeline=state['timeline']), indent=2))
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for screen_area in window.screen.areas:
            screen_area.tag_redraw()
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=2.)
