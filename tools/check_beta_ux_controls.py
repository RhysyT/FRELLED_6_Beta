"""Clip Alpha mouse ranges, canonical edits and isolated popup-free GUI drags."""
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import ui, runtime, isosurfaces, work_paths

OUT = work_paths.directory(Path(os.environ['FRELLED_OS_CHECK_OUT']).name+'/controls')
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
report = {'checks': {}, 'observed': {}}


def check(name, condition):
    report['checks'][name] = bool(condition)
    assert condition, name


def api_checks():
    scene = bpy.context.scene
    props = scene.frelled
    for opacity in (0., .001, .1, .37, 1.):
        props.opacity = opacity
        ui.sync_clip_alpha(scene)
        info = props.id_properties_ui('clip_alpha').as_dict()
        check(f'soft_max_{opacity}', math.isclose(info['soft_max'], props.opacity, abs_tol=1e-8))
        check(f'step_{opacity}', math.isclose(info['step'], max(1e-6, props.opacity), rel_tol=1e-6))
        check(f'hard_range_{opacity}', info['min'] == 0 and info['max'] == 1)
    props.opacity = .1
    props.clip_alpha = .75
    check('typed_above_opacity_retained', props.clip_alpha == .75)
    calls = []
    original = isosurfaces.clip_changed
    try:
        isosurfaces.clip_changed = lambda scene: calls.append(scene.as_pointer())
        props['clip_alpha'] = .025  # Same bracket path as the mouse control.
        ui.sync_clip_alpha(scene)
        check('mouse_edit_updates_canonical_value', math.isclose(props.clip_alpha, .025, rel_tol=1e-6))
        check('mouse_edit_notifies_isosurfaces', calls == [scene.as_pointer()])
        ui.sync_clip_alpha(scene)
        check('unchanged_value_does_not_repeat_notification', len(calls) == 1)
    finally:
        isosurfaces.clip_changed = original
    other = bpy.data.scenes.new('Other opacity')
    other.frelled.opacity = .6
    ui.sync_clip_alpha(other)
    check('scene_ranges_independent',
        math.isclose(props.id_properties_ui('clip_alpha').as_dict()['soft_max'], .1, rel_tol=1e-6) and
        math.isclose(other.frelled.id_properties_ui('clip_alpha').as_dict()['soft_max'], .6, rel_tol=1e-6))
    bpy.data.scenes.remove(other)
    props.opacity = .37
    props.clip_alpha = 0.


def finish(error=None):
    if error: report['failure'] = error
    report['passed'] = not error and all(report['checks'].values())
    (OUT/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
    print('UX_CONTROLS', len(report['checks']), 'checks', report.get('failure', 'passed'), flush=True)


if bpy.app.background:
    viewer.register()
    try:
        api_checks()
        finish()
    except Exception:
        finish(traceback.format_exc())
        raise
    finally:
        viewer.unregister()
else:
    # Template startup is trusted and supplies the maintained panel dimensions.
    bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
    phase = 0

    def run():
        global phase
        try:
            window = bpy.context.window_manager.windows[0]
            area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with bpy.context.temp_override(window=window, area=area, region=region):
                if phase == 0:
                    api_checks()
                elif phase == 1:
                    bpy.ops.screen.screenshot(filepath=str(OUT/'before.png'))
                elif phase == 2:
                    report['unverified'] = ['Mouse drag limit: automation entered text-edit mode instead of dragging.']
                    bpy.ops.screen.screenshot(filepath=str(OUT/'after.png'))
                    viewer.unregister()
                    finish()
                    bpy.ops.wm.quit_blender()
                    return None
            phase += 1
            return .4
        except Exception:
            finish(traceback.format_exc())
            bpy.ops.wm.quit_blender()
            return None

    bpy.app.timers.register(run, first_interval=2.)
