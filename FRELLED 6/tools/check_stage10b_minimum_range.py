"""Check explicit minimum drag restrictions, with independent maxima and scopes."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, save_project as check_save
from pathlib import Path
import json,sys,math
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=check_work('stage10b/minimum-range-2026-10-13')
OUT.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT))
import viewer
from viewer import geometry
viewer.register();check_setup_project()
s=bpy.context.scene;s['frelled_viewer']=True;s['frelled_dataset']='range-check'
s['frelled_manifest']=json.dumps({'settings':{'low':0.,'high':100.},'projections':{}})
p=s.frelled; report={}
def check(name,value):
    assert value,name
    report[name]=True
def values(lo,hi,prefix='live'):
    p[prefix+'_low']=float(lo);p[prefix+'_high']=float(hi);geometry.set_appearance(s)
def bounds(prefix,suffix):
    d=p.id_properties_ui(prefix+'_'+suffix).as_dict()
    return d['soft_min'],d['soft_max']
def state(name,lo,hi,expected,prefix='live'):
    values(lo,hi,prefix)
    check(name+'_minimum',bounds(prefix,'low')==expected)
    check(name+'_maximum',bounds(prefix,'high')==(0.,100.))
    d=p.id_properties_ui(prefix+'_low').as_dict()
    check(name+'_hard_limits',d['min']==0 and d['max']==100)
    check(name+'_values_retained',p[prefix+'_low']==lo and p[prefix+'_high']==hi)
state('ordinary_fine',0,1,(0.,1.))
state('typed_above_max',2,1,(2.,100.))
state('drag_does_not_raise_floor',12,1,(2.,100.))
state('changing_max_leaves_override',12,20,(2.,100.))
state('typed_below_floor_relaxes',1.5,20,(1.5,100.))
state('colour_stays_independent',0,1,(0.,1.),'colour')
state('colour_override',3,1,(3.,100.),'colour')
check('opacity_floor_unchanged',bounds('live','low')==(1.5,100.))
# Switching context must not borrow the other mode's remembered floor.
s['frelled_mode']='2D'
state('other_mode',0,1,(0.,1.))
state('max_lowered_not_min_typed',0,.5,(0.,.5))
state('normal_min_raised',.4,.5,(0.,.5))
state('max_crosses_min',.4,.2,(0.,.2))
s['frelled_mode']='3D'
state('mode_floor_restored',12,20,(1.5,100.))
check('override_positive_step',p.id_properties_ui('live_low').as_dict()['step']>0)
# Blend save/reopen must preserve the remembered scope floor independently of Min.
check_save(filepath=str(OUT/'restricted.blend'))
path=str(OUT/'restricted.blend')
# This is a UI-state fixture, not an exported image manifest. Restore its raw
# properties directly rather than invoking the viewer's scientific reopen path.
bpy.app.handlers.load_post.remove(viewer.runtime.after_load)
bpy.ops.wm.open_mainfile(filepath=path,use_scripts=False)
s=bpy.context.scene;p=s.frelled
geometry.set_appearance(s)
check('reopen_floor_persists',bounds('live','low')==(1.5,100.))
check('reopen_max_unrestricted',bounds('live','high')==(0.,100.))
geometry.reset_live_range(s);geometry.set_appearance(s)
check('reset_clears_floor',not s.get('frelled_min_drag_floors') and bounds('live','low')==(0.,100.))
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print('MINIMUM_RANGE_CHECKS',len(report),'passed')
