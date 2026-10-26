"""Synthetic scientific-map calculations, Blender lifecycle and shader checks."""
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
OUT = check_work('viewer-checks/scientific-maps')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

import viewer
from viewer import (isosurface_legend, map_layers, map_legend, mapping, maps,
                    maps_science, regions, renzogram_legend)

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
report = {}


def check(name, value):
    assert value, name
    report[name] = True


def fails(name, function):
    try: function()
    except ValueError: report[name] = True
    else: raise AssertionError(name)


header = fits.Header({'BUNIT': 'Jy/beam', 'CTYPE3': 'VRAD', 'CUNIT3': 'm/s',
                      'CRPIX3': 1., 'CRVAL3': 1000., 'CDELT3': 2000.})
spectral = np.arange(1, 5, dtype=float)[:, None, None]
factor = np.array([[1., 2.], [3., np.nan], [0., 4.]])
cube = spectral*factor[None, :, :]
path = OUT/'moments.fits'
fits.writeto(path, cube, header=header, overwrite=True)
box = [[0, 0, 0], [2, 3, 4]]
results = {key: maps_science.extract(path, box, key) for key in maps.KEYS}
check('integrated_flux_formula', np.allclose(results['FLUX']['data'][np.isfinite(factor)], 20*factor[np.isfinite(factor)]))
check('peak_formula', np.allclose(results['PEAK']['data'][np.isfinite(factor)], 4*factor[np.isfinite(factor)]))
positive = np.isfinite(factor) & (factor != 0)
check('moment1_formula', np.allclose(results['MOMENT1']['data'][positive], 5.))
check('moment2_formula', np.allclose(results['MOMENT2']['data'][positive], 2.))
check('all_invalid_pixel', all(np.isnan(result['data'][1, 1]) for result in results.values()))
check('zero_weight_moments_invalid', np.isnan(results['MOMENT1']['data'][2, 0]) and np.isnan(results['MOMENT2']['data'][2, 0]))
check('zero_flux_and_peak_valid', results['FLUX']['data'][2, 0] == 0 and results['PEAK']['data'][2, 0] == 0)
check('physical_units', results['FLUX']['units'] == 'Jy km / (beam s)' and
      results['PEAK']['units'] == 'Jy/beam' and results['MOMENT1']['units'] == 'km/s')
check('pixel_footprint', results['FLUX']['low'] == [0, 0, 0] and results['FLUX']['high'] == [2, 3, 4])
check('nice_ticks_example', map_legend.nice_ticks(-1.253, 17.295)[0] == [0., 5., 10., 15.])
check('nice_ticks_decimal', np.allclose(map_legend.nice_ticks(.11, .92)[0], [.2, .4, .6, .8]))
check('nice_ticks_hundreds', map_legend.nice_ticks(260., 1260.)[0] ==
      [400., 600., 800., 1000., 1200.])
check('nice_ticks_reversed', map_legend.nice_ticks(17.295, -1.253)[0] == [0., 5., 10., 15.])
clipped = maps_science.extract(path, [[-20, -20, -20], [20, 20, 20]], 'PEAK')
check('bounds_clipped_without_wrap', clipped['low'] == [0, 0, 0] and clipped['high'] == [2, 3, 4])
fails('outside_rejected', lambda: maps_science.extract(path, [[20, 20, 20], [30, 30, 30]], 'FLUX'))

for ob in list(scene.objects): bpy.data.objects.remove(ob, do_unlink=True)
scene.frelled.spectral_stretch = 2
scene.frelled_analysis.filepath = str(path)
scene.frelled_analysis.convention = 'DEFAULT'
owner = regions.create(bpy.context, 'Maps_001', 'CUBOID', (1, 4, 1.5), np.diag((2, 8, 3)))
for key in maps.KEYS:
    scene.frelled_mapping.product = key
    props = getattr(scene.frelled_mapping, key.lower())
    props.map_scaling = 'NORMALISED'; props.map_minimum = 0.; props.map_maximum = 1.
    check('generate_'+key.lower(), bpy.ops.frelled.mapping_placeholder(action='GENERATE') == {'FINISHED'})
    owner.select_set(True); bpy.context.view_layer.objects.active = owner
check('four_owned_maps', len(maps.objects(scene)) == 4 and
      all(ob.get('frelled_mapping_region') == owner for ob in maps.objects(scene)))
check('wire_after_generation', owner.display_type == 'WIRE')
legends = map_legend.collections(scene)
check('four_colour_bars', len(legends) == 4)
check('visibility_counts_maps_without_bars', all(
      len(members) == 1 for key, variant, members in mapping.visibility_products(bpy.context)
      if key in maps.KEYS))
check('integrated_flux_bar_priority', [map_legend.source(scene, coll)['frelled_mapping_product']
                                      for coll in legends if map_legend.visible(scene, coll)] == ['FLUX'])
