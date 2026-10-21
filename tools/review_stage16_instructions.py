"""Check native Prepare, compact panel text and managed copying of instructions."""
import json
from pathlib import Path
import sys
import traceback

import bpy
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from frelled_animation import recipe
args = sys.argv[sys.argv.index('--')+1:]
package,out = map(Path,args[:2])
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == out/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
import viewer
from viewer import display_animation,figure_export,camera_animation,runtime,saving
viewer.register()
record,package,root = recipe.read(package)
bpy.ops.wm.open_mainfile(filepath=str(package.parent/'setup.blend'),use_scripts=True)
checks, state = [], dict(phase=0)


def check(label,value):
    assert value,label
    checks.append(label)
    print('PASS: '+label,flush=True)


def tick():
    try:
        window = bpy.context.window_manager.windows[0]
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window,area=area,region=region):
            scene = bpy.context.scene
            p = scene.frelled_display_animation
            if state['phase'] == 0:
                runtime.setup()
                for callback in (runtime.tick,runtime.setup):
                    if bpy.app.timers.is_registered(callback): bpy.app.timers.unregister(callback)
                p.start_display = json.dumps(record['start'])
                p.end_display = json.dumps(record['end'])
                before = set((root/'Animations').glob('RunStandaloneAnimation_*.txt'))
                check('Native Prepare succeeds', bpy.ops.frelled.prepare_display_animation() == {'FINISHED'})
                added = set((root/'Animations').glob('RunStandaloneAnimation_*.txt'))-before
                check('Native Prepare creates exactly one dated instruction file', len(added) == 1)
                state['instructions'] = next(iter(added))
                state['content'] = state['instructions'].read_bytes()
                check('Native Prepare shows the requested readiness instruction', p.status == 'Animation ready. To render, use "Run animation" or see the instructions in "Animations".')
                check('Prepare leaves rendering idle', display_animation.active is None and camera_animation._recording is None)
                preview = display_animation.preview_record(p.package)
                path,fmt = recipe.output_path(preview,display_animation.output(bpy.context,preview))
                short = display_animation.short_path(scene,path)
                check('Sequence label uses the project subdirectory and filename', short.startswith('Movies/') and not str(root) in short)
                check('External sequence labels retain only the final folder and filename', display_animation.short_path(scene,out/'Other movies/turn.png') == 'Other movies/turn.png')
                # Keep the review focused on the affected panel.
                for name in dir(bpy.types):
                    cls = getattr(bpy.types,name)
                    if (isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and cls.is_registered
                            and name.startswith('FRELLED_PT') and getattr(cls,'bl_category','') == 'FITS Figures'):
                        bpy.utils.unregister_class(cls)
                display_animation.FRELLED_PT_display_animation.bl_options = set()
                bpy.utils.register_class(display_animation.FRELLED_PT_display_animation)
            elif state['phase'] == 1:
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
            elif state['phase'] == 2:
                bpy.ops.screen.screenshot(filepath=str(out/'prepared-panel.png'))
                p.status = 'Complete. 3 frames written.'
                area.tag_redraw()
            elif state['phase'] == 3:
                bpy.ops.screen.screenshot(filepath=str(out/'complete-panel.png'))
                saving.save_project(str(out/'Copy/viewer.blend'),copy=True,show_save_modified_images_dialog=False)
                copied = out/'Copy/Animations'/state['instructions'].name
                check('Save Copy retains the instruction text in Animations', copied.is_file() and copied.read_bytes() == state['content'])
                check('Save Copy preserves the original instruction file', state['instructions'].read_bytes() == state['content'])
                recipe.write_json(out/'results.json',dict(success=True,checks=checks,instructions=str(state['instructions']),package=p.package))
                bpy.ops.wm.quit_blender()
                return None
        state['phase'] += 1
        return .5
    except BaseException:
        traceback.print_exc()
        recipe.write_json(out/'results.json',dict(success=False,checks=checks,error=traceback.format_exc()))
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick,first_interval=1.)
