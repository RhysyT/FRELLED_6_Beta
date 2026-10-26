"""Bounded real-cube smoke check for the four scientific maps."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import json
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/scientific-maps')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

import viewer
from viewer import maps, regions

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
report = {}


def check(name, value):
    assert value, name
    report[name] = True


for ob in list(scene.objects):
    bpy.data.objects.remove(ob, do_unlink=True)

source = check_input('M33.fits')
check('source_present', source.is_file())
scene.frelled.spectral_stretch = 1.
scene.frelled_analysis.filepath = str(source)
scene.frelled_analysis.convention = 'DEFAULT'

# 40 x 40 sky pixels across 20 channels near the centre of the supplied cube.
owner = regions.create(bpy.context, 'M33_map_001', 'CUBOID',
                       (150., 40., 135.), np.diag((40., 20., 40.)))
for key in maps.KEYS:
    props = getattr(scene.frelled_mapping, key.lower())
    props.map_scaling = 'NORMALISED'
    props.map_minimum, props.map_maximum = 0., 1.
    count = maps.generate(bpy.context, key)
    check('generated_'+key.lower(), count == 1)
    owner.select_set(True)
    bpy.context.view_layer.objects.active = owner

products = maps.objects(scene)
check('four_products', {ob['frelled_mapping_product'] for ob in products} == set(maps.KEYS))
for ob in products:
    key = ob['frelled_mapping_product']
    stats = json.loads(ob['frelled_map_stats'])
    image = ob.data.materials[0].node_tree.nodes['Map'].image
    check('footprint_'+key.lower(), tuple(image.size) == (40, 40))
    check('finite_range_'+key.lower(), np.isfinite((stats['minimum'], stats['maximum'])).all())
    check('range_order_'+key.lower(), stats['minimum'] <= stats['maximum'])
    check('units_'+key.lower(), bool(stats['units']))
    check('source_'+key.lower(), Path(stats['source_identity'][0]) == source.resolve())

check('one_unit_stacking', sorted(ob.location.y for ob in products) == [50., 51., 52., 53.])
check_save(filepath=str(OUT/'m33-maps.blend'))
(OUT/'m33-checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('M33 SCIENTIFIC MAPS', len(report), 'PASSED')
