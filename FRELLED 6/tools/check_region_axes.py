from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from regression_paths import setup_project as check_setup_project
from pathlib import Path
import sys, json, math
import bpy
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/region-axes'); OUT.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import regions, region_axes as ra, coordinates, axes, analysis
viewer.register();check_setup_project(); s=bpy.context.scene; s['frelled_viewer']=True
report={}
def check(name, value):
    assert value, name
    report[name]=True
s.frelled.spectral_stretch=2
s.frelled_analysis.filepath=str(check_input('M33.fits'))
s.frelled_mapping.product='AXES'
for ob in list(bpy.context.selected_objects): ob.select_set(False)
a=regions.create(bpy.context,'TestRegion_001','CUBOID',(150,80,135),np.diag((120,80,100)))
a.rotation_euler.y=.2; bpy.context.view_layer.update()
expected=ra.bounds(s,a)
check('generate_operator', bpy.ops.frelled.mapping_placeholder(action='GENERATE')=={'FINISHED'})
coll=ra.collections(s)[0]; model=json.loads(coll['frelled_region_axes_model'])
check('bounds',np.allclose(model['shape'],(np.array(expected[1])-expected[0])[::-1]))
source=coordinates.Source(s.frelled_analysis.filepath,s.frelled_analysis.rest_frequency)
for edge in model['projections']['XY']['edges']:
    for tick in edge['ticks']:
        value=source.evaluate([np.array(tick['anchor'])-coordinates.OFFSETS['XY']])[0,edge['coordinate']]
        delta=value-tick['value']
        if edge['coordinate']==0: delta=(delta+180)%360-180
        check('tick_'+str(len(report)),abs(delta)<edge['step']*1e-4)
check('owner_pointers',all(ob.get('frelled_mapping_region')==a for ob in coll.objects))
box=next(ob for ob in coll.objects if ob.get('axes_part')=='box')
old=np.array([p.co[:] for sp in box.data.splines for p in sp.points])
s.frelled.spectral_stretch=5
new=np.array([p.co[:] for sp in box.data.splines for p in sp.points])
check('stretch_geometry',np.allclose(new[:,1],old[:,1]*2.5) and np.allclose(new[:,[0,2]],old[:,[0,2]]))
check('global_axes_generate',analysis.redraw(s))
s.frelled_analysis.hide=True
check('independent_hide',not any(ob.hide_get() for ob in coll.objects))
check('global_hidden',all(ob.hide_get() for ob in axes.collection(s).objects))
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',target='Axes')
check('region_hide',all(ob.hide_get() and ob.hide_render for ob in coll.objects))
s.frelled.spectral_stretch=0
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',target='Axes')
check('zero_spectral_hidden',next(ob for ob in coll.objects if ob.get('axes_part')=='spectral_ticks').hide_get())
from types import SimpleNamespace
from viewer import mapping
class VisibilityLayout:
    def __init__(self): self.buttons=[]
    def row(self,**kw): return self
    column=split=row
    def label(self,**kw): pass
    def operator(self,*args,**kw): self.buttons.append(kw); return SimpleNamespace()
