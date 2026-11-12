"""Colour-bar typography and exception-safe export isolation checks."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import (work_paths, figure_export, figure_capture, region_axes, regions,
                    map_legend, renzogram_legend, isosurface_legend, legend_typography, axes, figures)
OUT = work_paths.directory('Figure refinement checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
bpy.ops.wm.open_mainfile(filepath=str(work_paths.directory('Figure export checks')/'Project/figure-export.blend'), use_scripts=False)
scene = bpy.context.scene
target = scene.objects['Figure_001']
cam = figure_export.camera_for(scene, target)
checks = []

def check(label, value):
    assert value, label
    checks.append(label)
    print('PASS: '+label, flush=True)

def select(ob):
    for item in bpy.context.selected_objects: item.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

select(target)
bounds = region_axes.bounds(scene, target)
props = SimpleNamespace(palette='SINGLE', colour=(1,1,1), colour_range='REGION', reverse=False)
renzo = renzogram_legend.build(scene,target,scene.frelled_analysis.filepath,bounds,
                              {'REGION': [bounds[0][2],bounds[1][2]]},props)
iso = isosurface_legend.build(scene,target,dict(low=bounds[0],high=bounds[1],
                        surfaces=[(.01,),(.02,),(.03,)],units='Jy/beam'),props)
bars = [map_legend.collections(scene)[0],renzo,iso]
for coll in region_axes.collections(scene): axes.dispose(coll)
labels = [ob for coll in bars for ob in coll.objects if 'frelled_legend_label' in ob and ob.data.body]
before = [ob.data.size for ob in labels]
scene.frelled_mapping.axes.label_size = 1.7
check('Text size scales all three colour-bar families without region axes', all(abs(ob.data.size/old-1.7)<1e-4 for ob,old in zip(labels,before)))
titles = [ob for ob in labels if ob.get('frelled_legend_is_title')]
numbers = [ob for ob in labels if not ob.get('frelled_legend_is_title')]
before_titles, before_numbers = [ob.data.size for ob in titles], [ob.data.size for ob in numbers]
scene.frelled_image.title_size = 2
check('Title size scales only colour-bar titles', all(abs(ob.data.size/old-2)<1e-4 for ob,old in zip(titles,before_titles)) and before_numbers==[ob.data.size for ob in numbers])

def gap(coll):
    title = next(ob for ob in coll.objects if ob.get('frelled_legend_is_title'))
    numbers = [ob for ob in coll.objects if 'frelled_legend_label' in ob and ob.data.body and not ob.get('frelled_legend_is_title')]
    return title.location.x+min(v.x for v in axes.text_offsets(title))-max(ob.location.x+max(v.x for v in axes.text_offsets(ob)) for ob in numbers)

old_gaps = [gap(coll) for coll in bars]
scene.frelled_image.title_gap = 4
check('Measured colour-bar title gaps grow by the requested factor', all(old>0 and abs(gap(coll)/old-4)<1e-3 for coll,old in zip(bars,old_gaps)))
expected_gaps = [gap(coll) for coll in bars]
figures.load_font(scene, os.environ.get('FRELLED_TEST_FONT', 'C:/Windows/Fonts/arial.ttf'))
check('Font changes preserve the measured gaps for all three bar families',all(abs(gap(coll)-old)<1e-4 for coll,old in zip(bars,expected_gaps)))
other = regions.create(bpy.context,'Other_001','CUBOID',(200,30,50),np.diag([10,10,10]))
select(other)
before = [ob.data.size for ob in labels]
scene.frelled_mapping.axes.label_size = .8
check('Editing another region leaves existing bar text unchanged', before==[ob.data.size for ob in labels])
component = bpy.data.objects.new('Other annotation',None)
scene.collection.objects.link(component)
component['frelled_annotation_region'] = other
component.hide_set(True)
other.select_set(True)
layer2 = scene.view_layers.new('Visibility check')
other.hide_set(True,view_layer=layer2)

# A minimal tagged slice tests graph insertion and exact restoration without GPU access.
scene['frelled_dataset'] = 'capture-check'
mesh = bpy.data.meshes.new('FITS fixture')
ob = bpy.data.objects.new('FITS fixture',mesh)
scene.collection.objects.link(ob)
ob['frelled_owner'] = 'capture-check'
mat = bpy.data.materials.new('FITS fixture')
mat.use_nodes = True
mat['frelled_owner'] = 'capture-check'
mat['slice_index'] = 0
mesh.materials.append(mat)
def snapshot():
    return ([(o.name,o.hide_render,[(o.hide_get(view_layer=l),o.select_get(view_layer=l)) for l in scene.view_layers]) for o in (target,other,component)],
            [l.objects.active for l in scene.view_layers], len(mat.node_tree.nodes),len(mat.node_tree.links),len(bpy.data.node_groups))

check('Both export options default to enabled on existing cameras',cam.data.frelled_image.clip_fits and cam.data.frelled_image.hide_others)
before = snapshot()
try:
    with figure_capture.effects(bpy.context,cam):
        check('Other regions and their annotations hide in every view layer',all(o.hide_get(view_layer=l) for o in (other,component) for l in scene.view_layers))
        check('Only FITS material receives the temporary clipping group',len(mat.node_tree.nodes)==before[2]+1 and len(bpy.data.node_groups)==before[-1]+1)
        raise RuntimeError('Deliberate capture failure')
except RuntimeError as exc:
    assert str(exc)=='Deliberate capture failure'
check('Failure restores exact visibility, selection, active objects and material graph', snapshot()==before)
cam.data.frelled_image.clip_fits = cam.data.frelled_image.hide_others = False
with figure_capture.effects(bpy.context,cam):
    check('Disabling both options leaves the scene untouched', snapshot()==before)
check('Successful context exit also restores state', snapshot()==before)
(OUT/'checks.json').write_text(json.dumps(dict(success=True,count=len(checks),checks=checks),indent=2)+'\n')
