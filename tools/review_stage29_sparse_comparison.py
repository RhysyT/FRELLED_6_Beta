"""Native matched NGC2903 screenshots for the experimental sparse comparison."""
import json
import os
from pathlib import Path
import sys
import traceback
import uuid

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import analysis, axes, geometry, modes, runtime, spectral, volumes, work_paths

OUT = work_paths.directory('Stage29 sparse comparison')
CONFIG = Path(os.environ['BLENDER_USER_CONFIG']).resolve()
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == CONFIG
report = json.loads((OUT/'comparison.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
bpy.context.preferences.use_preferences_save = False
temporary = OUT/'temporary'
temporary.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.temporary_directory = str(temporary)
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.smooth_view = 0
viewer.register()


def scenario():
    yield 2.
    scene, window = bpy.context.scene, bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    space = area.spaces.active
    space.show_region_toolbar = False
    space.shading.type = 'MATERIAL'
    scene.frelled_analysis.filepath = report['source']
    scene.frelled.spectral_stretch = spectral.cube_factor(report['shape'])
    scene['frelled_mode'] = '3D'
    p = scene.frelled
    for name, value in report['display'].items():
        if name in ('live_low', 'live_high'):
            p[name] = value
        else:
            setattr(p, name, value)
    p['colour_low'], p['colour_high'] = p['live_low'], p['live_high']
    bank = modes.snapshot(scene)
    captures = []
    for variant in report['variants']:
        manifest = json.loads(Path(variant['manifest']).read_text())
        token = uuid.uuid4().hex
        item = dict(id=uuid.uuid4().hex, source_token=uuid.uuid4().hex,
                    source_identity=report['source_identity'], name=f"{variant['method']} sparse {variant['factor']}",
                    manifest=manifest, visible=True, banks={mode: dict(bank) for mode in ('3D', '2D')})
        job = dict(scene=scene, token=token, entries=[item], active_volume=item['id'],
                   manifest=manifest, mode='3D', volume_action='comparison', operation='assembly')
        for _message in volumes.build(scene, [item], token, '3D'):
            yield .001
        volumes.commit(job)
        analysis.after_import(scene)
        runtime.frame_cube(scene, manifest['shape'])
        scene.name = item['name']
        for label, direction in [('sky', (0, -1, 0)), ('oblique', (1, -.7, .8))]:
            space.region_3d.view_rotation = Vector(direction).to_track_quat('Z', 'Y')
            space.region_3d.view_perspective = 'ORTHO'
            runtime.frame_cube(scene, manifest['shape'])
            space.region_3d.view_distance *= 1.2
            geometry.apply_projection(scene, geometry.choose_projection(Vector(direction)), direction[geometry.AXES[geometry.choose_projection(Vector(direction))]] < 0)
            axes.capture_view(scene)
            axes.update(scene, reorient=True, force=True)
            p.status = f"NGC 2903: {variant['method']}, sparse factor {variant['factor']}, {label}"
            yield 2.
            path = OUT/f"{variant['method']}-{variant['factor']}-{label}.png"
            with bpy.context.temp_override(window=window):
                bpy.ops.screen.screenshot(filepath=str(path))
            captures.append(dict(method=variant['method'], factor=variant['factor'], view=label, screenshot=str(path)))
    (OUT/'screenshots.json').write_text(json.dumps(captures, indent=2))
    print('SPARSE_COMPARISON_CAPTURES', len(captures), flush=True)
    bpy.ops.wm.quit_blender()


steps = scenario()
def advance():
    try:
        return next(steps)
    except StopIteration:
        return None
    except Exception:
        (OUT/'gui-failure.txt').write_text(traceback.format_exc())
        print(traceback.format_exc(), flush=True)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(advance, first_interval=1.)
