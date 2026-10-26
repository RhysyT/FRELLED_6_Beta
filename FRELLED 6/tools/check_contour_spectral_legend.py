"""Adaptive whole-cube spectral bar for contour maps."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/flux-contours')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

import viewer
from viewer import flux_contours, map_legend, regions

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


def select(*owners):
    for ob in bpy.context.selected_objects:
        ob.select_set(False)
    for owner in owners:
        owner.select_set(True)
    bpy.context.view_layer.objects.active = owners[0]


def current_source():
    bars = map_legend.collections(scene)
    return map_legend.source(scene, bars[0]) if len(bars) == 1 else None


cube = np.broadcast_to(np.arange(10, dtype=float), (8, 10, 10)).copy()
path = OUT/'spectral-legend.fits'
fits.writeto(path, cube, overwrite=True)
scene.frelled_analysis.filepath = str(path)
p = scene.frelled_mapping.flux_contours
p.scaling = 'NORMALISED'; p.minimum = .2; p.maximum = .8; p.step = .2
p.palette = 'jet'; p.colour_by = 'SPECTRAL'; p.colour_range = 'GLOBAL'

a = regions.create(bpy.context, 'Contour_001', 'CUBOID', (5, 1.5, 5), np.diag((4, 3, 4)))
select(a)
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
check('one_region_no_bar', not map_legend.collections(scene))

b = regions.create(bpy.context, 'Contour_002', 'CUBOID', (5, 4.5, 5), np.diag((4, 3, 4)))
select(b)
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
check('sequential_two_regions_one_bar', len(map_legend.collections(scene)) == 1)
bar = map_legend.collections(scene)[0]
check('bar_visible', map_legend.visible(scene, bar))
bar_ob = next(ob for ob in bar.objects if ob.get('frelled_legend_part') == 'bar')
check('whole_cube_sky_height', abs(bar_ob.scale.z-10) < 1e-6 and abs(bar_ob.location.z) < 1e-6)
check('spectral_title', bar.get('frelled_legend_title', '').startswith('Spectral position:'))
select(b)
check('ui_visibility_hides_second_region',
      bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',
                                          product_key='FLUX_CONTOURS') == {'FINISHED'})
check('toggle_to_one_visible_region_removes_existing_bar',
      not map_legend.collections(scene))
check('ui_visibility_restores_second_region',
      bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',
                                          product_key='FLUX_CONTOURS') == {'FINISHED'})
check('toggle_second_region_back_restores_bar',
      len(map_legend.collections(scene)) == 1 and
      map_legend.visible(scene, map_legend.collections(scene)[0]))
select(a, b)
p.contour_colour_by = 'LEVEL'
check('level_mode_restores_two_bars', len(map_legend.collections(scene)) == 2 and
      all(not coll.get('frelled_legend_title') for coll in map_legend.collections(scene)))
p.contour_colour_by = 'SPECTRAL'
check('spectral_mode_restores_one_bar', len(map_legend.collections(scene)) == 1)

whole = regions.create(bpy.context, 'WholeCube_001', 'WHOLE_CUBE',
                       (5, 4, 5), np.diag((10, 8, 10)))
select(whole)
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
check('whole_cube_global_deduplicated', len(map_legend.collections(scene)) == 1 and
      current_source().get('frelled_mapping_region') == whole)

p.colour_range = 'LOCAL'
check('whole_cube_different_range_preferred', current_source().get('frelled_mapping_region') == whole)
select(a, b)
map_legend.update(scene)
check('selected_identical_preferred', current_source().get('frelled_mapping_region') in (a, b))
select(a, whole)
map_legend.update(scene)
check('mixed_selection_whole_cube_preferred', current_source().get('frelled_mapping_region') == whole)

# Hide WholeCube and switch B to Local. Global A wins a mixed-range choice.
select(whole)
flux_contours.action(bpy.context, 'VISIBILITY', 'FLUX_CONTOURS')
select(b)
p.colour_range = 'LOCAL'
check('global_preferred_over_local', current_source().get('frelled_mapping_region') == a)

# A and B use distinct Selected ranges. Selecting two identical maps in a new
# shared generation should replace the otherwise arbitrary mixed-range choice.
c = regions.create(bpy.context, 'Contour_003', 'CUBOID', (5, 1.5, 5), np.diag((4, 3, 4)))
d = regions.create(bpy.context, 'Contour_004', 'CUBOID', (5, 4.5, 5), np.diag((4, 3, 4)))
select(c, d)
p.colour_range = 'SELECTED'
flux_contours.generate(bpy.context, 'FLUX_CONTOURS')
check('simultaneous_generation_one_bar', len(map_legend.collections(scene)) == 1)
check('selected_matching_pair_preferred', current_source().get('frelled_mapping_region') in (c, d))
select(a, b, c)
map_legend.update(scene)
check('mixed_selection_global_preferred', current_source().get('frelled_mapping_region') == a)
blend = OUT/'spectral-legend.blend'
check_save(filepath=str(blend))
bpy.ops.wm.open_mainfile(filepath=str(blend))
scene = bpy.context.scene
a, b, c, d, whole = (scene.objects[name] for name in
                     ('Contour_001', 'Contour_002', 'Contour_003', 'Contour_004', 'WholeCube_001'))
map_legend.update(scene)
check('reopen_one_shared_bar', len(map_legend.collections(scene)) == 1 and
      current_source().get('frelled_mapping_region') == a)
select(b, c, d)
flux_contours.action(bpy.context, 'VISIBILITY', 'FLUX_CONTOURS')
check('reopened_bar_removed_when_only_one_region_visible',
      not map_legend.collections(scene))
flux_contours.action(bpy.context, 'VISIBILITY', 'FLUX_CONTOURS')
check('reopened_bar_restored_with_multiple_visible_regions',
      len(map_legend.collections(scene)) == 1)

# Removing all but one visible spectral region removes its shared bar.
for owner in (b, c, d):
    select(owner)
    flux_contours.action(bpy.context, 'DELETE', 'FLUX_CONTOURS')
check('last_region_bar_removed', not map_legend.collections(scene))

(OUT/'spectral-legend-checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('CONTOUR SPECTRAL LEGEND:', len(report), 'checks passed')
