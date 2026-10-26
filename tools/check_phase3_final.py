"""Final Phase 3 side labels, empty animation field and help-content checks."""
from regression_paths import input_fits as check_input
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT=work_paths.directory('Phase3 final checks')
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import axes,analysis,regions,region_axes,project_folder,display_animation,catalogue_help,panel_help,saving

checks=[]
def check(label,value):
    assert value,label
    checks.append(label)
    print('PASS: '+label,flush=True)

def select(*objects):
    for ob in bpy.context.selected_objects:ob.select_set(False)
    for ob in objects:ob.select_set(True)
    bpy.context.view_layer.objects.active=objects[0] if objects else None

def lines(coll):
    return {ob['axes_part']:[[tuple(p.co) for p in spline.points] for spline in ob.data.splines]
            for ob in coll.objects if 'axes_part' in ob}

viewer.register()
scene=bpy.context.scene;scene['frelled_viewer']=True
project_folder.set_directory(scene,str(OUT/'Project'))
scene.frelled_analysis.filepath=str(check_input('M33.fits'))
check('M33 main axes draw',analysis.redraw(scene))
a=regions.create(bpy.context,'Final_001','CUBOID',(150,80,135),np.diag((120,80,100)))
b=regions.create(bpy.context,'Final_002','CUBOID',(110,70,100),np.diag((50,40,60)))
views=[('XY',True,(0,-1,0),(1,0,0),(0,0,1)),('XY',False,(0,1,0),(-1,0,0),(0,0,1)),
       ('XZ',True,(0,0,-1),(1,0,0),(0,-1,0)),('XZ',False,(0,0,1),(1,0,0),(0,1,0)),
       ('ZY',True,(-1,0,0),(0,-1,0),(0,0,1)),('ZY',False,(1,0,0),(0,1,0),(0,0,1))]
for mode in ('WCS','PHYSICAL'):
    scene.frelled_mapping.axes.coordinate_mode=mode
    scene.frelled_mapping.axes.distance=.84
    select(a,b);region_axes.generate(bpy.context);select(a)
    coll=next(v for v in region_axes.collections(scene) if v['frelled_mapping_region']==a)
    other=next(v for v in region_axes.collections(scene) if v['frelled_mapping_region']==b)
    science=json.loads(coll['frelled_region_axes_model'])
    for projection,negative,direction,right,up in views:
        label=mode+' '+projection+(' negative' if negative else ' positive')
        scene.frelled_image.bottom_left=False
        axes.set_view(scene,Vector(direction))
        with patch.object(axes,'capture_view'):
            result=bpy.ops.frelled.redraw_axes()
        check(label+' redraw selects correct orientation',result=={'FINISHED'} and json.loads(coll['frelled_region_axes_layout'])==[projection,negative])
        entries=axes.layout(science,projection,negative,projection)
        before=lines(coll)
        titles={ob['axes_label']:ob.hide_render for ob in coll.objects
                if 'axes_label' in ob and ob['axes_label']<len(entries) and entries[ob['axes_label']]['title']}
        scene.frelled_image.bottom_left=True
        upper_right=[];bottom_left=[]
        for ob in coll.objects:
            index=ob.get('axes_label')
            if index is None or index>=len(entries):continue
            item=entries[index]
            if item['title'] or item['axis']==axes.NORMAL[projection]:continue
            outward=Vector(item['outward'])
            (upper_right if outward.dot(Vector(right))>.5 or outward.dot(Vector(up))>.5 else bottom_left).append(ob)
        check(label+' hides top/right numbers in viewport and render',bool(upper_right) and all(ob.hide_get() and ob.hide_render for ob in upper_right))
        check(label+' retains bottom/left numbers',bool(bottom_left) and all(not ob.hide_get() and not ob.hide_render for ob in bottom_left))
        check(label+' retains ticks, box and titles',lines(coll)==before and all(next(ob for ob in coll.objects if ob.get('axes_label')==index).hide_render==hidden for index,hidden in titles.items()))
        with patch.object(axes,'capture_view'):bpy.ops.frelled.redraw_axes()
        check(label+' checked state survives redraw',all(ob.hide_render for ob in upper_right))
        scene.frelled_image.bottom_left=False
        check(label+' disabling restores both sides',all(not ob.hide_get() and not ob.hide_render for ob in upper_right+bottom_left))
    check(mode+' selected redraw leaves other region in default XY','frelled_region_axes_layout' not in other)
    check(mode+' original science model retained',json.loads(coll['frelled_region_axes_model'])==science)

props=scene.frelled_display_animation
check('Animation package field starts empty',props.package=='')
reports=[]
with patch.object(display_animation,'start',side_effect=AssertionError('Empty package must not start a worker')):
    result=display_animation.FRELLED_OT_run_display_animation.execute(
        SimpleNamespace(report=lambda level,message:reports.append(message)),bpy.context)
check('Empty package reports the normal missing-setup error',result=={'CANCELLED'} and reports==['Prepare or open an animation first.'])
check('No placeholder value enters animation operations',props.package=='' and display_animation.active is None)

pages={key:value for key,value in panel_help.PAGES.items() if key.startswith('figures_')}
for key,(title,filename) in pages.items():
    blocks=catalogue_help.read_section(filename,detail_headings=True)
    check(title+' help loads completed content',bool(blocks) and not any('PLACEHOLDER' in text for kind,text in blocks))

scene.frelled_image.bottom_left=True
check('Final fixture saved through project saver',saving.save_project(str(OUT/'Project/final-checks.blend'))=={'FINISHED'})
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks),checks=checks),indent=2))
print(f'{len(checks)} checks passed. Evidence: {OUT}',flush=True)
