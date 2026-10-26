"""Vector table, region filtering, ownership, persistence and cleanup checks."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from astropy.io import fits
from mathutils import Matrix

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage22 vectors')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import vector_io, vector_runtime as rt, regions, region_figures, mapping, saving

checks = []
def check(label, value):
    assert value, label
    checks.append(label)

def select(*objects):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[-1] if objects else None

def rejected(path, label):
    try:
        vector_io.read_table(path)
    except ValueError:
        check(label, True)
    else:
        raise AssertionError(label)

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled.spectral_stretch = 1
project = OUT/'Project'
project.mkdir(exist_ok=True)
scene.frelled_project.directory = str(project)
rows = np.array([[0, 0, 0, 1, 2, 3], [5, 0, 0, -2, 0, 0],
                 [5.01, 0, 0, -20, 0, 0], [0, 0, 0, 0, 0, 0],
                 [20, 0, 0, 0, -3, 0], [3, 3, 3, 1, -2, -3], [24, 4, 4, 1, 1, 1]])
source = OUT/'vectors.txt'
np.savetxt(source, rows, header='x y z dx dy dz')
for suffix, delimiter in (('csv', ','), ('tsv', '\t'), ('dat', ' '), ('asc', ' ')):
    path = OUT/('vectors.'+suffix)
    np.savetxt(path, rows, delimiter=delimiter, header='x y z dx dy dz')
    check(suffix+' reader preserves values and directions', np.array_equal(vector_io.read_table(path), rows))
table = fits.BinTableHDU.from_columns([fits.Column(name=name, format='D', array=rows[:, i])
                                     for i, name in enumerate(('x', 'y', 'z', 'dx', 'dy', 'dz'))])
fits_path = OUT/'vectors.fits'
fits.HDUList([fits.PrimaryHDU(np.ones((2, 2))), table]).writeto(fits_path, overwrite=True)
check('FITS reads first table rather than primary image', np.array_equal(vector_io.read_table(fits_path), rows))
ascii_table = fits.TableHDU.from_columns([fits.Column(name=name, format='D25.17', array=rows[:, i])
                                        for i, name in enumerate(('x', 'y', 'z', 'dx', 'dy', 'dz'))])
ascii_table.writeto(OUT/'ascii.fits', overwrite=True)
check('FITS ASCII table preserves all six numeric columns', np.allclose(vector_io.read_table(OUT/'ascii.fits'), rows))
null_table = fits.BinTableHDU.from_columns([fits.Column(name=name, format='J', null=-999, array=[-999 if i == 0 else 1])
                                         for i, name in enumerate(('x', 'y', 'z', 'dx', 'dy', 'dz'))])
null_table.writeto(OUT/'null.fits', overwrite=True)
rejected(OUT/'null.fits', 'FITS integer nulls rejected')
fits.PrimaryHDU(np.ones((2, 2, 2))).writeto(OUT/'image.fits', overwrite=True)
rejected(OUT/'image.fits', 'FITS image-only sources rejected')
for text, label in (('', 'empty'), ('1 2 3', 'short'), ('1 2 3 4 five 6', 'malformed'),
                    ('1 2 3 4 nan 6', 'NaN'), ('1 2 3 4 inf 6', 'infinite'),
                    ('1 2 3 4 1e100 6', 'overflow')):
    path = OUT/(label+'.txt')
    path.write_text(text)
    rejected(path, label+' vector rows rejected')
a = regions.create(bpy.context, 'Vector_001', 'CUBOID', (0, 0, 0), np.diag([10., 10., 10.]))
b = regions.create(bpy.context, 'Vector_002', 'SPHERE', (20, 0, 0), np.diag([10., 10., 10.]))
for owner in (a, b):
    owner.frelled_vectors.filepath = str(source)
a.frelled_vectors.length = 2
b.frelled_vectors.length = .5
a.frelled_vectors.line_colour = (1, 0, 0)
a.frelled_vectors.arrow_colour = (0, 1, 0)
scene.frelled_mapping.product = 'VECTORS'
select(a, b)
check('Generate dispatch loads independent regional snapshots',
      bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'} and len(rt.objects(scene)) == 2)
ma = next(ob for ob in rt.objects(scene) if ob.get('frelled_mapping_region') == a)
mb = next(ob for ob in rt.objects(scene) if ob.get('frelled_mapping_region') == b)
expected = rows[[0, 1, 3, 5]]
check('Anchor inclusion includes boundary and excludes outside crossing arrows', len(ma.data.vertices) == 4)
check('Sphere excludes bounding-box corners and contains its own anchor', len(mb.data.vertices) == 1)
check('XYZ and signed directional components permuted identically',
      np.array_equal(rt.packed(scene, ma), expected[:, [0, 2, 1, 3, 5, 4]]))
check('Settings belong to separate region owners', a.frelled_vectors.length == 2 and b.frelled_vectors.length == .5)
groups = mapping.visibility_products(bpy.context)
check('GPU map proxies participate in map visibility discovery', any(key == 'VECTORS' and len(obs) == 2 for key, _, obs in groups))
history = json.loads((project/'Regions'/'Vector_001_maps.json').read_text())
check('History records actual owner settings and selected count',
      history['history'][-1]['parameters']['map']['length'] == 2 and history['history'][-1]['parameters']['map']['vectors'] == 4)
select(a)
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY', product_key='VECTORS')
check('Vector visibility affects only selected region', ma.hide_get() and not mb.hide_get())
bpy.ops.frelled.mapping_placeholder(action='SELECT')
check('Select reveals and selects the generated map object', ma.select_get() and not ma.hide_get())
region_figures.action(bpy.context, 'HIDE')
check('Region figure hiding includes GPU vectors', ma.hide_get())
region_figures.action(bpy.context, 'REVEAL')
check('Figure reveal restores vector map visibility', not ma.hide_get())
scene.frelled.spectral_stretch = 3
packed = rt.packed(scene, ma)
reference = expected[:, [0, 2, 1, 3, 5, 4]].copy()
reference[:, [1, 4]] *= 3
check('Spectral stretch applies to anchors and displacements', np.array_equal(packed, reference))
scene.frelled.spectral_stretch = 0
check('Zero spectral stretch collapses anchors and directions', np.all(rt.packed(scene, ma)[:, [1, 4]] == 0))
scene.frelled.spectral_stretch = 1
check('Restoring stretch retains the full vector snapshot', np.array_equal(rt.packed(scene, ma), expected[:, [0, 2, 1, 3, 5, 4]]))
old = set(rt.objects(scene))
select(a, b)
b.frelled_vectors.filepath = str(OUT/'malformed.txt')
try:
    rt.generate(bpy.context)
except ValueError:
    pass
else:
    raise AssertionError('Malformed regeneration accepted')
check('Failed multi-region regeneration preserves both previous maps', set(rt.objects(scene)) == old)
b.frelled_vectors.filepath = str(source)
select(a)
rt.generate(bpy.context)
check('Repeated generation replaces one map without touching another region', len(rt.objects(scene)) == 2 and mb in rt.objects(scene))
ma = next(ob for ob in rt.objects(scene) if ob.get('frelled_mapping_region') == a)
# Rotated region: points outside its axis-aligned box are never admitted by bounds alone.
a.matrix_world = Matrix.Rotation(np.pi/4, 4, 'Z')
select(a)
rt.generate(bpy.context)
check('Rotated region uses primitive membership rather than its bounding box',
      len(next(ob for ob in rt.objects(scene) if ob.get('frelled_mapping_region') == a).data.vertices) == 5)
path = project/'vectors.blend'
check('Project saves through maintained helper', saving.save_project(str(path)) == {'FINISHED'})
source.rename(OUT/'source-moved.txt')
bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
scene = bpy.context.scene
a, b = bpy.data.objects['Vector_001'], bpy.data.objects['Vector_002']
check('Snapshots reopen without the original source file', len(rt.objects(scene)) == 2 and
      sum(len(ob.data.vertices) for ob in rt.objects(scene)) == 6)
check('Separate shaft/head colours survive reopen', np.allclose(a.frelled_vectors.line_colour, (1, 0, 0)) and
      np.allclose(a.frelled_vectors.arrow_colour, (0, 1, 0)))
select(a)
bpy.ops.frelled.mapping_placeholder(action='DELETE')
check('Delete removes just the selected map', len(rt.objects(scene)) == 1)
regions.remove(b)
check('Region deletion removes its vector mesh and map', not rt.objects(scene) and not rt.entries)
viewer.unregister()
check('Unregister removes GPU handler and callbacks', rt.handle is None and all(callback not in handlers for handlers, callback in rt.handlers()))
viewer.register()
viewer.unregister()
check('Repeated registration and cleanup succeeds', not rt.entries)
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 22 vectors: {len(checks)} checks passed', flush=True)
