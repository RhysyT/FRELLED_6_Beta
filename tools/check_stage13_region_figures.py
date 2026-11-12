"""Region management visibility, real M33 maps and small component fixtures."""
from regression_paths import input_fits as check_input
import json
from pathlib import Path
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Region figures checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
import viewer
from viewer import (region_figures as management, region_annotations as ann, regions,
                    axes, analysis, maps, map_legend, flux_contours, surveys,
                    renzograms, renzogram_legend, isosurfaces, isosurface_legend,
                    segmentation, flux_sum, region_axes, query_markers, saving, project_folder,
                    jobs, modes, volumes)

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def select(*objects):
    for ob in list(bpy.context.selected_objects):
        ob.select_set(False)
    for ob in objects:
        ob.hide_set(False)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0] if objects else None

def hidden(ob):
    return ob.hide_render and all(ob.hide_get(view_layer=layer) for layer in scene.view_layers if ob.name in layer.objects)


def right_labels():
    entries = axes.layout(axes.model(scene),'XY',True,'XY')
    return [ob for ob in axes.collection(scene).objects if 'axes_label' in ob and ob['axes_label'] < len(entries)
            and entries[ob['axes_label']]['axis'] == 1 and entries[ob['axes_label']]['outward'][0] > .5]

def mesh(name, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata([(-1,0,-1),(1,0,-1),(1,0,1),(-1,0,1)], [], [(0,1,2,3)])
    ob = bpy.data.objects.new(name, data)
    scene.collection.objects.link(ob)
    if parent:
        ob['frelled_mapping_region'] = parent
    return ob

viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(REPO/'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=False)
exec(bpy.data.texts['FRELLED_startup.py'].as_string(), {})
scene = bpy.context.scene
project_folder.set_directory(scene, str(OUT/'Project'))
scene.frelled_analysis.filepath = str(check_input('M33.fits'))
assert analysis.redraw(scene), scene.frelled_analysis.status
shape = axes.model(scene)['shape']
nz,ny,nx = shape
owners, annotations = [], []
for i in range(3):
    centre = (nx*(.35+.15*i), nz/2, ny/2)
    ob = regions.create(bpy.context, f'Figures_{i+1:03}', 'CUBOID', centre, np.diag([10,10,10]))
    owners.append(ob)
    select(ob)
    regions.display(ob, 'WIRE')
    scene.cursor.location = centre
    scene.frelled_annotations.text = f'Region {i+1}'
    annotation = ann.add(bpy.context)
    annotation.scale = (3,3,3)
    annotations.append(annotation)
    if i < 2:
        region_axes.generate(bpy.context)
        for key in ('FLUX','PEAK'):
            maps.generate(bpy.context, key)
first, second, third = owners
check('Real M33 maps, colour bars, axes and annotations are owned by two regions',
      len(maps.objects(scene)) == 4 and len(map_legend.collections(scene)) == 4 and len(ann.objects(scene)) == 3)

# Small tagged component fixtures exercise each actual visibility updater without
# repeating unrelated scientific extraction or network downloads.
select(first)
contour_settings = scene.frelled_mapping.flux_contours
contour_settings.scaling = 'NORMALISED'
contour_settings.minimum, contour_settings.maximum, contour_settings.step = .2,.8,.3
flux_contours.generate(bpy.context,'FLUX_CONTOURS')
contour = flux_contours.objects(scene)[0]
survey = mesh('Survey fixture',first)
survey['frelled_survey'] = 'stage13-survey-fixture'
survey['frelled_map_plane'] = True
survey['frelled_map_depth'] = 0.
survey_image = bpy.data.images.new('Survey visibility fixture',width=2,height=2,alpha=True)
survey_image['frelled_survey_owner'] = survey['frelled_survey']
survey_image.pixels.foreach_set(np.ones(16,dtype='f4'));survey_image.update();survey_image.pack()
survey_appearance = surveys.settings(scene.frelled_mapping.survey)
survey.data.materials.append(surveys.material(survey_image,survey['frelled_survey'],True,survey_appearance))
surveys.apply_appearance(survey,survey_appearance)
ranges = {'GLOBAL':[0,5], 'REGION':[0,5]}
renzo = renzograms.build(scene, first, ranges,
                        dict(channels=[(1, [(np.array([[1,1],[2,2]]),False)])],
                             minimum=0,maximum=1,level=.5,units='Jy/beam'), [])
renzo_legend = renzogram_legend.build(scene, first, scene.frelled_analysis.filepath,
                                    [[0,0,0],[10,10,5]], ranges, scene.frelled_mapping.renzogram)
vertices = np.array([[0,0,0],[2,0,0],[1,1,2]],dtype=float)
faces = np.array([[0,1,2]],dtype=int)
iso = isosurfaces.build(scene, first, .5, vertices, faces, [0,1], {}, [], 0, 1)
iso_legend = isosurface_legend.build(scene,first,dict(low=[0,0,0],high=[10,10,5],
    surfaces=[(.5,vertices,faces)],units='Jy/beam'),scene.frelled_mapping.isosurfaces)
segment = segmentation.build(scene,first,1,vertices,faces,[],{})
cloud = flux_sum.build(scene,first,np.array([[1,1,1],[2,2,2]]),{})
query = bpy.data.collections.new('Catalogue fixture')
query['frelled_query_objects'] = True
query['frelled_query_region'] = first
scene.collection.children.link(query)
marker = mesh('Catalogue marker fixture')
scene.collection.objects.unlink(marker)
query.objects.link(marker)
marker['frelled_query_marker'] = True
label_data = bpy.data.curves.new('Catalogue label fixture','FONT')
label = bpy.data.objects.new('Catalogue label fixture',label_data)
query.objects.link(label)
label['frelled_query_label'] = True
unrelated = mesh('Unrelated user object')
main = axes.collection(scene)
scene.view_layers.new('Second view layer')
for layer in scene.view_layers:
    layer.update()
management.refresh(scene)
del annotations[0]['frelled_annotation_hidden']
annotations[0].hide_set(True,view_layer=scene.view_layers[-1])
ann.sync_orphans(scene)
check('Older annotation visibility migrates from a hidden secondary view layer',
      annotations[0]['frelled_annotation_hidden'] and hidden(annotations[0]))
annotations[0]['frelled_annotation_hidden'] = False
ann.visible(scene,annotations[0])

check('Legacy tooltips are verbatim', management.DESCRIPTIONS == {
    'FOCUS':'Hide all unselected regions and their components',
    'HIDE':'Hide the currently selected region and all its components',
    'REVEAL':'Reveal all regions and their components'})
select()
before = [(ob.name,ob.hide_render) for ob in scene.objects]
check('Focus and Hide with no selected regions leave visibility unchanged',
      management.action(bpy.context,'FOCUS') == 0 and management.action(bpy.context,'HIDE') == 0 and
      before == [(ob.name,ob.hide_render) for ob in scene.objects])
annotations[0].hide_set(True)
select(first,third,annotations[1])
assert bpy.ops.frelled.region_figures(action='FOCUS') == {'FINISHED'}
second_parts,_ = management.components(scene,{second})
check('Focus hides every unselected region and component in all view layers and renders', hidden(second) and all(hidden(ob) for ob in second_parts))
check('Focus preserves selected regions and ignores selected components of other owners',
      not first.hide_render and not third.hide_render and annotations[1].hide_render)
check('Focus preserves native annotation hiding under a selected region',annotations[0].hide_get())
annotations[0].hide_set(False)
check('Focus leaves main axes and unrelated Blender objects unchanged', not unrelated.hide_render and any(not ob.hide_render for ob in main.objects))
management.refresh(scene)
check('Runtime and appearance refresh do not reveal focused-out maps', all(hidden(ob) for ob in second_parts))
select(first,third)
assert bpy.ops.frelled.region_figures(action='HIDE') == {'FINISHED'}
first_parts,_ = management.components(scene,{first})
check('Hide accepts multiple regions and hides every owned component', all(hidden(ob) for ob in (*first_parts,first,third,annotations[2])))
for name, ob in [('contours',contour),('survey',survey),('renzogram',renzo),('isosurface',iso),
                 ('segmentation',segment),('flux voxels',cloud),('catalogue marker',marker),('catalogue label',label)]:
    check('Hidden owner survives '+name+' visibility refresh', hidden(ob))
check('Hidden owner suppresses all legend families', not isosurface_legend.visible(scene,iso_legend) and
      not renzogram_legend.visible(scene,renzo_legend) and
      all(not map_legend.visible(scene,c) for c in map_legend.collections(scene)))
check('Hiding every colour bar restores the main right-hand axes labels',
      bool(right_labels()) and all(not ob.hide_render for ob in right_labels()))
select(first)
scene.cursor.location = first.location
added = ann.add(bpy.context)
check('New annotations inherit the owning region hide state', hidden(added))
# Direct map visibility controls cannot bypass a region hidden for figures.
for ob in maps.objects(scene):
    ob['frelled_mapping_hidden'] = False
maps.update(scene)
check('Individual map visibility cannot override hidden parent', all(hidden(ob) for ob in maps.objects(scene)))
scene.frelled_annotations.hidden = True
annotations[0]['frelled_annotation_hidden'] = True
for ob in (contour,survey,renzo,iso,segment,cloud,*maps.objects(scene)):
    ob['frelled_mapping_hidden'] = True
query['frelled_query_hidden'] = query['frelled_query_labels_hidden'] = True
for coll in (*region_axes.collections(scene),renzo_legend,iso_legend):
    coll['frelled_mapping_hidden'] = True
select()
assert bpy.ops.frelled.region_figures(action='REVEAL') == {'FINISHED'}
check('Reveal works without selection and restores all region bodies and annotations',
      all(not ob.hide_render and not ob.hide_get() for ob in (*owners,*ann.objects(scene))))
check('Reveal clears individual map, axes, catalogue and annotation hide switches',
      all(not ob.get('frelled_mapping_hidden') for ob in (contour,survey,renzo,iso,segment,cloud,*maps.objects(scene))) and
      not query.get('frelled_query_hidden') and not query.get('frelled_query_labels_hidden') and
      not scene.frelled_annotations.hidden and not annotations[0]['frelled_annotation_hidden'])
check('Revealed component families are visible after refresh', all(not ob.hide_render for ob in (contour,survey,renzo,iso,segment,cloud,marker,label,*maps.objects(scene))))
check('Reveal retains normal legend precedence', isosurface_legend.visible(scene,iso_legend) and
      not renzogram_legend.visible(scene,renzo_legend) and all(hidden(ob) for ob in renzo_legend.objects))
check('Revealed colour bars replace main right-hand axes labels again',
      all(ob.hide_render for ob in right_labels()))

# One actual preview slice supplies the manifest needed by channel filtering.
figures_before = ({ob.as_pointer() for ob in maps.objects(scene)},
                  {ob.as_pointer() for ob in ann.objects(scene)})
scene['frelled_mode'] = '2D'
scene['frelled_projection'] = 'XY'
scene.frelled.filepath = scene.frelled_analysis.filepath
scene.frelled.show_fits = True
area = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
region = next(region for region in area.regions if region.type == 'WINDOW')
with bpy.context.temp_override(area=area, region=region):
    bpy.ops.view3d.view_axis(type='FRONT')
    jobs.start_job(scene, 'preview')
deadline = time.monotonic()+60
while jobs.active or modes.active_build:
    assert time.monotonic()<deadline, 'Slice preview timed out'
    jobs.poll_job();modes.poll();time.sleep(.005)
check('Real slice preview loads before visibility checks',
      bool(scene.get('frelled_dataset')) and modes.ready(scene,'2D'))
manifest = modes.manifest(scene)
check('Slice fixture has one real image at the central original channel',
      set(manifest['projections']) == {'XY'} and manifest['indices']['XY'] == [(nz-1)//2]
      and len(manifest['projections']['XY']) == 1 and Path(manifest['projections']['XY'][0]).is_file())
third.location.y += 1000
bpy.context.view_layer.update()
select()
management.action(bpy.context,'REVEAL')
check('Reveal keeps automatic slice filtering for non-crossing region bodies', third.hide_render and not first.hide_render)
select(first)
management.action(bpy.context,'HIDE')
regions.update_visibility(scene)
check('Management hide overrides automatic slice and selection reveal', hidden(first))
volumes.structural(scene, 'remove')
scene['frelled_mode'] = '3D'
third.location.y -= 1000
figures_after = ({ob.as_pointer() for ob in maps.objects(scene)},
                 {ob.as_pointer() for ob in ann.objects(scene)})
assert figures_after == figures_before, (figures_before, figures_after)
check('Removing the preview retains region maps and annotations',
      not scene.get('frelled_dataset') and not volumes.entries(scene))
management.action(bpy.context,'REVEAL')

# Isolate actual rendered annotations for a numerical viewport/render comparison.
for ob in scene.objects:
    ob.hide_render = True
for i, ob in enumerate(annotations[:2]):
    ob.hide_render = False
    ob.data.body = 'Region '+str(i+1)
    ob.location = (i*20,0,0)
camera_data = bpy.data.cameras.new('Management check camera')
camera = bpy.data.objects.new('Management check camera',camera_data)
scene.collection.objects.link(camera)
camera.location = (10,-60,1)
camera.rotation_euler = (Vector((10,0,1))-camera.location).to_track_quat('-Z','Y').to_euler()
camera_data.type = 'ORTHO'; camera_data.ortho_scale = 45
scene.camera = camera
scene.render.resolution_x, scene.render.resolution_y = 640,240
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
from PIL import Image
for state in ('before','after'):
    if state == 'after':
        # Apply real operation, then isolate its annotation visibility for render.
        select(first)
        management.action(bpy.context,'HIDE')
        for ob in scene.objects:
            if ob not in annotations[:2]:
                ob.hide_render = True
    scene.render.filepath = str(OUT/f'render-{state}.png')
    bpy.ops.render.render(write_still=True)
    pixels = np.asarray(Image.open(scene.render.filepath).convert('RGB'))
    counts = [(pixels[:,a:b,1] > 100).sum() for a,b in ((0,320),(320,640))]
    if state == 'before':
        check('Baseline render includes both region annotations', all(count > 50 for count in counts))
    else:
        check('Hidden annotation disappears from rendering while other region remains',counts[0] == 0 and counts[1] > 50)
management.action(bpy.context,'REVEAL')
for ob in annotations:
    ob.location = ob['frelled_annotation_region'].location
select(second)
management.action(bpy.context,'HIDE')
saved = OUT/'Project/region-figures.blend'
assert saving.save_project(str(saved), show_save_modified_images_dialog=False) == {'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(saved),use_scripts=False)
scene = bpy.context.scene
surveys.update(scene)
management.refresh(scene)
second = scene.objects['Figures_002']
parts,_ = management.components(scene,{second})
check('Save/reopen retains region hide state and component visibility', regions.figure_hidden(second) and hidden(second) and all(hidden(ob) for ob in parts))
management.action(bpy.context,'REVEAL')
viewer.unregister()
viewer.register()
check('Management operator and panel re-register cleanly', hasattr(bpy.types,'FRELLED_PT_region_figures'))
(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
