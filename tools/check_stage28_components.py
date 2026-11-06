"""Bounded component controls, actual M33 display, save/reopen and render checks."""
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch
import bpy
import numpy as np
from mathutils import Matrix

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
BASE = Path(os.environ['FRELLED_CHECK_DIR']).resolve()
assert not BASE.is_relative_to(REPO)
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == BASE/'config'
os.environ['FRELLED_WORK_DIR'] = str(BASE/'Scratch')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(BASE/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(BASE/'settings.json')
sys.path.insert(0, str(REPO/'FRELLED 6'))
sys.path.insert(0, str(REPO/'tools'))
from regression_paths import input_fits
import viewer
from viewer import component_controls as cc, component_visibility as cv
from viewer import (regions, maps, region_annotations, axes, figures, geometry,
                    jobs, modes, saving, project_folder, panel_help, particle_runtime)

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)


def finish():
    deadline = time.monotonic()+120
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline
        jobs.poll_job()
        modes.poll()
        time.sleep(.01)


bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=False)
bpy.context.preferences.use_preferences_save = False
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
p = scene.frelled_component_controls
project_folder.set_directory(scene, str(BASE/'Project'), adopt=False)
check('Eight component groups and registered help entry', len(cc.GROUPS) == 8 and
      any(text and 'PLACEHOLDER' not in text for _kind, text in
          panel_help.read_section(panel_help.PAGES['components'][1])))

# Supplied FITS input, sparse XY coverage only. Retain the exported set in this test's sandbox.
scene.frelled.filepath = str(input_fits('AGESM33_Smaller.fits'))
for kind in ('export', 'import'):
    for axis in ('xy', 'xz', 'zy'):
        setattr(scene.frelled, kind+'_'+axis, axis == 'xy')
scene.frelled.sparse_factor = 40
scene.frelled.data_min, scene.frelled.data_max = 0, 100
jobs.start_job(scene, 'export')
finish()
check('Supplied M33 loaded', bool(scene.get('frelled_dataset')))
fits = [ob for ob in scene.objects if cv.category(ob) == 'fits']
check('FITS objects classified by tags', bool(fits))
p.visible_fits = False
check('FITS duplicate control hides viewport and render', not scene.frelled.show_fits and all(ob.hide_viewport and ob.hide_render for ob in fits))
scene.frelled.show_fits = True
cv.sync(scene)
check('Display controls synchronise back', p.visible_fits and all(not ob.hide_viewport for ob in fits))
p.select_fits = True
geometry.apply_projection(scene, 'XY', False)
check('Projection update retains selectable FITS', all(not ob.hide_select for ob in fits))
p.select_fits = False
geometry.apply_projection(scene, 'XY', True)
check('FITS mouse selection locks again', all(ob.hide_select for ob in fits))

owner = regions.create(bpy.context, 'Stage28_001', 'CUBOID', (0,0,0), np.eye(3)*2)
regions.display(owner, 'SOLID')

def tagged(name, tags=None, collection=None, kind='MESH'):
    data = bpy.data.cameras.new(name) if kind == 'CAMERA' else bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, data)
    (collection or scene.collection).objects.link(ob)
    for key, value in (tags or {}).items():
        ob[key] = value
    return ob


map_ob = tagged('Stage28 map', {'frelled_mapping_product':'MOM0', 'frelled_mapping_region':owner})
annotation = tagged('Stage28 annotation', {'frelled_annotation':'TEXT', 'frelled_annotation_region':owner, 'frelled_annotation_hidden':False})
camera = tagged('Stage28 camera', kind='CAMERA')
particle_data = bpy.data.pointclouds.new('Stage28 native particles')
particle = bpy.data.objects.new('Stage28 native particles', particle_data)
particle['frelled_nbody_runtime'] = 'stage28'
scene.collection.objects.link(particle)
catalogue = bpy.data.collections.new('Stage28 catalogue')
catalogue['frelled_query_objects'] = True
scene.collection.children.link(catalogue)
marker = tagged('Stage28 catalogue marker', collection=catalogue)
legend_coll = bpy.data.collections.new('Stage28 colour bar')
legend_coll['frelled_mapping_region'] = owner
scene.collection.children.link(legend_coll)
legend = tagged('Stage28 legend label', collection=legend_coll)
unrelated = tagged('Exact name .001')
unrelated.location = (30,20,10)
other_scene = bpy.data.scenes.new('Other scene')
foreign = bpy.data.objects.new('Foreign scene only', None)
other_scene.collection.objects.link(foreign)
check('Group classification includes legends and catalogue labels', cv.category(legend) == 'maps' and cv.category(marker) == 'catalogues')
check('Unrelated objects stay outside component groups', cv.category(unrelated) is None)

