"""Single-mode metadata reset, static frame numbers and tooltip checks."""
import json
from pathlib import Path
import sys

import bpy

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage20 Single UX')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import particles, particle_io as io, particle_runtime as rt, saving

checks = []
def check(label, result):
    assert result, label
    checks.append(label)

def table(name, rows=2, metadata=2):
    path = OUT/name
    path.write_text((f'# NPARTICLES={metadata}\n' if metadata else '') +
                    '# x y z\n' + ''.join(f'{i} {i+1} {i+2}\n' for i in range(rows)))
    return path

for name, number in [('plain.txt', 1), ('halo_007.txt', 7), ('halo_042.txt', 42),
                     ('halo_000.txt', 0), ('M33.txt', 1)]:
    path = table(name)
    source = io.Source(path, start=20, end=100)
    check('Single frame ignores stale bounds: '+name, (source.start, source.end) == (number, number) and
          len(source.frame(number)) == 2)
source = io.Source(table('allrows_013.txt', metadata=0), start=20, end=100)
check('No metadata treats all rows as a static suffix frame', (source.start, source.end, source.count) == (13, 13, 2))
source = io.Source(table('override_015.txt', rows=4), count=4, start=20, end=100)
check('Manual count equal to row count makes a static suffix frame', (source.start, source.end) == (15, 15))
source = io.Source(table('multi_042.txt', rows=4), start=8)
check('Multi-frame source retains manual start rather than suffix', (source.start, source.end) == (8, 9))
try:
    io.Source(table('limit_1048575.txt'))
except ValueError:
    check('Static suffix obeys Blender frame limit', True)
else:
    raise AssertionError('Static suffix obeys Blender frame limit')

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.use_preview_range = True
bpy.ops.frelled.particle_add()
c = particles.active(scene)
c.animation_source = 'SEQUENCE'
c.particles_per_frame = 1
c.filepath = str(OUT/'halo_042.txt')
check('Sequence fixture loaded with a preceding manual count', c.loaded and c.particles_per_frame == 1)
c.animation_source = 'SINGLE'
check('Switching Single resets count and reads metadata', c.loaded and c.particles_per_frame == 0 and
      rt.entries[rt.key(c)]['source'].count == 2 and c.particle_count == 2)
check('Static suffix updates controls and timeline', (c.start_frame, c.end_frame,
      scene.frame_start, scene.frame_end, scene.frame_current,
      scene.frame_preview_start, scene.frame_preview_end) == (42, 42, 42, 42, 42, 42, 42))
c.particles_per_frame = 1
check('Manual count remains editable after switching Single', c.loaded and c.particles_per_frame == 1 and c.particle_count == 1)
c.end_frame = 0
check('Range edits do not reset the manual count', c.loaded and c.particles_per_frame == 1 and (c.start_frame, c.end_frame) == (42, 43))
scene.frame_set(43)
check('Manual count indexes subsequent rows', rt.entries[rt.key(c)]['data'][0, 0] == 1)
c.animation_source = 'SEQUENCE'
c.animation_source = 'SINGLE'
check('Switching back rechecks metadata despite prior manual override', c.loaded and c.particles_per_frame == 0 and
      (c.start_frame, c.end_frame, c.particle_count) == (42, 42, 2))
c.filepath = str(OUT/'plain.txt')
check('Static path without suffix resets to frame one', c.loaded and (c.start_frame, c.end_frame, scene.frame_current) == (1, 1, 1))
c.filepath = str(OUT/'halo_000.txt')
check('Frame zero is a valid inferred static frame', c.loaded and (c.start_frame, c.end_frame, scene.frame_start, scene.frame_end, scene.frame_current) == (0, 0, 0, 0, 0))
project = OUT/'Project'/'single-ux.blend'
project.parent.mkdir(exist_ok=True)
check('Save inferred frame zero', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
c = particles.active(scene)
check('Reopen retains inferred static bounds and metadata mode', c.loaded and c.particles_per_frame == 0 and
      (c.start_frame, c.end_frame, scene.frame_current) == (0, 0, 0))
props = c.bl_rna.properties
check('Colour dropdown wording', props['colour_source'].description ==
      'Set a single custom colour value, or choose a column to use for determining the colour mapping (provides an option to select a colour scheme).')
check('Size dropdown wording', props['size_source'].description ==
      'Use a single value for particle size, or determine size values using a specified column.')
check('Single tooltip wording', props['animation_source'].enum_items['SINGLE'].description ==
      'Read all the frames from one file. Requires a constant number of particles per frame.')
for name in ('filepath', 'visible', 'colour', 'colour_scheme', 'size', 'size_multiplier',
             'opacity', 'colour_source', 'size_source', 'particles_per_frame',
             'start_frame', 'end_frame', 'sequence_start', 'sequence_end'):
    assert props[name].description.endswith('.'), name
for name in ('mode', 'display_method', 'colour_scheme', 'animation_source'):
    assert all(i.description.endswith('.') for i in props[name].enum_items), name
assert all(item[2].endswith('.') for item in particles.column_items(c, bpy.context))
assert all(cls.bl_description.endswith('.') for cls in particles.CLASSES if issubclass(cls, bpy.types.Operator))
check('Panel property, enum and operator tooltips end with full stops', True)
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 20 Single UX: {len(checks)} checks passed', flush=True)
