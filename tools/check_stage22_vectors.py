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
from viewer import particles, particle_runtime as pr, particle_render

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
bpy.context.view_layer.update()
evaluated = ma.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
check('Snapshot retains original data but evaluates to no native tail points',
      len(ma.data.vertices) == 4 and len(evaluated.vertices) == 0)
ma.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
# Earlier Stage 22 projects acquire the suppression modifier on restoration.
ma.modifiers.clear()
rt.restore(None)
check('Restoration upgrades existing vector snapshots without regeneration',
      any(m.type == 'NODES' for m in ma.modifiers) and len(ma.data.vertices) == 4)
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
check('Deleting final map removes the shared native-suppression node group',
      not any(g.get('frelled_vector_snapshot_display') for g in bpy.data.node_groups))

# Animated vector overlays use the existing particle source and timeline.
frames = np.array([[[1, 2, 3, 2, -1, 3], [4, 5, 6, -3, 2, 1]],
                   [[2, 3, 4, 1, 2, -3], [5, 6, 7, 0, 0, 0]],
                   [[3, 4, 5, -2, -3, -1], [6, 7, 8, 3, 1, 2]]], dtype=float)
path = OUT/'moving-vectors.txt'
np.savetxt(path, frames.reshape(-1, 6), header='NPARTICLES=2\nx y z dx dy dz')
bpy.ops.frelled.particle_add()
c = particles.active(scene)
c.name = 'Moving vectors'
check('Displacement table loads before enabling vectors without treating dx as radius',
      bpy.ops.frelled.particle_source(filepath=str(path)) == {'FINISHED'} and c.loaded and c.size_source == 'CUSTOM' and not c.status)
c.vector_enabled = True
check('Vector-enabled source loads particles and arrows from one table',
      c.loaded and not c.vector_status and pr.entries[pr.key(c)]['vector_renderer'] is not None)
entry = pr.entries[pr.key(c)]
shared = entry['source']
check('Vector files default to fixed particle size rather than using dx', c.size_source == 'CUSTOM')
check('Single table uses existing metadata and playback range',
      (c.start_frame, c.end_frame, scene.frame_start, scene.frame_end) == (1, 3, 1, 3))
for frame in (1, 2, 3):
    scene.frame_set(frame)
    reference = frames[frame-1][:, [0, 2, 1, 3, 5, 4]]
    check(f'Particle anchors and signed vectors follow frame {frame}',
          np.array_equal(entry['vector_data'], reference) and np.array_equal(entry['data'][:, :3], reference[:, :3]))
c.vector_settings.length = 2
c.vector_settings.thickness = 3
c.vector_settings.arrow_size = 0
check('Vector appearance controls retain the shared source and current frame',
      entry['source'] is shared and np.array_equal(entry['vector_data'], reference))
scene.frelled.spectral_stretch = 4
reference[:, [1, 4]] *= 4
check('Component vectors and particles share spectral stretch', np.array_equal(entry['vector_data'], reference) and
      np.array_equal(entry['data'][:, :3], reference[:, :3]))
scene.frelled.spectral_stretch = 0
check('Component vector anchors and displacements collapse with zero stretch', np.all(entry['vector_data'][:, [1, 4]] == 0))
scene.frelled.spectral_stretch = 1
check('Component vectors recover from zero stretch', np.array_equal(entry['vector_data'], frames[2][:, [0, 2, 1, 3, 5, 4]]))
c.visible = False
check('Visibility releases both particle and vector renderers', entry['renderer'] is None and entry['vector_renderer'] is None)
scene.frame_set(1)
c.visible = True
check('Showing component restores both displays at the current frame', entry['renderer'] is not None and
      entry['vector_renderer'] is not None and np.array_equal(entry['vector_data'], frames[0][:, [0, 2, 1, 3, 5, 4]]))
particle = entry['renderer']
c.vector_enabled = False
check('Vector toggle removes only arrows and retains particles and source', entry['renderer'] is particle and
      entry['vector_renderer'] is None and entry['source'] is shared)