for group, ob in [('regions', owner), ('maps', map_ob), ('annotations', annotation),
                  ('cameras', camera), ('catalogues', marker), ('particles', particle)]:
    setattr(p, 'visible_'+group, False)
    check(group+' hidden in viewport and render', ob.hide_viewport and ob.hide_render)
    setattr(p, 'visible_'+group, True)
    check(group+' restored', not ob.hide_viewport and not ob.hide_render)
    setattr(p, 'select_'+group, False)
    check(group+' selection locked', ob.hide_select)
    setattr(p, 'select_'+group, True)
    check(group+' selection unlocked', not ob.hide_select)

map_ob['frelled_mapping_hidden'] = True
maps.visible(scene, map_ob)
p.visible_maps = False
maps.visible(scene, map_ob)
p.visible_maps = True
check('Group restore preserves a locally hidden map', map_ob.hide_get() and map_ob.hide_render)
map_ob['frelled_mapping_hidden'] = False
p.visible_maps = False
maps.visible(scene, map_ob)
p.visible_maps = True
check('Local map changes while group hidden survive restoration', not map_ob.hide_get() and not map_ob.hide_render)
p.visible_regions = False
regions.update_visibility(scene)
check('Region refresh cannot undo master visibility', owner.hide_viewport and owner.hide_render)
p.visible_regions = True
p.select_annotations = False
region_annotations.sync_orphans(scene)
check('Annotation refresh cannot undo selection lock', annotation.hide_select)
p.select_annotations = True
p.visible_maps = False
late_map = tagged('Stage28 new map', {'frelled_mapping_product':'MOM1', 'frelled_mapping_region':owner})
bpy.context.view_layer.update()
cv.sync(scene)
check('Newly created maps inherit hidden group', late_map.hide_viewport and late_map.hide_render)
p.visible_maps = True
check('New map restores normally', not late_map.hide_viewport and not late_map.hide_render)

main_axes = axes.collection(scene)
check('Actual main axes exist', main_axes is not None)
p.visible_axes = False
check('Main axes duplicate control mirrors Analysis', scene.frelled_analysis.hide and all(ob.hide_viewport for ob in main_axes.objects))
scene.frelled_analysis.hide = False
cv.sync(scene)
check('Axes control synchronises back', p.visible_axes and all(not ob.hide_viewport for ob in main_axes.objects))
p.select_axes = True
axes.update(scene, force=True)
cv.sync(scene)
check('Redraw retains main axes selection choice', all(not ob.hide_select for ob in main_axes.objects))
from viewer import map_legend, particle_clipping
with patch.object(map_legend, 'any_visible', return_value=True):
    axes.update(scene, force=True)
    before = sum(not ob.hide_get() for ob in main_axes.objects if ob.type == 'FONT')
    p.visible_maps = False
    after = sum(not ob.hide_get() for ob in main_axes.objects if ob.type == 'FONT')
    check('Hiding map colour bars restores main axes labels', after > before)
p.visible_maps = True

p.object_name = foreign.name
check('Exact-name lookup is scene-local', cc.target(p) is None)
p.object_name = 'exact name .001'
check('Exact-name lookup is case-sensitive', cc.target(p) is None)
p.object_name = unrelated.name
p.object_visible = False
p.object_selectable = False
check('Exact-name arbitrary object can be hidden and locked', unrelated.hide_viewport and unrelated.hide_render and unrelated.hide_select)
p.object_visible = True
p.object_selectable = True
check('Exact-name arbitrary object restores', not unrelated.hide_viewport and not unrelated.hide_render and not unrelated.hide_select)
p.object_name = map_ob.name
map_ob['frelled_mapping_hidden'] = True
maps.visible(scene, map_ob)
p.object_visible = True
maps.visible(scene, map_ob)
check('Exact-name reveal overrides local map visibility', not map_ob.hide_get() and not map_ob.hide_render)
p.visible_maps = False
check('Group remains master over individual reveal', map_ob.hide_viewport and map_ob.hide_render)
p.visible_maps = True
map_ob.name = 'Renamed exact map'
check('Renaming object does not change ownership', cv.category(map_ob) == 'maps' and cc.target(p) is None)

