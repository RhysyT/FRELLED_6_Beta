"""Small Blender checks for bright region wire outlines and saved-object upgrade."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import json
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/region-wire-visibility')
OUT.mkdir(parents=True, exist_ok=True)
bpy.context.preferences.use_preferences_save = False

import viewer
from viewer import regions

viewer.register();check_setup_project()
scene = bpy.context.scene
scene['frelled_viewer'] = True
checks = {}


def check(name, result):
    assert result, name
    checks[name] = True


def close(values, expected):
    return np.allclose(values, expected, atol=1e-6)


ob = regions.create(bpy.context, 'WireTest_001', 'CUBOID',
                    (5, 5, 5), np.diag((4, 4, 4)))
before = regions.vertices(ob.data).copy()
check('solid_default_still_black', ob.display_type == 'SOLID' and close(ob.color[:3], (0, 0, 0)))
regions.display(ob, 'WIRE')
check('black_wire_becomes_white', close(ob.color[:3], (1, 1, 1)))
check('wire_keeps_black_material', close(ob.active_material.diffuse_color[:3], (0, 0, 0)))
check('wire_stays_selectable', ob.show_in_front and not ob.hide_select)
check('region_geometry_unchanged', close(regions.vertices(ob.data), before))

regions.set_colour(ob, (.05, .1, .25))
check('dark_colour_brightened', close(ob.color[:3], (.17, .34, .85)))
check('chosen_colour_preserved', close(ob.active_material.diffuse_color[:3], (.05, .1, .25)))
regions.display(ob, 'SOLID')
check('solid_restores_chosen_colour', close(ob.color[:3], (.05, .1, .25)))
regions.display(ob, 'WIRE')
regions.set_colour(ob, (1, 1, 1))
check('white_wire_unchanged', close(ob.color[:3], (1, 1, 1)))

# Emulate an older saved wire region whose object colour was black.
regions.set_colour(ob, (0, 0, 0))
ob.color = (0, 0, 0, 1)
path = OUT/'legacy-wire.blend'
check_save(filepath=str(path))
bpy.ops.wm.open_mainfile(filepath=str(path))
ob = bpy.context.scene.objects['WireTest_001']
check('old_saved_wire_brightened_on_open', close(ob.color[:3], (1, 1, 1)))
check('saved_material_still_black', close(ob.active_material.diffuse_color[:3], (0, 0, 0)))
check('saved_region_still_selectable', not ob.hide_select)

(OUT/'checks.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
print('REGION WIRE VISIBILITY:', len(checks), 'checks passed')
