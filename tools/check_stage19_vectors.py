"""Focused region-vector GUI persistence, dispatch and selection checks."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage19 vectors')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import mapping, regions, region_vectors, saving, particles, vector_runtime

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

def select(*objects):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1] if objects else None

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled.spectral_stretch = 1
items = [item for item in mapping.PRODUCT_ITEMS if item]
check('Vectors grouped after Axes and Flux voxel map with stable existing IDs',
      [(item[0], item[3]) for item in items[-3:]] == [('AXES', 10), ('VOXELS', 11), ('VECTORS', 12)])
select()
check('No selected region disables source browser', not bpy.ops.frelled.vector_source.poll())
a = regions.create(bpy.context, 'Vector_001', 'CUBOID', (0, 0, 0), np.diag([10., 10., 10.]))
b = regions.create(bpy.context, 'Vector_002', 'CUBOID', (15, 0, 0), np.diag([10., 10., 10.]))
select(a)
scene.frelled_mapping.product = 'VECTORS'
check('Default size multipliers are unity', (a.frelled_vectors.length, a.frelled_vectors.thickness, a.frelled_vectors.arrow_size) == (1, 1, 1))
a.frelled_vectors.length = 2.5
a.frelled_vectors.thickness = 1.5
a.frelled_vectors.arrow_size = 0
a.frelled_vectors.line_colour = (.1, .3, .8)
a.frelled_vectors.arrow_colour = (.8, .3, .1)
source = str(OUT/'not-read.fits')
check('File choice only records a path', bpy.ops.frelled.vector_source(filepath=source) == {'FINISHED'} and
      a.frelled_vectors.filepath == source and not Path(source).exists())
check('Second region retains independent defaults', b.frelled_vectors.length == 1 and b.frelled_vectors.filepath == '')
select(a, b)
check('Multiple selection edits active region', region_vectors.owner(bpy.context) == b)
check('Browser keeps its original region if selection changes',
      bpy.ops.frelled.vector_source(filepath=source, target_uid=str(a.session_uid)) == {'FINISHED'} and
      a.frelled_vectors.filepath == source and b.frelled_vectors.filepath == '')
bpy.context.view_layer.objects.active = None
check('Ambiguous selection cannot choose a source', region_vectors.owner(bpy.context) is None)
select(a)
names = set(bpy.data.objects)
folder = scene.frelled_project.directory
try:
    vector_runtime.generate(bpy.context)
    raise AssertionError('Missing vector file accepted')
except OSError:
    pass
check('Generate rejects a missing source without creating maps or project output',
      set(bpy.data.objects) == names and scene.frelled_project.directory == folder)
for action in ('SELECT', 'DELETE'):
    check(action+' handles an empty region without changing its settings',
          bpy.ops.frelled.mapping_placeholder(action=action) == {'FINISHED'} and region_vectors.owner(bpy.context) == a)
for key in ('AXES', 'VOXELS', 'FLUX_CONTOURS'):
    scene.frelled_mapping.product = key
    check(key+' retains its existing settings type', isinstance(mapping.current(scene), mapping.FRELLED_MappingProductSettings))
scene.frelled_mapping.product = 'VECTORS'
project = OUT/'Project'/'vector-gui.blend'
project.parent.mkdir(exist_ok=True)
check('Save uses maintained helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
a, b = bpy.data.objects['Vector_001'], bpy.data.objects['Vector_002']
check('Per-region vectors survive reopen', a.frelled_vectors.filepath == source and a.frelled_vectors.length == 2.5 and
      a.frelled_vectors.thickness == 1.5 and a.frelled_vectors.arrow_size == 0 and b.frelled_vectors.length == 1)
check('Separate line and head colours survive reopen',
      np.allclose(a.frelled_vectors.line_colour, (.1, .3, .8)) and np.allclose(a.frelled_vectors.arrow_colour, (.8, .3, .1)))
check('Particle and vector browsers include FITS tables', all('*.fits' in cls.__annotations__['filter_glob'].keywords['default']
      for cls in (particles.FRELLED_OT_particle_source, region_vectors.FRELLED_OT_vector_source)))
viewer.unregister()
check('Unregister removes vector property API', not hasattr(bpy.types.Object, 'frelled_vectors'))
viewer.register()
check('Re-register restores vector settings', a.frelled_vectors.filepath == source)
select(b)
regions.remove(a)
check('Deleting a region leaves the other vector settings intact', b.frelled_vectors.length == 1)
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 19 vectors: {len(checks)} checks passed', flush=True)