# Save/reopen is deliberately before particle-runtime restore deletes the tagged fixture.
p.object_name = unrelated.name
p.object_visible = False
p.visible_maps = False
p.select_regions = False
saved = BASE/'Project/stage28.blend'
check('Viewer save uses maintained save route', saving.save_project(str(saved)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(saved), use_scripts=False)
scene = bpy.context.scene
p = scene.frelled_component_controls
check('Master and individual controls survive reopen', not p.visible_maps and not p.select_regions and
      p.object_name == 'Exact name .001' and scene.objects[p.object_name].hide_viewport)
cv.sync(scene)
p.visible_maps = True
p.object_visible = True
check('Restoring saved master preserves individual map choices', not scene.objects['Renamed exact map'].hide_viewport)

area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
rv3d = area.spaces.active.region_3d
p.object_name = 'Exact name .001'
scene.objects[p.object_name].hide_viewport = True
selected = {ob.name for ob in bpy.context.selected_objects}
rotation = tuple(rv3d.view_rotation)
with bpy.context.temp_override(area=area):
    check('Centre on hidden exact object runs', bpy.ops.frelled.component_centre() == {'FINISHED'})
check('Object centring preserves selection and orientation', selected == {ob.name for ob in bpy.context.selected_objects} and rotation == tuple(rv3d.view_rotation))
check('Centring reaches hidden object location', np.allclose(rv3d.view_location, (30,20,10)))
excluded = bpy.data.collections.new('Stage28 excluded collection')
scene.collection.children.link(excluded)
excluded_ob = bpy.data.objects.new('Stage28 excluded object', None)
excluded.objects.link(excluded_ob)
bpy.context.view_layer.layer_collection.children[excluded.name].exclude = True
bpy.context.view_layer.update()
p.object_name = excluded_ob.name
check('Excluded object is reported as invisible', not p.object_visible)
with bpy.context.temp_override(area=area):
    check('Excluded collection gives an explicit centring warning', bpy.ops.frelled.component_centre() == {'CANCELLED'})
p.object_name = 'Exact name .001'
scene.cursor.location = (7,8,9)
with bpy.context.temp_override(area=area):
    check('Centre on cursor runs', bpy.ops.frelled.component_centre(cursor=True) == {'FINISHED'})
region = next(r for r in area.regions if r.type == 'WINDOW')
with bpy.context.temp_override(area=area, region=region), patch.object(particle_clipping, 'update_view', return_value=False) as update_view:
    p.visible_particles = False
    particle_runtime.draw()
    check('GPU particle drawing obeys hidden group', not update_view.called)
    p.visible_particles = True
    particle_runtime.draw()
    check('GPU particle drawing resumes with group', update_view.called)

# An actual small render checks that the group gate affects image output.
for ob in scene.objects:
    ob.hide_render = True
owner = scene.objects['Stage28_001']
owner.hide_viewport = False
owner.hide_render = False
scene.frelled.show_fits = False
p.visible_regions = True
cam = scene.objects['Stage28 camera']
cam.location = (0,-8,0)
cam.rotation_euler = (Matrix.Rotation(np.pi/2, 4, 'X')).to_euler()
scene.camera = cam
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 8
scene.render.resolution_x = scene.render.resolution_y = 64
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'

def render_alpha(name):
    scene.render.filepath = str(BASE/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(scene.render.filepath, check_existing=False)
    values = np.array(im.pixels[:]).reshape(-1,4)
    result = float(values[:,3].max())
    bpy.data.images.remove(im)
    return result

shown = render_alpha('regions-shown')
p.visible_regions = False
hidden = render_alpha('regions-hidden')
check('Actual rendered output respects visibility', shown > .9 and hidden < .01)

viewer.unregister()
viewer.register()
viewer.unregister()
check('Registration cleanup and repeat registration', not hasattr(bpy.types.Scene, 'frelled_component_controls') and cv.changed not in bpy.app.handlers.depsgraph_update_post)
(BASE/'checks.json').write_text(json.dumps(checks, indent=2))
print('STAGE28_CHECKS_PASSED', len(checks), flush=True)
