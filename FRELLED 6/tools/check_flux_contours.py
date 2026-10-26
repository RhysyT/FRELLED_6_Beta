"""Bounded scientific and Blender checks for integrated and peak contours."""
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
from viewer import (flux_contour_science as science, flux_contours, map_legend,
                    mapping, maps, palettes, regions)

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


def fails(name, function):
    try:
        function()
    except ValueError:
        report[name] = True
    else:
        raise AssertionError(name)


check('jet_geometric_defaults', all(getattr(scene.frelled_mapping, key).palette == 'jet'
                                    for key in ('flux_contours', 'peak_contours',
                                                'renzogram', 'isosurfaces')))
check('jet_image_defaults', all(getattr(scene.frelled_mapping, key).image_palette == 'jet'
                                for key in ('flux', 'peak', 'moment1', 'moment2', 'survey')))
scene.frelled_mapping.peak_contours.palette = 'GREY'
check('explicit_grey_preserved', scene.frelled_mapping.peak_contours.palette == 'GREY')


cube = np.broadcast_to(np.arange(8, dtype=float), (4, 7, 8)).copy()
header = fits.Header({'BUNIT': 'Jy/beam', 'CTYPE3': 'VRAD', 'CUNIT3': 'm/s',
                      'CRPIX3': 1., 'CRVAL3': 1000., 'CDELT3': 2000.})
path = OUT/'ramp.fits'
fits.writeto(path, cube, header=header, overwrite=True)
box = [[0, 0, 0], [8, 7, 4]]
props = scene.frelled_mapping.flux_contours
props.scaling = 'ACTUAL'; props.minimum = 8.; props.maximum = 48.; props.step = 8.
props.palette = 'jet'; props.colour_by = 'LEVEL'
result = science.extract(path, box, 'FLUX_CONTOURS', props, mapping.check_mesh_budget,
                         '1420.40575 MHz', 'DEFAULT')
check('integrated_values', result['minimum'] == 0 and result['maximum'] == 56)
check('integrated_levels', [level for level, paths in result['contours']] == [8, 16, 24, 32, 40, 48])
check('integrated_positions', all(np.allclose(xy[:, 0], level/8+.5)
                                  for level, paths in result['contours']
                                  for xy, closed in paths))
props.scaling = 'NORMALISED'; props.minimum = .25; props.maximum = .75; props.step = .25
normal = science.extract(path, box, 'FLUX_CONTOURS', props, mapping.check_mesh_budget,
                         '1420.40575 MHz', 'DEFAULT')
check('normalised_levels', np.allclose([level for level, paths in normal['contours']], [14, 28, 42]))
props.scaling = 'ACTUAL'; props.minimum = 1.; props.maximum = 6.; props.step = 1.
peak = science.extract(path, box, 'PEAK_CONTOURS', props, mapping.check_mesh_budget,
                       '1420.40575 MHz', 'DEFAULT')
check('peak_values', peak['minimum'] == 0 and peak['maximum'] == 7)
check('peak_positions', all(np.allclose(xy[:, 0], level+.5)
                            for level, paths in peak['contours'] for xy, closed in paths))
fails('no_crossing', lambda: science.extract(path, box, 'PEAK_CONTOURS',
                                             type('P', (), dict(minimum=100., maximum=100.,
                                                                scaling='ACTUAL', spacing='ADD',
                                                                step=1., factor=2.))(),
                                             mapping.check_mesh_budget,
                                             '1420.40575 MHz', 'DEFAULT'))
check('bar_order', map_legend.ORDER == ('FLUX', 'PEAK', 'MOMENT1', 'MOMENT2',
                                        'FLUX_CONTOURS', 'PEAK_CONTOURS'))

