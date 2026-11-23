"""Bounded Blender integration checks. Outputs use viewer.work_paths only.

Set FRELLED_WORK_DIR to a new disposable folder outside the checkout and create
its config/ directory before launching with BLENDER_USER_CONFIG set there.
"""
from regression_paths import input_fits as check_input
import json
import os
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector, Color

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Figures checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
import viewer
from viewer import figures, axes, analysis, region_axes, regions, project_folder, saving

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def close(a, b):
    return np.allclose(a, b, atol=1e-6)

def colour(coll):
    return tuple(coll.objects[0].data.materials[0].diffuse_color[:3])

viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
figures.apply(scene)
p = scene.frelled_figures
original_grid = tuple(figures._grid_original)
check('Fresh viewer defaults to Screen with grid and mouse selection off',
      p.preset == 'SCREEN' and not p.show_grid and not p.selectable)
source = Path(os.environ.get('FRELLED_TEST_FITS', check_input('M33.fits')))
assert source.is_file(), source
scene.frelled_analysis.filepath = str(source)
project_folder.set_directory(scene, str(OUT/'Project'))
assert analysis.redraw(scene), scene.frelled_analysis.status
main = axes.collection(scene)
shape = axes.model(scene)['shape']
scene.cursor.location = (shape[2]*.5, shape[0]*.5, shape[1]*.5)
owner = regions.add(bpy.context)
scene.frelled_mapping.axes.colour = (.2, .6, .3)
scene.frelled_mapping.product = 'AXES'
assert region_axes.generate(bpy.context) == 1
regional = region_axes.collections(scene)[0]
regional_colour = colour(regional)
check('New region axes are locked against mouse selection by default', all(ob.hide_select for ob in regional.objects))
check('Region mapping Select still selects locked axes',
      bpy.ops.frelled.mapping_placeholder(action='SELECT') == {'FINISHED'} and any(ob.select_get() for ob in regional.objects))
for ob in regional.objects:
    ob.select_set(False)
figures.sync(scene, [])
check('Mouse lock returns when explicitly selected axes are deselected', all(ob.hide_select for ob in regional.objects))
check('Main axes retain their existing mouse selection lock', all(ob.hide_select for ob in main.objects))
p.selectable = True
check('Selectable unlocks all region axes', all(not ob.hide_select for ob in regional.objects))
p.selectable = False
check('Selectable off locks region axes again', all(ob.hide_select for ob in regional.objects))

p.background = (.12, .24, .36)
p.grid_colour = (.4, .5, .6)
p.axes_colour = (.7, .8, .9)
custom = [tuple(getattr(p, k)) for k in figures.COLOURS]
check('Colour edits select Custom', p.preset == 'CUSTOM')
p.preset = 'PRINT'
check('Print applies white background and black main axes', close(p.background, (1,1,1)) and close(colour(main), (0,0,0)))
check('Print also applies black to region axes', close(colour(regional), (0,0,0)))
p.preset = 'SCREEN'
check('Screen applies black background and white main and region axes', close(p.background, (0,0,0)) and close(colour(main), (1,1,1)) and close(colour(regional), (1,1,1)))
p.preset = 'CUSTOM'
check('Custom restores all three user colours across Screen and Print', all(close(getattr(p,k), v) for k,v in zip(figures.COLOURS, custom)))
p.show_grid = True
spaces = [a.spaces.active for a in bpy.context.screen.areas if a.type == 'VIEW_3D']
check('Grid enables floor and orthographic grid with chosen colour',
      all(s.overlay.show_floor and s.overlay.show_ortho_grid for s in spaces) and
      np.allclose(bpy.context.preferences.themes[0].view_3d.grid[:3], Color(p.grid_colour).from_scene_linear_to_srgb(), atol=1/255))
check('Background colour reaches every viewport', all(close(s.shading.background_color, p.background) for s in spaces))
original_world = scene.world
original_world.use_fake_user = True
figures.apply(scene)
figures.apply(scene)
check('Repeated updates reuse a world with a fake user without adding nodes', scene.world == original_world and
      len([n for n in original_world.node_tree.nodes if n.type == 'MIX_SHADER']) == 1)
original_world.use_fake_user = False
other = bpy.data.scenes.new('Shared world check')
other.world = original_world
before_colour = tuple(original_world.node_tree.nodes['FRELLED figure background'].inputs['Color'].default_value)
p.background = (.6,.3,.1)
check('Changing a scene background isolates a world shared with another scene', scene.world != other.world and
      tuple(original_world.node_tree.nodes['FRELLED figure background'].inputs['Color'].default_value) == before_colour)
bpy.data.scenes.remove(other)
p.background = custom[0]
p.settings_path = 'relative-display.txt'
check('Relative settings filenames resolve inside the project folder', figures.path(scene) == OUT/'Project/relative-display.txt')

p.settings_path = str(OUT/'display.txt')
assert bpy.ops.frelled.figure_save() == {'FINISHED'}
saved = figures.read_settings(p.settings_path)
p.preset = 'PRINT'
p.show_grid = False
p.selectable = True
assert bpy.ops.frelled.figure_load() == {'FINISHED'}
check('Save and Load round-trip colours, grid and selection through actual operators',
      all(close(getattr(p,k), v) if k in figures.COLOURS else getattr(p,k) == v for k,v in saved.items()))
