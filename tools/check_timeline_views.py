"""Native Timeline range checks through the XY/XZ/ZY navigation operators."""
from regression_paths import work as check_work
from pathlib import Path
import json
import sys
import traceback
import bpy
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('timeline-views')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == (OUT/'config').resolve()
bpy.context.preferences.use_preferences_save = False
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import geometry, modes, sampling, navigation
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)

# Three tiny images suffice: this checks Timeline framing, not image science.
# The manifest retains 100 spectral, 250 Dec and 64 RA slices.
shape = [100, 250, 64]
paths = {}
for projection, axis in sampling.AXIS.items():
    path = OUT/(projection+'.png')
    Image.fromarray(np.array([[0, 65535], [65535, 0]], dtype=np.uint16)).save(path)
    paths[projection] = [str(path)]*shape[axis]
manifest = dict(version=2, success=True, source=str(OUT/'fixture.fits'),
    shape=shape, hdu=0, settings=dict(low=0., high=1., log=False),
    encoding=sampling.ENCODING, indices=sampling.indices(shape), projections=paths,
    sparse_factor=0)
token = 'timeline-views'
scene['frelled_dataset'] = token
scene['frelled_manifest'] = json.dumps(manifest)
for _ in geometry.build_cube(scene, manifest, token, '2D'): pass
scene['frelled_mode'] = '2D'
scene['frelled_projection'] = 'XY'
modes.enter_timeline(scene)
scene.frame_set(50)
modes.sync_slice(scene)
window = bpy.context.window
state = {'step': 0}
report = {'checks': [], 'ranges': {}}

def check(condition, message):
    assert condition, message
    report['checks'].append(message)

def area():
    return next(a for a in window.screen.areas if a.type == 'VIEW_3D')

def timeline():
    return next(a for a in window.screen.areas if a.type == 'DOPESHEET_EDITOR' and a.ui_type == 'TIMELINE')

def bounds():
    region = next(r for r in timeline().regions if r.type == 'WINDOW')
    return [region.view2d.region_to_view(0,0)[0],
            region.view2d.region_to_view(region.width,0)[0]]

def view(projection):
    target = area()
    with bpy.context.temp_override(window=window, area=target,
            region=next(r for r in target.regions if r.type == 'WINDOW')):
        check(bpy.ops.frelled.navigate(action=projection) == {'FINISHED'}, projection+' navigation finishes')

def record(projection, count):
    visible = bounds()
    report['ranges'][projection] = visible
    check(scene.frame_start == 1 and scene.frame_end == count, projection+' playback bounds match slice count')
    # Framing must include both ends and approximately 10% padding each side.
    check(abs(visible[0]+.1*count) < max(2., .02*count) and
          abs(visible[1]-1.1*count) < max(2., .02*count), projection+' Timeline has approximately 10% padding')
    bpy.ops.screen.screenshot(filepath=str(OUT/(projection+'.png')))

def tick():
    try:
        step = state['step']
        if step == 0:
            viewer.runtime.setup()
            area().spaces.active.region_3d.view_location = (32, 50, 125)
            area().spaces.active.region_3d.view_distance = 400
            view('XY')
        elif step == 1:
            record('XY', 100)
            check(scene.frame_current == 50, 'XY framing preserves the current slice')
            scene.frame_set(75)
            view('XZ')
        elif step == 2:
            record('XZ', 250)
            check(modes.frames(scene)['XY'] == 75, 'Changing planes retains the remembered XY slice')
            view('ZY')
        elif step == 3:
            record('ZY', 64)
            view('XY')
        elif step == 4:
            check(scene.frame_current == 75, 'Returning to XY restores its remembered slice')
            record('XY-return', 100)
            state['before_ortho'] = bounds()
            view('ORTHO')
        elif step == 5:
            check(np.allclose(bounds(), state['before_ortho']), 'Ortho toggle does not reframe the Timeline')
            scene.frelled.height_lock = True
            view('XZ')
        elif step == 6:
            check(scene['frelled_projection'] == 'XY' and scene.frame_end == 100,
                  'Heightfield slice lock retains the active plane and playback range')
            record('height-lock', 100)
            scene.frelled.height_lock = False
            # Use a sparse timeline with ten available planes, not 100 original channels.
            sparse = modes.manifest(scene)
            sparse['indices']['XY'] = list(range(0,100,10))
            sparse['projections']['XY'] = sparse['projections']['XY'][:10]
            scene['frelled_manifest'] = json.dumps(sparse)
            modes.sync_slice(scene)
            view('XY')
        elif step == 7:
            record('sparse-XY', 10)
            scene['frelled_mode'] = '3D'
            state['before_3d'] = bounds()
            state['playback_3d'] = [scene.frame_start, scene.frame_end, scene.frame_current]
            view('XZ')
        elif step == 8:
            check(np.allclose(bounds(), state['before_3d']), '3D navigation retains the Timeline view')
            check([scene.frame_start, scene.frame_end, scene.frame_current] == state['playback_3d'],
                  '3D navigation retains playback bounds and frame')
            report['count'] = len(report['checks'])
            (OUT/'checks.json').write_text(json.dumps(report, indent=2))
            bpy.ops.wm.quit_blender()
            return None
        state['step'] += 1
        (OUT/'state.json').write_text(json.dumps(state))
        return 1.5
    except Exception:
        (OUT/'failure.txt').write_text(traceback.format_exc())
        (OUT/'partial.json').write_text(json.dumps(report, indent=2))
        bpy.ops.wm.quit_blender()
        return None

bpy.app.timers.register(tick, first_interval=3)