renzo_bar = bpy.data.collections.new('Priority renzogram bar'); scene.collection.children.link(renzo_bar)
renzo_bar['frelled_renzogram_legend'] = 'priority-fixture'
renzo_bar['frelled_mapping_region'] = owner
renzo_part = bpy.data.objects.new('Priority renzogram bar part', None); renzo_bar.objects.link(renzo_part)
renzo_part['frelled_mapping_region'] = owner
renzo_part['frelled_mapping_product'] = 'RENZOGRAM'
renzo_part['frelled_legend_part'] = 'bar'
renzo_map = bpy.data.objects.new('Priority renzogram map', None); scene.collection.objects.link(renzo_map)
renzo_map['frelled_mapping_region'] = owner
renzo_map['frelled_mapping_product'] = 'RENZOGRAM'
renzo_map['frelled_renzogram_channel'] = 0
check('visibility_counts_renzogram_without_bar', len(next(members for key, variant, members
      in mapping.visibility_products(bpy.context) if key == 'RENZOGRAM')) == 1)
check('renzogram_bar_priority', renzogram_legend.visible(scene, renzo_bar) and
      not any(map_legend.visible(scene, coll) for coll in legends))
peak = maps.objects(scene, 'PEAK')[0]
check('peak_toggle_with_visible_renzogram',
      bpy.ops.frelled.mapping_placeholder(action='VISIBILITY', product_key='PEAK') == {'FINISHED'} and
      peak.hide_get() and renzogram_legend.visible(scene, renzo_bar) and
      len(next(members for key, variant, members in mapping.visibility_products(bpy.context)
               if key == 'PEAK')) == 1)
check('peak_toggle_restores_with_visible_renzogram',
      bpy.ops.frelled.mapping_placeholder(action='VISIBILITY', product_key='PEAK') == {'FINISHED'} and
      not peak.hide_get() and renzogram_legend.visible(scene, renzo_bar))
iso_bar = bpy.data.collections.new('Priority isosurface bar'); scene.collection.children.link(iso_bar)
iso_bar['frelled_isosurface_legend'] = 'priority-fixture'
iso_bar['frelled_mapping_region'] = owner
iso_part = bpy.data.objects.new('Priority isosurface bar part', None); iso_bar.objects.link(iso_part)
iso_part['frelled_mapping_region'] = owner
iso_part['frelled_mapping_product'] = 'ISOSURFACES'
iso_part['frelled_legend_part'] = 'bar'
iso_surface = bpy.data.objects.new('Priority isosurface', None); scene.collection.objects.link(iso_surface)
iso_surface['frelled_mapping_region'] = owner
iso_surface['frelled_mapping_product'] = 'ISOSURFACES'
iso_surface['frelled_isosurface_level'] = 1.
iso_surface['frelled_isosurface_range'] = [0., 1.]
check('visibility_counts_isosurface_without_bar', len(next(members for key, variant, members
      in mapping.visibility_products(bpy.context) if key == 'ISOSURFACES')) == 1)
check('isosurface_bar_priority', isosurface_legend.visible(scene, iso_bar) and
      not renzogram_legend.visible(scene, renzo_bar) and
      not any(map_legend.visible(scene, coll) for coll in legends))
bpy.data.objects.remove(iso_surface, do_unlink=True)
bpy.data.objects.remove(iso_part, do_unlink=True)
bpy.data.collections.remove(iso_bar)
bpy.data.objects.remove(renzo_map, do_unlink=True)
bpy.data.objects.remove(renzo_part, do_unlink=True)
bpy.data.collections.remove(renzo_bar)
for hidden_key, expected in (('FLUX', 'PEAK'), ('PEAK', 'MOMENT1'),
                             ('MOMENT1', 'MOMENT2')):
    maps.objects(scene, hidden_key)[0]['frelled_mapping_hidden'] = True
    maps.update(scene)
    check('colour_bar_priority_'+expected.lower(),
          [map_legend.source(scene, coll)['frelled_mapping_product']
           for coll in legends if map_legend.visible(scene, coll)] == [expected])
for ob in maps.objects(scene): ob['frelled_mapping_hidden'] = False
maps.update(scene)
for ob in maps.objects(scene):
    stats = json.loads(ob['frelled_map_stats'])
    check('packed_'+ob['frelled_mapping_product'], ob.data.materials[0].node_tree.nodes['Map'].image.packed_file is not None)
    check('stats_'+ob['frelled_mapping_product'], stats['source_identity'][0] == str(path.resolve()) and 'units' in stats)

