"""Offline regression checks for survey/axes UX refinements."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
from types import SimpleNamespace
import sys, json, copy
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=check_work('viewer-checks/mapping-refinements');OUT.mkdir(parents=True,exist_ok=True)
FIX=check_work('viewer-checks/surveys')
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import surveys as v, regions, region_axes, axes, coordinates, mapping, map_layers
viewer.register();check_setup_project();s=bpy.context.scene;s['frelled_viewer']=True
report={}
def check(name,value):
    assert value,name
    report[name]=True
def choose(*owners):
    for ob in list(bpy.context.selected_objects):ob.select_set(False)
    for ob in owners:ob.select_set(True)
    bpy.context.view_layer.objects.active=owners[0] if owners else None
def create(name,shape='CUBOID'):
    return regions.create(bpy.context,name,shape,(20,3,16),np.diag((40,6,32)))
s.frelled.spectral_stretch=2;s.frelled_regions.display='SOLID'
s.frelled_analysis.filepath=str(FIX/'source.fits')
p=s.frelled_mapping.survey;p.survey='DSS2';p.survey_format='BAND';p.survey_band='red'
a=create('Test_001');b=create('Test_002');c=create('Test_003');whole=create('WholeCube_001','WHOLE_CUBE')
check('whole_cube_wire',whole.display_type=='WIRE')
check('ordinary_region_solid',a.display_type=='SOLID')
result=json.loads((FIX/'fixture-result.json').read_text(encoding='utf-8'))
job=dict(scene=s,owners=[a,b],bounds=[region_axes.bounds(s,o) for o in (a,b)],request=dict(source=str(FIX/'source.fits'),product=result['product']),appearance=v.settings(p))
bad=copy.deepcopy(result);bad['path']=str(OUT/'missing.fits')
try:v.commit(job,[result,bad])
except FileNotFoundError:pass
else:raise AssertionError('Expected staging failure')
check('failed_generation_preserves_display',a.display_type==b.display_type=='SOLID' and not v.objects(s))
v.commit(job,[result,result])
check('all_requested_regions_wire',a.display_type==b.display_type=='WIRE')
check('unrelated_region_unchanged',c.display_type=='SOLID')
red=next(o for o in v.objects(s) if o.get('frelled_mapping_region')==a)
hi=job['bounds'][0][1][2]
check('rear_boundary',red.location.y==hi*2)
blue_result=copy.deepcopy(result);blue_result['product']['variant']='DSS2 Blue'
blue=v.build(s,a,blue_result,v.settings(p));map_layers.initialize(s);v.update(s)
check('survey_spacing',abs(red.location.y-blue.location.y)==1)
contour=bpy.data.objects.new('Future contour fixture',None);s.collection.objects.link(contour)
contour['frelled_mapping_product']='CONTOURS';contour['frelled_mapping_region']=a
contour['frelled_map_plane']=True;contour['frelled_map_depth']=hi
prior=[red.location.y,blue.location.y]
map_layers.initialize(s)
check('new_map_preserves_existing_placements',[red.location.y,blue.location.y]==prior and contour.location.y not in prior)
positions=[red.location.y,blue.location.y,contour.location.y]
for stretch in (5,0,2):
    s.frelled.spectral_stretch=stretch
    check('stretch_'+str(stretch),np.allclose([red.location.y,blue.location.y,contour.location.y],np.array(positions)*stretch/2))
for key in ('AXES','RENZOGRAM','ISOSURFACES'):
    ob=bpy.data.objects.new(key,None);s.collection.objects.link(ob)
    ob['frelled_mapping_product']=key;ob['frelled_map_plane']=True;ob['frelled_mapping_region']=a
    ob.location.y=-17;map_layers.initialize(s);check('in_place_'+key,ob.location.y==-17)
    bpy.data.objects.remove(ob,do_unlink=True)
del red['frelled_map_plane'];del red['frelled_map_depth'];red['frelled_survey_depth']=0
position=red.location.y
v.update(s);check('old_survey_migration',red['frelled_map_depth']==result['grid']['bounds'][1][2] and red.location.y==position)
choose(a);s.frelled_mapping.product='SURVEY'
bpy.ops.frelled.mapping_placeholder(action='VISIBILITY',target='DSS2 Red',product_key='SURVEY')
s.frelled_mapping.product='AXES'
check('axes_generate_after_survey',bpy.ops.frelled.mapping_placeholder(action='GENERATE',target='DSS2 Red',product_key='SURVEY')=={'FINISHED'} and len(region_axes.collections(s))==1)
check('region_axes_locked_by_default',all(o.hide_select for o in region_axes.collections(s)[0].objects))
bpy.ops.frelled.mapping_placeholder(action='SELECT')
check('region_axes_select_temporarily_unlocks',all(not o.hide_select for o in region_axes.collections(s)[0].objects))
check('axes_delete_after_survey',bpy.ops.frelled.mapping_placeholder(action='DELETE',target='DSS2 Red',product_key='SURVEY')=={'FINISHED'} and not region_axes.collections(s) and len(v.objects(s))==3)
# Conversely, retained axes metadata must not redirect the survey dropdown.
s.frelled_mapping.product='SURVEY';calls=[];original=v.start
v.start=lambda context:calls.append(context.scene)
try:bpy.ops.frelled.mapping_placeholder(action='GENERATE',target='Axes',product_key='AXES')
finally:v.start=original
check('survey_generate_after_axes',calls==[s])
bpy.ops.frelled.mapping_placeholder(action='DELETE',target='Axes',product_key='AXES')
check('survey_delete_uses_current_band',len(v.objects(s))==2 and blue.name in s.objects and not any(o.get('frelled_mapping_region')==a and o.get('frelled_mapping_variant')=='DSS2 Red' for o in v.objects(s)))
red=v.build(s,a,result,v.settings(p));v.update(s)
science=coordinates.build_model(str(FIX/'source.fits'),s.frelled_analysis.rest_frequency,s.frelled_analysis.convention,s.frelled_analysis.sky)
axes.commit(s,science);main=axes.collection(s)
check('main_axes_locked',all(o.hide_select for o in main.objects))
for o in main.objects:o.hide_select=False
del main['frelled_selection_default'];axes.update(s)
check('saved_main_axes_migration',all(o.hide_select for o in main.objects))
first=main.objects[0];first.hide_select=False;axes.update(s)
check('deliberate_unlock_preserved',not first.hide_select)
class Layout:
    emboss='NORMAL'
    def __init__(self):self.buttons=[]
    def row(self,**kw):return self
    column=split=grid_flow=row
    def prop(self,*args,**kw):pass
    prop_enum=prop
    def operator(self,*args,**kw):
        op=SimpleNamespace();self.buttons.append((kw.get('text'),op));return op
    def label(self,**kw):pass
    def separator(self,**kw):pass
    def popover(self,**kw):pass
def buttons():
    layout=Layout();ctx=SimpleNamespace(scene=s,region=SimpleNamespace(width=440),preferences=bpy.context.preferences,selected_objects=bpy.context.selected_objects,view_layer=bpy.context.view_layer)
    mapping.FRELLED_PT_mapping.draw(SimpleNamespace(layout=layout),ctx)
    return layout.buttons
choose(a);check('clear_button_multiple',any(t=='Clear all surveys' for t,o in buttons()))
choose(b);check('clear_button_absent_single',not any(t=='Clear all surveys' for t,o in buttons()))
choose(a,b);check('clear_button_multiple_owners',any(t=='Clear all surveys' for t,o in buttons()))
check('clear_tooltip',mapping.FRELLED_OT_mapping_placeholder.description(bpy.context,SimpleNamespace(action='CLEAR_SURVEYS',target='',product_key=''))=='Delete all external survey images for the selected object')
choose(a);s.frelled_mapping.product='AXES';region_axes.generate(bpy.context)
bpy.ops.frelled.mapping_placeholder(action='CLEAR_SURVEYS')
check('clear_selected_only',len(v.objects(s))==1 and v.objects(s)[0].get('frelled_mapping_region')==b)
check('clear_keeps_axes',len(region_axes.collections(s))==1 and axes.collection(s)==main)
check('clear_button_disappears',not any(t=='Clear all surveys' for t,o in buttons()))
check_save(filepath=str(OUT/'refinements.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'refinements.blend'),load_ui=False)
s=bpy.context.scene
check('saved_wire',s.objects['WholeCube_001'].display_type=='WIRE' and s.objects['Test_001'].display_type=='WIRE')
check('saved_rear_plane',v.objects(s)[0].location.y==hi*2)
(OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('MAPPING REFINEMENTS',len(report),'PASSED')
