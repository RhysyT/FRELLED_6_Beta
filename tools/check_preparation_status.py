"""Real viewport preparation must not leave its temporary panel status behind."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import bpy
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import direct_gpu, gpu_preparation, jobs, modes, progress, renderer_transition, runtime, work_paths
OUT = work_paths.directory('preparation-status')
checks = []


def check(label, result):
    if not result:
        raise AssertionError(label)
    checks.append(label)
    print('PASS', label, flush=True)


def settle(scene):
    for _ in range(160):
        area.tag_redraw()
        yield .05
        if jobs.active or modes.active_build or renderer_transition.busy():
            continue
        if scene.frelled_encoding.renderer == 'GPU' and direct_gpu.status(scene) != 'Direct GPU (limited occlusion)':
            continue
        yield .1
        return
    raise AssertionError((scene.frelled.status, direct_gpu.status(scene)))


def run():
    global area
    yield 1.
    scene = bpy.context.scene
    runtime.setup()
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    area.spaces.active.shading.type = 'MATERIAL'
    scene.frelled.show_fits = True
    scene.frelled_encoding.renderer = 'EEVEE'
    job = dict(mode='3D', imports=['XY','XZ','ZY'], exports=[], coverage=None)
    check('Successful complete 3D load has no lingering completion label', jobs.summary(job, job['imports']) == '')
    check('Partial loading still identifies the available projections', jobs.summary(job, ['XY']) == 'Loaded XY')
    check('Unavailable data still has an explanatory status', jobs.summary(job, []) == 'No requested images available')
    check('Export-only completion is retained', jobs.summary(dict(job, imports=[]), []) == 'Export complete')
    check('2D loading summary is unchanged', jobs.summary(dict(job, mode='2D'), job['imports']) == 'Loaded XY, XZ, ZY')
    check('Separate-image mode assembly preserves a deliberately blank status', jobs.summary(dict(operation='assembly', mode_status=''), []) == '')
    check('Separate-image mode assembly preserves the renderer announcement', jobs.summary(dict(operation='assembly', mode_status=modes.EEVEE_2D_MESSAGE), []) == modes.EEVEE_2D_MESSAGE)
    check('Other volume assemblies retain their completion summary', jobs.summary(dict(operation='assembly'), []) == 'Volumes updated')
    progress.status(scene, jobs.summary(job, job['imports']))
    original_draw = gpu_preparation.draw
    calls = []
    def counted(*args):
        calls.append(scene.frelled.status)
        original_draw(*args)
    gpu_preparation.draw = counted
    try:
        projection = scene['frelled_projection']
        rotation = area.spaces.active.region_3d.view_rotation.copy()
        gpu_preparation.views(scene)
        check('Actual 3D preparation draws all axes and restores the view', len(calls) == 7 and scene['frelled_projection'] == projection and area.spaces.active.region_3d.view_rotation.rotation_difference(rotation).angle < 1e-5)
        check('Successful preparation restores the blank loading-completion status', scene.frelled.status == '' and not gpu_preparation.drawing)
        area.tag_redraw()
        yield .2
        bpy.ops.screen.screenshot(filepath=str(OUT/'3d-clear.png'))
        scene.frelled_encoding.renderer = 'GPU'
        yield from settle(scene)
        with bpy.context.temp_override(area=area, region=region):
            bpy.ops.frelled.mode('EXEC_DEFAULT', target='2D')
        yield from settle(scene)
        check('Constructing 2D retains the Eevee switch announcement', scene.frelled_encoding.renderer == 'EEVEE' and scene.frelled.status == modes.EEVEE_2D_MESSAGE)
        calls.clear()
        gpu_preparation.views(scene)
        check('Actual 2D preparation restores the Eevee switch announcement', len(calls) == 7 and scene.frelled.status == modes.EEVEE_2D_MESSAGE)
        yield .2
        bpy.ops.screen.screenshot(filepath=str(OUT/'2d-notice.png'))
        def failed_draw(*args):
            raise RuntimeError('Injected preparation draw failure')
        gpu_preparation.draw = failed_draw
        gpu_preparation.views(scene)
        check('Preparation failure also restores the announcement and releases the guard', scene.frelled.status == modes.EEVEE_2D_MESSAGE and not gpu_preparation.drawing)
        count = [0]
        def newer_status(*args):
            original_draw(*args)
            count[0] += 1
            if count[0] == 7:
                progress.status(scene, 'Newer diagnostic')
        gpu_preparation.draw = newer_status
        gpu_preparation.views(scene)
        check('Preparation cleanup preserves a newer diagnostic', scene.frelled.status == 'Newer diagnostic')
    finally:
        gpu_preparation.draw = original_draw


def tick():
    try:
        return next(flow)
    except StopIteration:
        (OUT/'results.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2), encoding='utf-8')
        print('PREPARATION_STATUS_DONE', len(checks), flush=True)
        bpy.ops.wm.quit_blender()
    except Exception:
        error = traceback.format_exc()
        print(error, flush=True)
        (OUT/'failure.txt').write_text(error, encoding='utf-8')
        bpy.ops.wm.quit_blender()


if __name__ == '__main__':
    assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
    bpy.context.preferences.use_preferences_save = False
    flow = run()
    bpy.app.timers.register(tick, first_interval=.5)