# A survey fixture must sort behind all four scientific products.
survey = bpy.data.objects.new('Survey fixture', None); scene.collection.objects.link(survey)
survey['frelled_mapping_product'] = 'SURVEY'; survey['frelled_mapping_variant'] = 'Fixture'
survey['frelled_mapping_region'] = owner; survey['frelled_map_plane'] = True; survey['frelled_map_depth'] = 4.
map_layers.initialize(scene)
depths = sorted([ob.location.y for ob in maps.objects(scene)]+[survey.location.y])
check('one_unit_stacking_with_survey', depths == [8., 9., 10., 11., 12.] and survey.location.y == 12.)
scene.frelled.spectral_stretch = 0
check('stacking_at_zero_stretch', all(ob.location.y==0 for ob in [*maps.objects(scene),survey]))
scene.frelled.spectral_stretch = 2

scene.frelled_mapping.product = 'FLUX'; props = scene.frelled_mapping.flux
props.map_image_palette = 'GREY'  # Explicit baseline after Jet became the default.
flux = maps.objects(scene, 'FLUX')[0]; mesh_pointer = flux.data.as_pointer()
flux_bar = next(coll for coll in legends if map_legend.source(scene, coll) == flux)
bar_image = next(ob for ob in flux_bar.objects if ob.get('frelled_legend_part') == 'bar').data.materials[0].node_tree.nodes['Ramp'].image
original_bar = list(bar_image.pixels[:])
props.map_image_palette = 'jet'
palette_bar = list(bar_image.pixels[:])
check('colour_bar_follows_scheme', palette_bar != original_bar)
props.map_brightness = 1.4
brightness_bar = list(bar_image.pixels[:])
check('colour_bar_follows_brightness', brightness_bar != palette_bar)
props.map_contrast = .7
check('colour_bar_follows_contrast', list(bar_image.pixels[:]) != brightness_bar)
props.map_display = 'TRANSPARENT'; props.map_opacity = .6; props.map_stretch = 'LOG'
nodes = flux.data.materials[0].node_tree.nodes
check('live_appearance_no_rebuild', flux.data.as_pointer() == mesh_pointer)
check('live_controls', nodes['Palette'].image.get('frelled_map_scheme') == 'jet' and
      abs(nodes['Brightness'].inputs[1].default_value-1.4) < 1e-6 and
      abs(nodes['Contrast'].inputs[1].default_value-.7) < 1e-6 and
      nodes['Surface mix'].inputs[0].links[0].from_node.name == 'Valid opacity' and
      abs(nodes['Opacity'].inputs[1].default_value-.6) < 1e-6 and
      nodes['Use log'].outputs[0].default_value == 1)
check('texture_drives_transparent_alpha', nodes['Opacity'].inputs[0].links[0].from_node.name == 'Transfer clamp' and
      nodes['Valid opacity'].inputs[0].links[0].from_node.name == 'Map')
check('colour_bar_follows_appearance', list(bar_image.pixels[:]) != original_bar and
      np.allclose(flux_bar['frelled_legend_endpoints'],
                  [results['FLUX']['minimum'], results['FLUX']['maximum']]))
before_range = list(bar_image.pixels[:])
props.map_minimum = .2; props.map_maximum = .8
check('colour_bar_follows_range', np.allclose(flux_bar['frelled_legend_endpoints'],
      [results['FLUX']['minimum']+.2*(results['FLUX']['maximum']-results['FLUX']['minimum']),
       results['FLUX']['minimum']+.8*(results['FLUX']['maximum']-results['FLUX']['minimum'])]) and
      list(bar_image.pixels[:]) != before_range)
props.map_minimum = 0.; props.map_maximum = 1.
props.map_stretch = 'LINEAR'; props.map_brightness = 1.; props.map_contrast = 1.
props.map_image_palette = 'GREY'
props.map_scaling = 'ACTUAL'
check('scaling_preserves_endpoints', abs(props.minimum-results['FLUX']['minimum']) < 1e-6 and
      abs(props.maximum-results['FLUX']['maximum']) < 1e-6)
props.map_scaling = 'NORMALISED'
check('scaling_round_trip', abs(props.minimum) < 1e-6 and abs(props.maximum-1) < 1e-6)

props.map_scaling = 'ACTUAL'
props.map_minimum = -1.253; props.map_maximum = 17.295
labels = sorted((ob for ob in flux_bar.objects if 'frelled_legend_label' in ob),
                key=lambda ob: ob['frelled_legend_label'])
ticks = next(ob for ob in flux_bar.objects if ob.get('frelled_legend_part') == 'ticks')
check('nice_labels_and_minor_ticks', [ob.data.body for ob in labels[:5]] ==
      ['0', '5', '10', '15', ''] and labels[4].hide_get() and len(ticks.data.splines) > 4)
zero_before = labels[0].location.z
check('nice_tick_position', np.isclose(zero_before,
      results['FLUX']['low'][1]+(0+1.253)/(17.295+1.253)*3))
