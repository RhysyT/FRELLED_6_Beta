"""Focused appearance, variable-count sequence and persistence checks."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage20 N-body refinements')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import palettes, particles, particle_runtime as rt, saving

checks = []
def check(label, result):
    assert result, label
    checks.append(label)

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.frelled.particle_add()
c = particles.active(scene)
check('Component and selection tooltip wording', c.tooltip == particles.COMPONENT_TOOLTIP and
      [p for p in c.bl_rna.properties if p.identifier == 'name'][-1].description == particles.COMPONENT_TOOLTIP and
      scene.frelled_particles.bl_rna.properties['index'].description == particles.COMPONENT_TOOLTIP)
check('GPU label shortened', c.bl_rna.properties['display_method'].enum_items['GPU'].name == 'GPU')
check('Animation labels shortened', [i.name for i in c.bl_rna.properties['animation_source'].enum_items] == ['Single', 'Sequence'])
check('Sequence tooltip wording', c.bl_rna.properties['animation_source'].enum_items['SEQUENCE'].description ==
      'Read from a sequence of files named according to the frame, e.g. "Particles_001.txt, Particles_002.txt..." etc.')
check('Particles label and fixed-count tooltip', c.bl_rna.properties['particles_per_frame'].name == 'Particles' and
      'Constant' in c.bl_rna.properties['particles_per_frame'].description)
check('Same colour schemes as Display controls',
      [(i.identifier, i.name) for i in c.bl_rna.properties['colour_scheme'].enum_items] ==
      [(i.identifier, i.name) for i in scene.frelled.bl_rna.properties['scheme'].enum_items])
particles.set_columns(c, ['x', 'y', 'z', 'radius', 'scalar'])
rows = np.array([[1, 2, 3, .5, 0], [4, 5, 6, 1, .5], [7, 8, 9, 2, 1]])
check('Size stays Custom for five columns without recognised size headers', c.size_source == 'CUSTOM' and
      np.all(rt.packed(c, rows)[:, 3] == c.size))
c.size_source = 'COLUMN_4'
check('Column radius initially unscaled', np.array_equal(rt.packed(c, rows)[:, 3], rows[:, 3]))
c.size_multiplier = 2.5
check('Column radii multiplied', np.array_equal(rt.packed(c, rows)[:, 3], rows[:, 3]*2.5))
c.size_source = 'COLUMN_5'
check('Choosing another column resets multiplier', c.size_multiplier == 1)
c.size_source = 'CUSTOM'
c.size = 4
check('Custom radius remains absolute', np.array_equal(rt.packed(c, rows)[:, 3], [4, 4, 4]))
c.size_source = 'COLUMN_4'
check('Choosing column after Custom resets to unity', c.size_multiplier == 1 and np.array_equal(rt.packed(c, rows)[:, 3], rows[:, 3]))
c.size_source = 'CUSTOM'
check('Custom radius retained separately', c.size == 4)
c.colour_source = 'COLUMN_5'
for scheme, _, _, _ in palettes.ITEMS:
    c.colour_scheme = scheme
    data = rt.packed(c, rows)
    lut = palettes.table(scheme)
    assert np.allclose(data[0, 4:7], lut[0, :3]) and np.allclose(data[-1, 4:7], lut[-1, :3])
    assert np.isfinite(data).all()
check('All 27 shared colour schemes map endpoints correctly', True)
c.colour_scheme = 'GREY'
check('Grey midpoint uses the shared scene-linear lookup', np.allclose(rt.packed(c, rows)[1, 4:7],
      (palettes.table('GREY')[127, :3]+palettes.table('GREY')[128, :3])/2))
c.colour_source = 'CUSTOM'
c.colour = (.2, .4, .8)
check('Custom colour independent of selected colour scheme', np.allclose(rt.packed(c, rows)[:, 4:7], [.2, .4, .8]))

# Deliberately unequal frame sizes, with unchanged table schema.
paths = [OUT/f'variable_{i:03d}.txt' for i in range(1, 4)]
for path, count in zip(paths, (1, 3, 2)):
    np.savetxt(path, rows[:count], header='x y z radius scalar')
c.animation_source = 'SEQUENCE'
check('Variable-count sequence loads', bpy.ops.frelled.particle_source(filepath=str(paths[0])) == {'FINISHED'})
check('Choosing a new source restores Custom size', c.size_source == 'CUSTOM')
c.size_source = 'COLUMN_4'
c.colour_source = 'COLUMN_5'
c.colour_scheme = 'viridis'
c.size_multiplier = 1.75
entry = rt.entries[rt.key(c)]
for frame, count in zip(range(1, 4), (1, 3, 2)):
    scene.frame_set(frame)
    assert c.particle_count == count and len(entry['data']) == count
    assert np.allclose(entry['data'][:, 3], rows[:count, 3]*1.75)
check('GPU sequence accepts varying particle counts and applies multiplier each frame', True)
c.display_method = 'NATIVE'
native = entry['renderer']
for frame, count in zip(range(1, 4), (1, 3, 2)):
    scene.frame_set(frame)
    assert entry['renderer'] is native and len(native.ob.data.points) == count
check('Native resizes its existing buffer for variable particle counts', True)
c.colour_scheme = 'plasma'
rgba = np.empty(len(native.ob.data.points)*4, 'f4')
native.ob.data.attributes['color'].data.foreach_get('color', rgba)
check('Scheme changes update native particle colours', np.allclose(rgba.reshape(-1, 4)[:, :3], entry['data'][:, 4:7]))
c.size_multiplier = 3
radii = np.empty(len(native.ob.data.points), 'f4')
native.ob.data.attributes['radius'].data.foreach_get('value', radii)
check('Multiplier changes update native radii', np.allclose(radii, rows[:2, 3]*3))
project = OUT/'Project'/'refinements.blend'
project.parent.mkdir(exist_ok=True)
check('Save refined settings with maintained helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
c = particles.active(scene)
check('Scheme and multiplier survive reopen', c.colour_scheme == 'plasma' and c.size_multiplier == 3 and c.loaded)
check('Reopened native radii use saved multiplier', np.allclose(rt.entries[rt.key(c)]['data'][:, 3], rows[:2, 3]*3))
# No saved multiplier property means unity, preserving older Stage 20 projects.
del c['size_multiplier']
check('Earlier projects without multiplier retain unit column scaling', c.size_multiplier == 1)
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 20 refinements: {len(checks)} checks passed', flush=True)
