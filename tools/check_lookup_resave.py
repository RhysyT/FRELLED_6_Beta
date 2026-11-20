"""Check dirty packed lookup updates across repeated supported saves."""
import json
import os
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import saving, geometry, work_paths
OUT = work_paths.directory('resave'); checks = []
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
viewer.register()
fixture = REPO.parent/'Beta Release Testing/LI1/p1/w/production/Project/lookup.blend'
bpy.ops.wm.open_mainfile(filepath=str(fixture), use_scripts=False)
for index, opacity in enumerate((.23, .81)):
    scene = bpy.context.scene; scene.frelled.opacity = opacity
    geometry.set_appearance(scene)
    group = next(g for g in bpy.data.node_groups if g.get('frelled_owner') == scene['frelled_dataset']
                 and g.get('frelled_lookup_active'))
    expected = np.array(group.nodes['Transfer lookup'].image.pixels[:])
    assert np.isclose(expected[3::4].max(), opacity)
    project = OUT/f'P{index}'; project.mkdir()
    saving.save_project(str(project/'lookup.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(project/'lookup.blend'), use_scripts=False)
    scene = bpy.context.scene
    group = next(g for g in bpy.data.node_groups if g.get('frelled_owner') == scene['frelled_dataset']
                 and g.get('frelled_lookup_active'))
    assert np.array_equal(expected, group.nodes['Transfer lookup'].image.pixels[:])
    checks.append(f'Dirty packed lookup survives save/reopen {index+1}')
(OUT/'checks.json').write_text(json.dumps(dict(passed=True, checks=checks), indent=2)+'\n')