scene.frelled_analysis.filepath = str(path)
owner = regions.create(bpy.context, 'Contours_001', 'CUBOID', (4, 3.5, 2), np.diag((8, 7, 4)))
props = scene.frelled_mapping.flux_contours
props.scaling = 'ACTUAL'; props.minimum = 8.; props.maximum = 48.; props.step = 8.
props.palette = 'jet'; props.colour_by = 'LEVEL'
scene.frelled_mapping.product = 'FLUX_CONTOURS'
check('generate_integrated_operator', bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'})
ob = flux_contours.objects(scene, 'FLUX_CONTOURS')[0]
check('one_map_object', len(flux_contours.objects(scene)) == 1 and len(ob.data.materials) == 6)
check('level_spline_materials', {sp.material_index for sp in ob.data.splines} == set(range(6)))
check('level_colour_changes', ob.data.materials[0].diffuse_color[:] != ob.data.materials[-1].diffuse_color[:])
bars = map_legend.collections(scene)
check('integrated_bar', len(bars) == 1 and map_legend.visible(scene, bars[0]))
props.contour_colour_by = 'SPECTRAL'
check('ui_colour_by_spectral', props.colour_by == 'SPECTRAL')
check('spectral_single_colour', all(np.allclose(mat.diffuse_color[:], ob.data.materials[0].diffuse_color[:])
                                    for mat in ob.data.materials))
check('one_region_no_spectral_bar', not map_legend.collections(scene))
props.contour_colour_by = 'LEVEL'
bars = map_legend.collections(scene)
check('ui_colour_by_level', props.colour_by == 'LEVEL' and
      len(bars) == 1 and bars[0].get('frelled_legend_title') == '')
check('level_bar_title', any('Integrated flux contours' in item.data.body
                          for item in bars[0].objects if 'frelled_legend_label' in item))
props.colour_range = 'LOCAL'
check('spectral_range_live', json.loads(ob['frelled_contour_appearance'])['colour_range'] == 'LOCAL')
props.thickness = .3
check('thickness_live', abs(ob.data.bevel_depth-.3) < 1e-6)
scene.frelled_mapping.product = 'PEAK_CONTOURS'
p = scene.frelled_mapping.peak_contours
p.minimum = 1.; p.maximum = 4.; p.factor = 2.; p.contour_spacing = 'MULTIPLY'
p.contour_palette = 'jet'; p.contour_colour_by = 'LEVEL'
check('ui_multiply_setting', p.spacing == 'MULTIPLY')
check('generate_peak_operator', bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'})
peak_ob = flux_contours.objects(scene, 'PEAK_CONTOURS')[0]
check('multiplicative_levels', list(peak_ob['frelled_contour_levels']) == [1., 2., 4.])
check('multiplicative_colour_midpoint', np.allclose(
      peak_ob.data.materials[1].diffuse_color[:], palettes.table('jet')[128], atol=.005))
peak_bar = next(coll for coll in map_legend.collections(scene)
                if map_legend.source(scene, coll) == peak_ob)
bar_ob = next(item for item in peak_bar.objects if item.get('frelled_legend_part') == 'bar')
bar_pixels = np.empty(256*4, dtype=np.float32)
bar_ob.data.materials[0].node_tree.nodes['Ramp'].image.pixels.foreach_get(bar_pixels)
check('multiplicative_bar_matches_level', np.allclose(
      bar_pixels.reshape(256, 4)[85], palettes.table('jet')[128], atol=.02))
del peak_ob['frelled_contour_spacing']
flux_contours.update(scene)
check('saved_spacing_migration', peak_ob['frelled_contour_spacing'] == 'MULTIPLY')
check('two_independent_maps', len(flux_contours.objects(scene)) == 2)
check('integrated_bar_priority', [map_legend.source(scene, coll)['frelled_mapping_product']
                                  for coll in map_legend.collections(scene) if map_legend.visible(scene, coll)]
      == ['FLUX_CONTOURS'])
scene.frelled_mapping.product = 'FLUX_CONTOURS'
check('hide_integrated', bpy.ops.frelled.mapping_placeholder(action='VISIBILITY', product_key='FLUX_CONTOURS') == {'FINISHED'})
check('peak_bar_priority', [map_legend.source(scene, coll)['frelled_mapping_product']
                            for coll in map_legend.collections(scene) if map_legend.visible(scene, coll)]
      == ['PEAK_CONTOURS'])
map_props = scene.frelled_mapping.moment2
map_props.map_scaling = 'NORMALISED'
map_props.map_minimum = 0.; map_props.map_maximum = 1.
check('generate_dispersion_map', maps.generate(bpy.context, 'MOMENT2') == 1)
check('dispersion_bar_priority', [map_legend.source(scene, coll)['frelled_mapping_product']
                                  for coll in map_legend.collections(scene) if map_legend.visible(scene, coll)]
      == ['MOMENT2'])
check('one_unit_stack', len(set(round(o.location.y, 6) for o in
                                flux_contours.objects(scene)+maps.objects(scene))) == 3)
maps.action(bpy.context, 'DELETE', 'MOMENT2')
check('peak_revealed_after_dispersion_delete', [map_legend.source(scene, coll)['frelled_mapping_product']
                                                for coll in map_legend.collections(scene)
                                                if map_legend.visible(scene, coll)] == ['PEAK_CONTOURS'])
old_peak = flux_contours.objects(scene, 'PEAK_CONTOURS')[0]
p.minimum = 100.; p.maximum = 100.
scene.frelled_mapping.product = 'PEAK_CONTOURS'
try:
    bpy.ops.frelled.mapping_placeholder(action='GENERATE')
except RuntimeError as exc:
    check('failed_regeneration', 'No contours cross' in str(exc))
else:
    raise AssertionError('failed_regeneration')
check('failure_retains_peak', flux_contours.objects(scene, 'PEAK_CONTOURS') == [old_peak])
p.minimum = 1.; p.maximum = 4.
scene.frelled_mapping.product = 'FLUX_CONTOURS'
check('delete_integrated', bpy.ops.frelled.mapping_placeholder(action='DELETE') == {'FINISHED'})
check('peak_retained', len(flux_contours.objects(scene)) == 1 and
      flux_contours.objects(scene)[0]['frelled_mapping_product'] == 'PEAK_CONTOURS')
offset_path = OUT/'offset-ramp.fits'
fits.writeto(offset_path, cube+10, header=header, overwrite=True)
scene.frelled_analysis.filepath = str(offset_path)
p.contour_scaling = 'NORMALISED'
p.minimum = .125; p.maximum = .5; p.factor = 2.
scene.frelled_mapping.product = 'PEAK_CONTOURS'
check('normalised_multiply_generate', bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'})
peak_ob = flux_contours.objects(scene, 'PEAK_CONTOURS')[0]
check('offset_physical_levels', np.allclose(peak_ob['frelled_contour_levels'], [10.875, 11.75, 13.5]))
check('normalised_multiply_colour_midpoint', np.allclose(
      peak_ob.data.materials[1].diffuse_color[:], palettes.table('jet')[128], atol=.005))
peak_bar = next(coll for coll in map_legend.collections(scene)
                if map_legend.source(scene, coll) == peak_ob)
bar_ob = next(item for item in peak_bar.objects if item.get('frelled_legend_part') == 'bar')
bar_pixels = np.empty(256*4, dtype=np.float32)
bar_ob.data.materials[0].node_tree.nodes['Ramp'].image.pixels.foreach_get(bar_pixels)
check('normalised_multiply_bar_matches_level', np.allclose(
      bar_pixels.reshape(256, 4)[85], palettes.table('jet')[128], atol=.02))
p.palette = 'GREY'

blend = OUT/'contours.blend'
check_save(filepath=str(blend))
bpy.ops.wm.open_mainfile(filepath=str(blend))
scene = bpy.context.scene
flux_contours.update(scene)
check('saved_colour_choice_preserved', scene.frelled_mapping.peak_contours.palette == 'GREY')
check('reopen_map_and_bar', len(flux_contours.objects(scene)) == 1 and
      len(map_legend.collections(scene)) == 1 and map_legend.visible(scene, map_legend.collections(scene)[0]))
owner = next(ob for ob in scene.objects if ob.get('frelled_region'))
regions.remove(owner)
check('owner_cleanup', not flux_contours.objects(scene) and not map_legend.collections(scene))

(OUT/'checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('FLUX CONTOURS:', len(report), 'checks passed')