props.map_maximum = 22.295
check('ticks_move_with_range', [ob.data.body for ob in labels[:5]] ==
      ['0', '5', '10', '15', '20'] and not labels[4].hide_get() and
      labels[0].location.z != zero_before)
props.map_minimum = 22.295; props.map_maximum = -1.253
check('reversed_tick_positions', labels[0].data.body == '0' and
      labels[0].location.z > labels[4].location.z)
props.map_scaling = 'NORMALISED'; props.map_minimum = 0.; props.map_maximum = 1.

owner.name = 'Renamed_Maps_001'
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY', product_key='FLUX', target='Integrated flux map')
check('visibility_after_rename', flux.hide_get() and flux.hide_render)
check('peak_bar_after_flux_hidden', [map_legend.source(scene, coll)['frelled_mapping_product']
                                     for coll in legends if map_legend.visible(scene, coll)] == ['PEAK'])
bpy.ops.frelled.mapping_placeholder(action='SELECT')
check('select_reveals_and_keeps_owner', owner.select_get() and flux.select_get() and not flux.hide_get())
check('flux_bar_after_select', map_legend.visible(scene, flux_bar))
before = set(bpy.data.objects); owner.location.x += 100
try: bpy.ops.frelled.mapping_placeholder(action='GENERATE')
except RuntimeError: report['failed_regeneration'] = True
else: raise AssertionError('failed_regeneration')
check('transaction_retains_previous', set(bpy.data.objects) == before and flux.name in scene.objects)
owner.location.x -= 100; bpy.context.view_layer.update()

# Deletion preserves the freely positioned remaining products.
prior_positions={ob.name:ob.location.y for ob in [*maps.objects(scene),survey]}
bpy.ops.frelled.mapping_placeholder(action='DELETE')
remaining = maps.objects(scene)
check('delete_scoped', len(remaining) == 3 and not maps.objects(scene, 'FLUX'))
check('positions_after_delete',all(ob.location.y==prior_positions[ob.name] for ob in [*remaining,survey]))
check('peak_bar_after_flux_deleted', len(map_legend.collections(scene)) == 3 and
      [map_legend.source(scene, coll)['frelled_mapping_product'] for coll in map_legend.collections(scene)
       if map_legend.visible(scene, coll)] == ['PEAK'])

for key in ('scaling', 'minimum', 'maximum', 'stretch', 'image_palette',
            'brightness', 'contrast', 'display', 'opacity'):
    check('tooltip_'+key, 'PLACEHOLDER' not in props.bl_rna.properties['map_'+key].description)

# Packed textures, ownership and stacking must survive an ordinary save/reopen.
saved_path = OUT/'scientific-maps.blend'
check_save(filepath=str(saved_path))
bpy.ops.wm.open_mainfile(filepath=str(saved_path), load_ui=False)
scene = bpy.context.scene
owner = scene.objects['Renamed_Maps_001']
remaining = maps.objects(scene)
survey = scene.objects['Survey fixture']
check('save_reopen_products', {ob['frelled_mapping_product'] for ob in remaining} ==
      {'PEAK', 'MOMENT1', 'MOMENT2'})
check('save_reopen_ownership', all(ob.get('frelled_mapping_region') == owner for ob in remaining))
check('save_reopen_packed_textures', all(
      ob.data.materials[0].node_tree.nodes['Map'].image.packed_file is not None for ob in remaining))
check('save_reopen_colour_bars', len(map_legend.collections(scene)) == 3 and
      all(next(ob for ob in coll.objects if ob.get('frelled_legend_part') == 'bar')
          .data.materials[0].node_tree.nodes['Ramp'].image.packed_file is not None
          for coll in map_legend.collections(scene)))
# Simulate a saved map created before colour bars were introduced.
old_bar = map_legend.collections(scene)[0]
old_token = old_bar['frelled_map_token']
map_legend.dispose(old_bar)
maps.update(scene)
check('saved_map_gains_colour_bar', len(map_legend.collections(scene)) == 3 and
      any(coll['frelled_map_token'] == old_token for coll in map_legend.collections(scene)))
check('save_reopen_positions',all(ob.location.y==prior_positions[ob.name] for ob in [*remaining,survey]))

# Native region deletion cleans all owned scientific maps and their resources.
tokens = [ob['frelled_map_token'] for ob in remaining]
regions.remove(owner)
check('owner_delete_cleanup', not maps.objects(scene) and
      not map_legend.collections(scene) and
      not any(material.get('frelled_map_owner') in tokens for material in bpy.data.materials) and
      not any(image.get('frelled_map_owner') in tokens for image in bpy.data.images))

(OUT/'checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('SCIENTIFIC MAPS', len(report), 'PASSED')
