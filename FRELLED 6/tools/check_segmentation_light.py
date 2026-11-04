"""Bounded segmentation science, UI operator, and lifecycle checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/segmentation')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import axes, coordinates, mapping, region_axes, regions, segmentation
from viewer import segmentation_science as science

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
report = {}


def check(name, value):
    assert value, name
    report[name] = True


def fails(name, fn):
    try:
        fn()
    except ValueError:
        report[name] = True
    else:
        raise AssertionError(name)


cube = np.zeros((5, 7, 9), dtype=np.float32)
cube[1:4, 2:5, 2:5] = 7
cube[2, 3, 7] = 101
cube[0, 0, 0] = -4
cube[4, 6, 8] = np.nan
cube[4, 5, 8] = np.inf
path = OUT / 'small_mask.fits'
fits.writeto(path, cube, overwrite=True)
scene.frelled_analysis.filepath = str(path)
scene.frelled_analysis.convention = 'PIXELS'
axes.commit(scene, coordinates.build_model(str(path), convention='PIXELS'))
whole = [[0, 0, 0], [9, 7, 5]]
counts, shape = science.preview(path, [whole, [[2, 2, 1], [5, 5, 4]]])
check('preview_noncontiguous', counts == [3, 1] and shape == [5, 7, 9])
result = science.extract(path, whole, mapping.check_mesh_budget)
check('unique_ids', [item[0] for item in result['surfaces']] == [-4, 7, 101])
check('closed_single_voxel', all(len(faces) > 0 for _, _, faces in result['surfaces']))
check('finite_geometry', all(np.isfinite(vertices).all() for _, vertices, _ in result['surfaces']))
clipped = science.extract(path, [[2, 2, 1], [5, 5, 4]], mapping.check_mesh_budget)
check('region_clip', [item[0] for item in clipped['surfaces']] == [7])
fails('empty_region', lambda: science.extract(path, [[5, 0, 0], [6, 1, 1]], mapping.check_mesh_budget))

owner = regions.create(bpy.context, 'MaskRegion_001', 'CUBOID', (4.5, 3.5, 2.5), np.diag((9, 7, 5)))
scene.frelled_mapping.product = 'SEGMENTATION'
props = scene.frelled_mapping.segmentation
props.filepath = str(path)
check('fresh_opacity', props.seg_opacity == 1.)
check('functional_tooltips', all('PLACEHOLDER' not in props.bl_rna.properties['seg_'+field].description
                                 for field in ('palette', 'colour', 'display', 'opacity')))
check('generate_operator', bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'})
obs = segmentation.objects(scene)
check('named_objects', sorted(ob.name for ob in obs) == sorted('MaskRegion_001 Segment '+n for n in ('-4', '7', '101')))
check('owner_tags', all(ob.get('frelled_mapping_region') == owner for ob in obs))
check('different_materials', len({ob.data.materials[0].as_pointer() for ob in obs}) == 3)
check('no_colour_bar', not any(o.get('frelled_legend_part') for o in scene.objects))
props.seg_display = 'TRANSPARENT'
check('edge_material', all(ob.data.materials[0].surface_render_method == 'BLENDED' and
      ob.data.materials[0].node_tree.nodes['Surface'].inputs['Alpha'].is_linked for ob in obs))
props.seg_palette = 'SINGLE'
props.seg_colour = (.2, .4, .6)
check('live_colour', all(np.allclose(ob.data.materials[0].diffuse_color[:3], (.2, .4, .6)) for ob in obs))
scene.frelled.spectral_stretch = 2
check('live_stretch', all(ob.scale.y == 2 for ob in obs))
segmentation.action(bpy.context, 'VISIBILITY')
check('hide_all', all(ob.hide_get() for ob in obs))
segmentation.action(bpy.context, 'VISIBILITY')
check('show_all', all(not ob.hide_get() for ob in obs))
old = bpy.context.scene.frelled_safety.segmentation_objects
bpy.context.scene.frelled_safety.segmentation_objects = 1
fails('limit_requires_confirmation', lambda: segmentation.generate(bpy.context))
bpy.context.scene.frelled_safety.segmentation_objects = old
check('limit_preserves_existing', len(segmentation.objects(scene)) == 3)
old_budget = bpy.context.scene.frelled_safety.mesh_vertices
bpy.context.scene.frelled_safety.mesh_vertices = 10
fails('vertex_budget', lambda: segmentation.generate(bpy.context))
bpy.context.scene.frelled_safety.mesh_vertices = old_budget
check('rollback', len(segmentation.objects(scene)) == 3)

check_save(filepath=str(OUT / 'segmentation.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'segmentation.blend'))
scene = bpy.context.scene
segmentation.update(scene)
check('reopen', len(segmentation.objects(scene)) == 3)
viewer.unregister(); viewer.register()
check('reregister', len(segmentation.objects(scene)) == 3)
owner = regions.regions(scene)[0]
owner.select_set(True)
bpy.context.view_layer.objects.active = owner
check('select_operator', bpy.ops.frelled.mapping_placeholder(action='SELECT') == {'FINISHED'} and
      all(ob.select_get() for ob in segmentation.objects(scene)))
check('delete_operator', bpy.ops.frelled.mapping_placeholder(action='DELETE') == {'FINISHED'})
check('product_delete', not segmentation.objects(scene))
segmentation.generate(bpy.context)
regions.remove(owner)
check('parent_delete', not segmentation.objects(scene))
check('material_cleanup', not any(mat.get('frelled_segmentation_id') for mat in bpy.data.materials))

shared_a = regions.create(bpy.context, 'SharedA_001', 'CUBOID', (3.5, 2 * scene.frelled.spectral_stretch, 3.5),
                          np.diag((3, 3 * scene.frelled.spectral_stretch, 3)))
shared_b = regions.create(bpy.context, 'SharedB_001', 'CUBOID', (3.5, 2 * scene.frelled.spectral_stretch, 3.5),
                          np.diag((3, 3 * scene.frelled.spectral_stretch, 3)))
shared_a.select_set(True)
bpy.context.view_layer.objects.active = shared_a
segmentation.generate(bpy.context)
shared_objects = segmentation.objects(scene)
check('same_id_shared_material', len(shared_objects) == 2 and
      shared_objects[0].data.materials[0].as_pointer() == shared_objects[1].data.materials[0].as_pointer())
regions.remove(shared_a)
check('shared_material_retained', len(segmentation.objects(scene)) == 1 and
      any(mat.get('frelled_segmentation_id') == '7' for mat in bpy.data.materials))
regions.remove(shared_b)
check('shared_material_removed', not any(mat.get('frelled_segmentation_id') for mat in bpy.data.materials))

# The supplied SoFiA mask is inspected within a small, known spatial window.
real = check_input('AGESM33_Smaller_SoFiaMask.fits')
window = [[60, 60, 39], [120, 100, 47]]
counts, shape = science.preview(real, [window])
data = fits.getdata(real, memmap=True)[39:47, 60:100, 60:120]
expected = np.unique(data[np.isfinite(data) & (data != 0)])
check('m33_window_ids', counts == [len(expected)] and shape == [47, 196, 228])
real_result = science.extract(real, window, mapping.check_mesh_budget)
check('m33_extraction_ids', [item[0] for item in real_result['surfaces']] == expected.tolist())
check('m33_bounded_vertices', real_result['vertices'] < bpy.context.scene.frelled_safety.mesh_vertices)
scene.frelled_analysis.filepath = str(real)
axes.commit(scene, coordinates.build_model(str(real), convention='PIXELS'))
real_owner = regions.create(bpy.context, 'M33MaskRegion_001', 'CUBOID',
                            (90, 43 * scene.frelled.spectral_stretch, 80),
                            np.diag((60, 8 * scene.frelled.spectral_stretch, 40)))
props = scene.frelled_mapping.segmentation
props.filepath = str(real)
check('m33_operator', bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'})
real_objects = segmentation.objects(scene)
check('m33_object_ids', sorted(ob['frelled_segmentation_id'] for ob in real_objects) ==
      sorted(str(int(value)) for value in expected))
check('m33_owner', all(ob.get('frelled_mapping_region') == real_owner for ob in real_objects))
regions.remove(real_owner)

(OUT / 'checks.json').write_text(json.dumps(report, indent=2))
print('SEGMENTATION_CHECKS', len(report))
