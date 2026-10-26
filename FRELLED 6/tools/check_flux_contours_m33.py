"""Bounded 40×40×20 real-cube contour check."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import json
import sys

import bpy
import numpy as np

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
source = check_input('M33.fits')
assert source.is_file()
scene.frelled_analysis.filepath = str(source)
owner = regions.create(bpy.context, 'M33_contours_001', 'CUBOID',
                       (150., 40., 135.), np.diag((40., 20., 40.)))
report = {}


def check(name, condition):
    assert condition, name
    report[name] = True


for key in flux_contours.KEYS:
    props = getattr(scene.frelled_mapping, key.lower())
    props.scaling = 'NORMALISED'
    props.minimum = .25; props.maximum = .75; props.step = .25
    props.palette = 'jet'; props.colour_by = 'LEVEL'
    check('generated_'+key.lower(), flux_contours.generate(bpy.context, key) == 1)
    ob = flux_contours.objects(scene, key)[0]
    stats = json.loads(ob['frelled_contour_stats'])
    check('finite_'+key.lower(), np.isfinite((stats['minimum'], stats['maximum'])).all())
    check('footprint_'+key.lower(), stats['high'][0]-stats['low'][0] == 40 and
          stats['high'][1]-stats['low'][1] == 40 and stats['high'][2]-stats['low'][2] == 21)
    check('geometry_'+key.lower(), bool(ob.data.splines) and len(ob.data.materials) >= 2)
    check('units_'+key.lower(), bool(stats['units']))
    owner.select_set(True); bpy.context.view_layer.objects.active = owner

check('two_bars', len(map_legend.collections(scene)) == 2)
check('integrated_bar_priority', [map_legend.source(scene, coll)['frelled_mapping_product']
                                  for coll in map_legend.collections(scene) if map_legend.visible(scene, coll)]
      == ['FLUX_CONTOURS'])
(OUT/'m33-checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('M33 FLUX CONTOURS:', len(report), 'checks passed')