legacy = OUT/'legacy.txt'
legacy.write_text(Path(p.settings_path).read_text()+'Annotation type = SINGLE\nAnnotation colour = 1,0,0\nAnnotation scale = 1\nAnnotation text = Legacy text\n')
figures.load_settings(scene, legacy)
check('Legacy Figures settings load while later annotation rows are ignored', p.preset == 'CUSTOM' and p.show_grid)
before = tuple(tuple(getattr(p,k)) if k in figures.COLOURS else getattr(p,k) for k in figures.FIELDS.values())
for name, replacement in [('colour', 'Background colour = nan,0,0'), ('toggle', 'Show grid = yes'), ('missing', '')]:
    malformed = OUT/(name+'.txt')
    rows = legacy.read_text().splitlines()
    rows[0 if name != 'toggle' else 1] = replacement
    malformed.write_text('\n'.join(rows))
    try:
        figures.load_settings(scene, malformed)
        raise AssertionError('Invalid settings were accepted: '+name)
    except ValueError:
        pass
    after = tuple(tuple(getattr(p,k)) if k in figures.COLOURS else getattr(p,k) for k in figures.FIELDS.values())
    assert before == after
check('Malformed files are rejected without partially applying colours or toggles', True)

font_path = Path(os.environ.get('FRELLED_TEST_FONT', 'C:/Windows/Fonts/arial.ttf'))
assert bpy.ops.frelled.figure_font(filepath=str(font_path)) == {'FINISHED'}
check('Font chooser applies and packs the font for all existing text objects',
      p.font.packed_file and all(ob.data.font == p.font for ob in scene.objects if ob.type == 'FONT'))
text = bpy.data.curves.new('Later annotation', 'FONT')
text.body = 'Later annotation'
ob = bpy.data.objects.new('Later annotation', text)
scene.collection.objects.link(ob)
bpy.context.view_layer.update()
check('New text objects inherit the selected font', text.font == p.font)
scene.frelled_analysis.rest_frequency = '1420.40576 MHz'
assert analysis.redraw(scene)
main = axes.collection(scene)
check('Redrawn main axes retain custom colour and font', close(colour(main), p.axes_colour) and
      all(ob.data.font == p.font for ob in main.objects if ob.type == 'FONT'))
scene.frelled_mapping.axes.colour = regional_colour
assert region_axes.generate(bpy.context) == 1
regional = region_axes.collections(scene)[0]
check('Regenerated region axes retain mouse lock, independent colour and font',
      all(ob.hide_select for ob in regional.objects) and close(colour(regional), regional_colour) and
      all(ob.data.font == p.font for ob in regional.objects if ob.type == 'FONT'))

# Exercise the actual camera background in Eevee. The existing world shader is
# preserved on non-camera rays so heightfields do not gain white illumination.
camera_data = bpy.data.cameras.new('Figures check camera')
camera = bpy.data.objects.new('Figures check camera', camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera.location = (0, -20, 0)
camera.rotation_euler = (Vector((0,0,0))-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.type = 'ORTHO'
camera_data.ortho_scale = 5
scene.render.resolution_x = scene.render.resolution_y = 32
scene.render.resolution_percentage = 100
scene.render.film_transparent = False
scene.view_settings.view_transform = 'Standard'
scene.render.image_settings.file_format = 'PNG'
for preset, expected in [('PRINT', (1,1,1)), ('SCREEN', (0,0,0))]:
    p.preset = preset
    scene.render.filepath = str(OUT/(preset.lower()+'-background.png'))
    bpy.ops.render.render(write_still=True)
    from PIL import Image
    pixel = np.asarray(Image.open(scene.render.filepath).convert('RGB'))[0,0]/255.
    check(preset.title()+' world background renders at the expected colour', close(pixel, expected))
mix = next(n for n in scene.world.node_tree.nodes if n.type == 'MIX_SHADER')
check('Figure background retains the original unlit world for non-camera rays',
      mix.inputs[1].is_linked and mix.inputs[1].links[0].from_node.inputs['Strength'].default_value == 0)

p.preset = 'CUSTOM'
p.show_grid = True
project_folder.set_directory(scene, str(OUT/'Project'))
saved_blend = OUT/'Project/figures.blend'
assert saving.save_project(str(saved_blend), show_save_modified_images_dialog=False) == {'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(saved_blend), use_scripts=False)
scene = bpy.context.scene
p = scene.frelled_figures
figures.apply(scene)
check('Project reopen restores Custom colours, grid and locked region axes',
      p.preset == 'CUSTOM' and p.show_grid and not p.selectable and all(close(getattr(p,k), v) for k,v in zip(figures.COLOURS, custom)) and
      all(ob.hide_select for coll in region_axes.collections(scene) for ob in coll.objects))
check('Project reopen retains a packed font on every text object',
      p.font.packed_file and all(ob.data.font == p.font for ob in scene.objects if ob.type == 'FONT'))
p.preset = 'PRINT'
p.preset = 'CUSTOM'
check('Saved Custom colours survive preset switching after reopen', all(close(getattr(p,k), v) for k,v in zip(figures.COLOURS, custom)))
from viewer import panel_help
from viewer.catalogue_help import read_section
check('Figures help route resolves', bool(read_section(panel_help.PAGES['figures_main'][1])))
viewer.unregister()
check('Unregister removes font handler and restores original grid theme',
      figures.new_text not in bpy.app.handlers.depsgraph_update_post and close(bpy.context.preferences.themes[0].view_3d.grid, original_grid))
viewer.register()
check('Figures classes and scene properties register again cleanly', hasattr(bpy.types.Scene, 'frelled_figures'))
(OUT/'checks.json').write_text(json.dumps(dict(success=True, count=len(checks), checks=checks, saved_viewer=str(saved_blend)), indent=2)+'\n')
print('FIGURES_CHECKS_COMPLETE', len(checks), flush=True)
