"""Inspect compact N-body controls in the existing trusted M33 demo."""
import json
from pathlib import Path
import sys
import traceback

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage20 N-body refinements')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_tooltips = True
from viewer import particles, particle_runtime as rt, runtime, saving
state = {'step': 0, 'checks': []}
for name in ('gui-checks.json', 'gui-error.txt'):
    (OUT/name).unlink(missing_ok=True)


def shot(name):
    bpy.ops.screen.screenshot(filepath=str(OUT/(name+'.png')))
    state['checks'].append(name)


def tick():
    try:
        window = bpy.context.window
        area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
        region = next(r for r in area.regions if r.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            scene = bpy.context.scene
            c = particles.active(scene)
            step = state['step']
            if step == 0:
                runtime.setup()
                c.colour_source = 'CUSTOM'
                c.size_source = 'COLUMN_4'
                c.display_method = 'GPU'
                c.animation_source = 'SEQUENCE'
                scene.frame_set(1)
                state['sequence'] = c.filepath
            elif step == 1:
                assert c.loaded and not c.status
                shot('sequence-custom')
                c.colour_source = 'COLUMN_5'
                c.colour_scheme = 'viridis'
                c.size_multiplier = 2
            elif step == 2:
                assert not c.status
                shot('sequence-viridis-multiplier')
                window.cursor_warp(220, window.height-397)
            elif step == 3:
                shot('component-tooltip')
                window.cursor_warp(1000, 200)
                c.display_method = 'NATIVE'
            elif step == 4:
                state['native_waits'] = state.get('native_waits', 0)+1
                if state['native_waits'] < 3:
                    return 2.
                assert not c.status
                shot('native-viridis-multiplier')
                c.display_method = 'GPU'
                source = OUT/'single.txt'
                source.write_text('# NPARTICLES=2\n# x y z radius scalar\n120 110 30 2 0\n170 150 50 3 1\n125 115 35 2 0\n175 155 55 3 1\n')
                c.animation_source = 'SINGLE'
                c.end_frame = 0
                c.filepath = str(source)
                c.end_frame = 0
                c.particles_per_frame = 2
            elif step == 5:
                assert c.loaded and not c.status and c.particle_count == 2
                assert (c.start_frame, c.end_frame) == (1, 2)
                shot('single-particles-range')
                c.mode = 'SPH'
            elif step == 6:
                assert c.loaded and not c.status and rt.entries[rt.key(c)]['renderer'].soft
                shot('sph-display')
                c.mode = 'NBODY'
                c.animation_source = 'SEQUENCE'
                assert bpy.ops.frelled.particle_source(filepath=state['sequence']) == {'FINISHED'}
                c.colour_source = 'COLUMN_5'
                c.colour_scheme = 'viridis'
                c.size_multiplier = 1
                scene.frame_set(1)
                area.spaces.active.region_3d.view_distance = 620
                project = OUT/'Demo'/'M33 refined N-body.blend'
                project.parent.mkdir(exist_ok=True)
                assert saving.save_project(str(project)) == {'FINISHED'}
                state['demo'] = str(project)
            elif step == 7:
                assert not c.status and rt.entries[rt.key(c)]['renderer'].shader is not None
                shot('refined-demo')
                (OUT/'gui-checks.json').write_text(json.dumps(state, indent=2))
                bpy.ops.wm.quit_blender()
                return None
        state['step'] += 1
        for a in window.screen.areas:
            a.tag_redraw()
        return 2.
    except Exception:
        (OUT/'gui-error.txt').write_text(traceback.format_exc())
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3.)
