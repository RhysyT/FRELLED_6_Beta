"""Bounded Blender lifecycle/settings checks for the particle GUI scaffold."""
import json
from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage19 particles')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import particles, saving, panel_help

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
settings = scene.frelled_particles
check('Empty template has no particle components', len(settings.components) == 0)
check('Particle panel follows Main and stays expanded',
      particles.FRELLED_PT_particles.bl_order == 1 and not particles.FRELLED_PT_particles.bl_options)
check('Help route resolves to placeholder', (REPO/'FRELLED 6/docs/help'/panel_help.PAGES['particles'][1]).is_file())
objects = len(bpy.data.objects)
check('Add component', bpy.ops.frelled.particle_add() == {'FINISHED'})
a = particles.active(scene)
check('GPU N-body and Custom defaults', (a.mode, a.display_method, a.colour_source, a.size_source) ==
      ('NBODY', 'GPU', 'CUSTOM', 'CUSTOM'))
particles.set_columns(a, ['x', 'y', 'z', 'h', 'temperature'])
check('Fourth column defaults to size, colour stays Custom', a.size_source == 'COLUMN_4' and a.colour_source == 'CUSTOM')
a.colour_source = 'COLUMN_5'
check('Property column selectable', a.colour_source == 'COLUMN_5')
a.name = 'Gas'
a.mode = 'SPH'
a.visible = False
a.size = 2.5
scene.use_preview_range = True
a.start_frame = 10
a.end_frame = 80
check('Manual range updates playback and preview range',
      (scene.frame_start, scene.frame_end, scene.frame_preview_start, scene.frame_preview_end) == (10, 80, 10, 80))
a.end_frame = 0
check('Zero bound leaves timeline unchanged', scene.frame_end == 80)
a.end_frame = 5
check('Inverted bounds leave timeline unchanged', (scene.frame_start, scene.frame_end) == (10, 80))
a.end_frame = 80
a.animation_source = 'SEQUENCE'
check('Sequence leaves manual bounds and timeline unchanged', (a.start_frame, a.end_frame, scene.frame_end) == (10, 80, 80))
bpy.ops.frelled.particle_add()
b = particles.active(scene)
b.name = 'Stars'
b.display_method = 'NATIVE'
check('Components have independent settings', a.mode == 'SPH' and b.mode == 'NBODY' and b.visible and not a.visible)
project = OUT/'Project'/'particle-gui.blend'
project.parent.mkdir(exist_ok=True)
check('Save using maintained project helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
settings = scene.frelled_particles
a, b = settings.components
check('Settings survive reopen', a.name == 'Gas' and a.size == 2.5 and a.mode == 'SPH' and
      a.colour_source == 'COLUMN_5' and a.size_source == 'COLUMN_4' and b.display_method == 'NATIVE')
settings.index = 0
check('Removing active component selects remaining component', bpy.ops.frelled.particle_remove() == {'FINISHED'} and particles.active(scene).name == 'Stars')
bpy.ops.frelled.particle_remove()
check('Empty removal is unavailable', not bpy.ops.frelled.particle_remove.poll())
source = str(OUT/'not-read_001.txt')
check('Browser result records path without reading or creating particles',
      bpy.ops.frelled.particle_source(filepath=source) == {'FINISHED'} and
      particles.active(scene).filepath == source and not Path(source).exists() and len(bpy.data.objects) == objects)
check('No invented columns for unread source', len(particles.active(scene).columns) == 0)
particles.set_columns(particles.active(scene), ['x', 'y', 'z', 'h'])
particles.active(scene).filepath = source + '.csv'
check('Editing source clears previous header choices', particles.active(scene).size_source == 'CUSTOM' and
      len(particles.active(scene).columns) == 0)
source += '.csv'
viewer.unregister()
check('Unregister removes scene API', not hasattr(bpy.types.Scene, 'frelled_particles'))
viewer.register()
check('Re-registration restores saved settings', particles.active(bpy.context.scene).filepath == source)
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 19: {len(checks)} checks passed', flush=True)