layout=VisibilityLayout();mapping.draw_visibility(layout,bpy.context)
check('zero_visibility_icon',layout.buttons[0]['icon']=='HIDE_OFF')
s.frelled.spectral_stretch=2
check('zero_restore' ,not any(ob.hide_get() for ob in coll.objects))
width=box.data.bevel_depth;s.frelled_mapping.axes.line_width=.2
check('live_width',abs(box.data.bevel_depth-width*2)<1e-5)
s.frelled_mapping.axes.axes_colour=(.3,.6,.9)
check('live_colour',np.allclose(box.data.materials[0].diffuse_color[:3],(.3,.6,.9)))
label=next(ob for ob in coll.objects if 'axes_label' in ob); size=label.data.size
s.frelled_mapping.axes.label_size=1.4
check('live_text',abs(label.data.size-size*1.4)<1e-5)
rot=label.rotation_quaternion.copy();s['frelled_projection']='ZY';ra.update(s)
check('fixed_orientation',label.rotation_quaternion==rot)
a.name='Renamed region'
check('rename_membership',coll.get('frelled_mapping_region')==a)
# A failure after staging one selected owner must preserve all existing maps.
b=regions.create(bpy.context,'ZZInvalid_001','CUBOID',(10,10,10),np.diag((2,2,2)))
b.scale.x=0;a.select_set(True);b.select_set(True);bpy.context.view_layer.update()
before=set(bpy.data.objects); before_col=set(ra.collections(s))
try:ra.generate(bpy.context)
except ValueError:pass
else:raise AssertionError('expected invalid bounds')
check('transaction_rollback',set(bpy.data.objects)==before and set(ra.collections(s))==before_col)
regions.remove(b);a.select_set(True)
# Successful multi-region generation, selection-scoped appearance and replacement.
b=regions.create(bpy.context,'Second_001','SPHERE',(180,70,160),np.diag((30,20,40)))
a.select_set(True);b.select_set(True)
ra.generate(bpy.context)
check('multiple_generate',len(ra.collections(s))==2)
coll=next(c for c in ra.collections(s) if c.get('frelled_mapping_region')==a)
other=next(c for c in ra.collections(s) if c.get('frelled_mapping_region')==b)
a.select_set(False);b.select_set(True)
previous=list(coll['frelled_axes_appearance'])
s.frelled_mapping.axes.axes_colour=(1,.2,.1)
check('selected_appearance',list(coll['frelled_axes_appearance'])==previous and np.allclose(other['frelled_axes_appearance'][2:],(1,.2,.1)))
s.frelled_analysis.convention='PIXELS'
ra.generate(bpy.context)
check('replace_only_selected',len(ra.collections(s))==2 and coll in ra.collections(s))
other=next(c for c in ra.collections(s) if c.get('frelled_mapping_region')==b)
check('pixel_mode',json.loads(other['frelled_region_axes_model'])['titles']==['X [pixels]','Y [pixels]','Z [pixels]'])
# Mixed visibility shows all. Select reveals maps and keeps owners.
coll['frelled_mapping_hidden']=True;ra.draw(s,coll);a.select_set(True)
ra.action(bpy.context,'VISIBILITY')
check('mixed_visibility_show',not any(c.get('frelled_mapping_hidden',False) for c in ra.collections(s)))
# Native unlink/relink models owner disappearing and returning through undo.
owner_collections=list(b.users_collection)
for c in owner_collections:c.objects.unlink(b)
ra.sync_orphans(s)
check('orphan_hidden',all(ob.hide_get() and ob.hide_render for ob in other.objects))
for c in owner_collections:c.objects.link(b)
bpy.context.view_layer.update();ra.sync_orphans(s)
check('orphan_return',not any(ob.hide_get() for ob in other.objects))
regions.remove(b);a.select_set(True)
s.frelled_analysis.convention='DEFAULT'
# Tiny WCS patch (sub-milliarcsecond) remains sexagesimal with distinct labels.
small=coordinates.build_model(s.frelled_analysis.filepath,bounds=([150,135,30],[150.00001,135.00001,31]),projections=('XY',))
for axis in (0,1):
    edge=next(e for e in small['projections']['XY']['edges'] if e['axis']==axis)
    labels=[t['label'] for t in edge['ticks'] if t['major']]
    check('tiny_labels_'+str(axis),len(labels)>1 and len(set(labels))==len(labels) and all(':' in x for x in labels))
bpy.ops.frelled.mapping_placeholder(action='SELECT')
check('select',all(ob.select_get() for ob in coll.objects) and a.select_get() and bpy.context.view_layer.objects.active in list(coll.objects))
# Persist and reload pointer ownership, hidden state, geometry and controls.
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',target='Axes')
check_save(filepath=str(OUT/'axes.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'axes.blend'),load_ui=False)
s=bpy.context.scene;coll=ra.collections(s)[0];a=coll.get('frelled_mapping_region')
check('reopen_owner',a.name=='Renamed region' and all(ob.get('frelled_mapping_region')==a for ob in coll.objects))
check('reopen_hidden',all(ob.hide_get() for ob in coll.objects))
for ob in s.objects:ob.select_set(False)
a.select_set(True)
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',target='Axes')
# Render fixed front/XY axes, excluding factory objects and region wire.
for ob in s.objects:
    if ob not in list(coll.objects):ob.hide_render=True
regions.collection(s).hide_render=True
cam_data=bpy.data.cameras.new('Check camera');cam=bpy.data.objects.new('Check camera',cam_data);s.collection.objects.link(cam)
cam.location=(150,-500,135);cam.rotation_euler=(Vector((150,80,135))-cam.location).to_track_quat('-Z','Y').to_euler()
cam_data.type='ORTHO';cam_data.ortho_scale=230;s.camera=cam
s.render.engine='CYCLES';s.cycles.samples=8;s.render.resolution_x=1000;s.render.resolution_y=800;s.render.resolution_percentage=100
s.world.color=(.04,.04,.04);s.render.filepath=str(OUT/'xy.png');bpy.ops.render.render(write_still=True)
bpy.ops.frelled.mapping_placeholder(action='DELETE')
check('delete_owned',not ra.collections(s) and axes.collection(s) is not None and a.name in s.objects)
ra.generate(bpy.context);regions.remove(a)
check('region_delete_cleanup',not ra.collections(s))
viewer.unregister();viewer.register();check('reregister',True)
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('REGION AXES CHECKS',len(report),'PASSED')

