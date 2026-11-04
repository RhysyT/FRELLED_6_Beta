"""Isolated UI and real worker confirmation check using three particle rows."""
from pathlib import Path
import json
import sys
import time
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import particle_jobs, particle_runtime, particles, runtime, safety_limits, work_paths
from viewer import axes, coordinates, regions, segmentation
import numpy as np
from astropy.io import fits

OUT = work_paths.directory('stage26-safety-gui')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
draw_errors = []
original_draw = safety_limits.FRELLED_OT_safety_choice.draw


def audited_draw(self, context):
    try:
        original_draw(self, context)
    except Exception:
        draw_errors.append(traceback.format_exc())
        raise


safety_limits.FRELLED_OT_safety_choice.draw = audited_draw
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
window = bpy.context.window
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
runtime.configure_view(area)
state = dict(phase=0, deadline=time.monotonic()+100)
checks = {}


def key(kind):
    window.event_simulate(type=kind, value='PRESS')
    window.event_simulate(type=kind, value='RELEASE')


def screenshot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))


def step():
    try:
        assert time.monotonic() < state['deadline'], state
        phase = state['phase']
        left = next(r for r in area.regions if r.type == 'UI')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        if phase == 0:
            left.active_panel_category = 'FITS Management'
            state['phase'] = 1
            return 1.
        if phase == 1:
            screenshot('developer-defaults')
            checks['developer_tab_visible'] = left.active_panel_category == 'FITS Management'
            window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=275, y=window.height-171)
            state['phase'] = 1.1
            return 8.
        if phase == 1.1:
            screenshot('limit-tooltip')
            window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=600, y=500)
            state['phase'] = 1.15
            return 1.
        if phase == 1.15:
            window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=202, y=window.height-171)
            state['phase'] = 1.2
            return 2.5
        if phase == 1.2:
            screenshot('apply-tooltip')
            bpy.ops.frelled.particle_add()
            component = particles.active(scene)
            component.display_method = 'NATIVE'
            path = OUT/'tiny.txt'
            path.write_text('0 0 0\n1 1 1\n2 2 2\n')
            particle_runtime.busy = True
            component.filepath = str(path)
            particle_runtime.busy = False
            scene.frelled_safety.particle_count = 2
            particle_jobs.start(component, reset_columns=True)
            state['component'] = component
            state['phase'] = 2
            return .2
        if phase == 2:
            if not safety_limits.pending:
                return .2
            state['phase'] = 3
            return .5
        if phase == 3:
            screenshot('particle-confirmation')
            key('ESC')
            state['phase'] = 4
            return .5
        if phase == 4:
            component = state['component']
            assert not safety_limits.pending and not component.loaded
            checks['particle_cancel_does_not_load'] = True
            particle_jobs.start(component, reset_columns=True)
            state['phase'] = 5
            return .2
        if phase == 5:
            if not safety_limits.pending:
                return .2
            state['phase'] = 6
            return .5
        if phase == 6:
            key('RET')
            state['phase'] = 7
            return .5
        if phase == 7:
            component = state['component']
            if particle_jobs.active:
                return .2
            assert component.loaded and component.particle_count == 3, component.status
            checks['particle_proceed_retries_real_worker'] = True
            scene.frelled_safety.particle_count = 50_000_000
            def accepted(mode):
                checks['object_choice_default_combined'] = mode == 'COMBINED'
            with bpy.context.temp_override(area=area, region=region):
                safety_limits.choose(scene, '3 query markers exceed the test limit of 2.', accepted, objects=True)
            state['phase'] = 8
            return .5
        if phase == 8:
            screenshot('object-choice')
            key('RET')
            state['phase'] = 9
            return .5
        if phase == 9:
            assert checks['object_choice_default_combined'] and not safety_limits.pending
            project = OUT/'Project'
            project.mkdir(exist_ok=True)
            scene.frelled_project.directory = str(project)
            mask = np.zeros((3, 3, 3), dtype='f4')
            mask[0, 0, 0], mask[2, 2, 2] = 1, 2
            path = OUT/'tiny-mask.fits'
            fits.writeto(path, mask, overwrite=True)
            scene.frelled_analysis.filepath = str(path)
            axes.commit(scene, coordinates.build_model(str(path), convention='PIXELS'))
            regions.create(bpy.context, 'Safety_001', 'CUBOID', (1.5, 1.5, 1.5), np.diag((3., 3., 3.)))
            scene.frelled_mapping.product = 'SEGMENTATION'
            scene.frelled_mapping.segmentation.filepath = str(path)
            scene.frelled_safety.segmentation_objects = 1
            with bpy.context.temp_override(area=area, region=region):
                bpy.ops.frelled.mapping_placeholder('INVOKE_DEFAULT', action='GENERATE')
            state['phase'] = 10
            return .5
        if phase == 10:
            screenshot('segmentation-choice')
            key('RET')
            state['phase'] = 11
            return .5
        assert len(segmentation.objects(scene)) == 1
        checks['segmentation_native_choice_combines'] = True
        scene.frelled_safety.segmentation_objects = 1_000
        assert not draw_errors, draw_errors
        checks['dialog_draws_without_errors'] = True
        screenshot('developer-restored-defaults')
        checks['delivery_particle_default_restored'] = scene.frelled_safety.particle_count == 50_000_000
        checks['preferences_autosave_disabled'] = not bpy.context.preferences.use_preferences_save
        assert all(checks.values()), checks
        (OUT/'checks.json').write_text(json.dumps(checks, indent=2))
        print('STAGE26_GUI', checks, flush=True)
        bpy.ops.wm.quit_blender()
        return None
    except Exception:
        (OUT/'checks.json').write_text(json.dumps(dict(success=False, error=traceback.format_exc(), checks=checks), indent=2))
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(step, first_interval=2.)
