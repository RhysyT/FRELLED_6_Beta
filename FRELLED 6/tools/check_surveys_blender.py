"""Survey Blender lifecycle, materials, UI and persisted pixel checks."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
from types import SimpleNamespace
import sys,json,time,copy,os
import bpy
import numpy as np
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/surveys')
RUN=Path(os.environ.get('FRELLED_SURVEY_CHECK_OUT',str(OUT))).resolve();RUN.mkdir(parents=True,exist_ok=True)
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import surveys as v, regions, mapping, survey_catalog, region_axes, map_layers
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True
report={}
def check(name,value):
    assert value,name
    report[name]=True
def choose(*owners):
    for ob in list(bpy.context.selected_objects):ob.select_set(False)
    for ob in owners:ob.select_set(True)
    bpy.context.view_layer.objects.active=owners[0] if owners else None
def counts():return {key:len(getattr(bpy.data,key)) for key in ('images','materials','objects','meshes')}
s.frelled.spectral_stretch=2
s.frelled_analysis.filepath=str(OUT/'source.fits')
p=s.frelled_mapping.survey;s.frelled_mapping.product='SURVEY';p.survey='DSS2';p.survey_format='BAND';p.survey_band='red'
a=regions.create(bpy.context,'Survey_001','CUBOID',(20,3,16),np.diag((40,6,32)))
result=json.loads((OUT/'fixture-result.json').read_text(encoding='utf-8'))
ob=v.build(s,a,result,v.settings(p));map_layers.initialize(s);v.update(s)
image=ob.data.materials[0].node_tree.nodes['Survey'].image
pixels=np.array(image.pixels[:]).reshape(result['grid']['height'],result['grid']['width'],4)
check('float_texture',image.is_float and image.packed_file is not None)
check('invalid_alpha',pixels[0,0,3]==0 and pixels[0,1,3]==1)
check('unclipped_texture',pixels[:,:,0].max()>1 and pixels[0,1,0]<0)
check('fits_orientation',pixels[0,1,0]<pixels[-1,-1,0])
check('quad_uv',np.allclose([x.uv[:] for x in ob.data.uv_layers.active.data],[(0,0),(1,0),(1,1),(0,1)]))
check('bounds',np.allclose([min(x.co.x for x in ob.data.vertices),max(x.co.x for x in ob.data.vertices)],[0,40]))
choose(a);p.survey_brightness=1.4;p.survey_contrast=.7;p.survey_display='TRANSPARENT';p.survey_opacity=.25;p.survey_palette='viridis'
nodes=ob.data.materials[0].node_tree.nodes
check('live_controls',abs(nodes['Brightness'].inputs['Scale'].default_value-1.4)<1e-5 and abs(nodes['Opacity'].inputs[1].default_value-.25)<1e-5)
check('palette',json.loads(ob['frelled_survey_appearance'])['palette']=='viridis')
s.frelled_analysis.hide=True;check('hide_independent',not ob.hide_get())
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',target='DSS2 Red',product_key='SURVEY')
check('visibility',ob.hide_get() and ob.hide_render)
bpy.ops.frelled.mapping_placeholder(action='SELECT')
check('select_reveals',not ob.hide_get() and ob.select_get() and a.select_get() and bpy.context.view_layer.objects.active==ob)
# Nonzero plane depth and stretch collapse/restore.
ob.location.y=1.5*s.frelled.spectral_stretch;s.frelled.spectral_stretch=5
check('stretch',ob.location.y==7.5)
s.frelled.spectral_stretch=0;check('zero_stretch',ob.location.y==0)
s.frelled.spectral_stretch=2;check('restore_stretch',ob.location.y==3)
a.name='Renamed survey owner';check('rename_pointer',ob.get('frelled_mapping_region')==a)
# Per-owner edits and multiple survey/band variants coexist.
b=regions.create(bpy.context,'Survey_002','CUBOID',(20,3,16),np.diag((40,6,32)))
other=v.build(s,b,result,v.settings(p));v.update(s);choose(b);p.survey_brightness=.8
check('appearance_selected_only',abs(nodes['Brightness'].inputs['Scale'].default_value-1.4)<1e-5)
choose(a)
result2=copy.deepcopy(result);result2['product']['variant']='DSS2 Blue'
blue=v.build(s,a,result2,v.settings(p));v.update(s)
check('variants',len(mapping.visibility_products(bpy.context))==2)
# Transaction failure on a later map must discard the first staged map too.
job=dict(scene=s,owners=[a,b],bounds=[region_axes.bounds(s,a),region_axes.bounds(s,b)],request=dict(source=str(OUT/'source.fits'),product=result['product']),appearance=v.settings(p))
bad=copy.deepcopy(result);bad['path']=str(OUT/'missing.fits')
before=counts()
try:v.commit(job,[result,bad])
except FileNotFoundError:pass
else:raise AssertionError('Expected staging failure')
check('rollback',counts()==before)
a.location.x+=1;bpy.context.view_layer.update()
try:v.commit(job,[result,result])
except ValueError:pass
else:raise AssertionError('Expected stale region rejection')
check('stale_region',counts()==before)
a.location.x-=1;bpy.context.view_layer.update()
v.commit(job,[result,result]);check('replace_exact_variant',len(v.objects(s))==3 and blue.name in s.objects)
ob=next(o for o in v.objects(s) if o.get('frelled_mapping_region')==a and o.get('frelled_mapping_variant')=='DSS2 Red')
# UI: each named survey offers its declared bands and no manual size field.
class Layout:
    emboss='NORMAL'
    def __init__(self):self.props=[]
    def row(self,**kw):return self
    column=split=grid_flow=row
    def prop(self,obj,name,**kw):getattr(obj,name);self.props.append(name)
    def prop_enum(self,obj,name,value,**kw):getattr(obj,name);self.props.append(name)
    def operator(self,*args,**kw):return SimpleNamespace()
    def label(self,**kw):pass
    def separator(self,**kw):pass
    def popover(self,**kw):pass
for key in survey_catalog.CATALOG:
    p.survey=key
    for band in survey_catalog.CATALOG[key]['bands']:
        p.survey_band=band;check('band_'+key+band,survey_catalog.product(p)['hips'].endswith('/'+band))
    for rgb in (True,False):
        p.survey_format='RGB' if rgb else 'BAND';layout=Layout()
        context=SimpleNamespace(scene=s,region=SimpleNamespace(width=440),preferences=bpy.context.preferences,
                                selected_objects=bpy.context.selected_objects,view_layer=bpy.context.view_layer)
        mapping.FRELLED_PT_mapping.draw(SimpleNamespace(layout=layout),context)
        check('ui_'+key+str(rgb),('survey_band' in layout.props)==(not rgb) and 'resolution' not in layout.props and 'dataset' not in layout.props)
p.survey='DSS2';p.survey_format='BAND';p.survey_band='red'
choose(a);v.action(bpy.context,'VISIBILITY');saved_image=ob.data.materials[0].node_tree.nodes['Survey'].image
snapshot=np.array(saved_image.pixels[:]);name=ob.name
check_save(filepath=str(RUN/'surveys.blend'))
bpy.ops.wm.open_mainfile(filepath=str(RUN/'surveys.blend'),load_ui=False)
s=bpy.context.scene;p=s.frelled_mapping.survey;ob=s.objects[name];a=ob.get('frelled_mapping_region')
check('reopen_owner',a.name=='Renamed survey owner')
check('reopen_hidden',ob.hide_get())
check('reopen_pixels',np.allclose(np.array(ob.data.materials[0].node_tree.nodes['Survey'].image.pixels[:]),snapshot,atol=1e-6))
choose(a);v.action(bpy.context,'SELECT');check('reopen_selection',ob.select_get())
# Native orphan hide/relink.
colls=list(a.users_collection)
for c in colls:c.objects.unlink(a)
v.update(s);check('orphan',ob.hide_render)
for c in colls:c.objects.link(a)
bpy.context.view_layer.update();v.update(s);check('restore_owner',not ob.hide_render)
# Render the scalar ramp with a neutral appearance, inspecting UV orientation.
for o in s.objects:o.hide_render=True
regions.collection(s).hide_render=True
v.apply_appearance(ob,dict(brightness=1,contrast=1,display='OPAQUE',opacity=1,palette='viridis'));ob.hide_render=False
camdata=bpy.data.cameras.new('Survey test camera');cam=bpy.data.objects.new('Survey test camera',camdata);s.collection.objects.link(cam)
cam.location=(20,-100,16);cam.rotation_euler=(Vector((20,0,16))-cam.location).to_track_quat('-Z','Y').to_euler();camdata.type='ORTHO';camdata.ortho_scale=45;s.camera=cam
s.render.engine='CYCLES';s.cycles.samples=4;s.render.resolution_x=700;s.render.resolution_y=560;s.render.resolution_percentage=100
s.view_settings.view_transform='Standard';s.render.filepath=str(RUN/'scalar.png');bpy.ops.render.render(write_still=True)
choose(a);v.action(bpy.context,'DELETE');check('delete_variant',not any(o.get('frelled_mapping_region')==a and o.get('frelled_mapping_variant')=='DSS2 Red' for o in v.objects(s)))
check('delete_other_survives',any(o.get('frelled_mapping_region')==a and o.get('frelled_mapping_variant')=='DSS2 Blue' for o in v.objects(s)))
regions.remove(a);check('owner_delete',not any(o.get('frelled_mapping_region')==a for o in v.objects(s)))
viewer.unregister();viewer.register();check('reregister',True)
(RUN/'blender-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SURVEY BLENDER',len(report),'PASSED')