c.vector_enabled = True
c.display_method = 'NATIVE'
check('Vectors coexist with native N-body particles', isinstance(entry['renderer'], particle_render.NativeRenderer) and entry['vector_renderer'] is not None)
c.mode = 'SPH'
check('Vectors coexist with SPH without a native particle buffer', isinstance(entry['renderer'], particle_render.QuadRenderer) and
      entry['renderer'].soft and entry['vector_renderer'] is not None and not any(ob.get('frelled_nbody_runtime') for ob in bpy.data.objects))
c.filepath = str(fits_path)
entry = pr.entries[pr.key(c)]
check('FITS component vectors read all rows without a region restriction', c.loaded and c.particle_count == len(rows) and
      np.allclose(entry['vector_data'], rows[:, [0, 2, 1, 3, 5, 4]]))

for frame, data in ((1, frames[0]), (3, frames[2][:1])):
    np.savetxt(OUT/f'flow_{frame:03}.csv', data, delimiter=',', header='x y z dx dy dz')
c.animation_source = 'SEQUENCE'
c.filepath = str(OUT/'flow_001.csv')
entry = pr.entries[pr.key(c)]
scene.frame_set(2)
check('Missing sequence frames hold matching particles and vectors', 'Missing' in c.status and
      np.array_equal(entry['vector_data'], frames[0][:, [0, 2, 1, 3, 5, 4]]))
scene.frame_set(3)
check('Sequence vectors support a changing number of rows', c.particle_count == 1 and len(entry['vector_data']) == 1)

bpy.ops.frelled.particle_add()
d = particles.active(scene)
d.name = 'Plain particles'
short = OUT/'positions.txt'
np.savetxt(short, [[10, 20, 30]])
d.filepath = str(short)
d.vector_enabled = True
plain = pr.entries[pr.key(d)]
check('Three-column source refuses vector display while keeping valid particles',
      d.loaded and bool(d.vector_status) and plain['vector_renderer'] is None and plain['renderer'] is not None)
d.vector_enabled = False
check('Turning vectors off clears the format warning', not d.vector_status)
radius_source = OUT/'positions-radius.txt'
np.savetxt(radius_source, [[10, 20, 30, 2]])
d.filepath = str(radius_source)
d.size_source = 'COLUMN_4'
d.vector_enabled = True
check('An ineligible four-column source keeps its particle radius and reports a vector warning',
      d.loaded and bool(d.vector_status) and d.size_source == 'COLUMN_4' and pr.entries[pr.key(d)]['data'][0, 3] == 2)
d.vector_enabled = False
check('Separate components retain independent vector settings', c.vector_settings.length == 2 and d.vector_settings.length == 1)
scene.frame_set(3)
project = OUT/'Animated project'
project.mkdir(exist_ok=True)
check('Animated component settings save with the maintained helper', saving.save_project(str(project/'vectors.blend')) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project/'vectors.blend'), use_scripts=False)
scene = bpy.context.scene
c, d = scene.frelled_particles.components
check('Reopen retains vector enable state, appearance and current variable-count frame',
      c.vector_enabled and c.vector_settings.length == 2 and c.vector_settings.arrow_size == 0 and
      pr.entries[pr.key(c)]['vector_renderer'] is not None and c.particle_count == 1 and scene.frame_current == 3 and
      not d.vector_enabled and pr.entries[pr.key(d)]['vector_renderer'] is None)
scene.frelled_particles.index = 0
bpy.ops.frelled.particle_remove()
check('Component deletion releases its vectors and preserves other component', len(pr.entries) == 1 and particles.active(scene).name == 'Plain particles')
viewer.unregister()
check('Unregister cleans particle and vector resources', not pr.entries and pr.handle is None)
check('Unregister removes GPU handler and callbacks', rt.handle is None and all(callback not in handlers for handlers, callback in rt.handlers()))
viewer.register()
viewer.unregister()
check('Repeated registration and cleanup succeeds', not rt.entries)
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 22 vectors: {len(checks)} checks passed', flush=True)
