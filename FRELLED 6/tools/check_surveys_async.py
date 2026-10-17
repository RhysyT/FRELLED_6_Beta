"""Actual contained worker, Generate/poll/commit, cancellation and stale results."""
from pathlib import Path
import sys,json,time
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'work/viewer-checks/surveys'
bpy.context.preferences.use_preferences_save=False
import viewer
from viewer import surveys as v,regions
viewer.register();s=bpy.context.scene;s['frelled_viewer']=True
v.ROOT=OUT/'async';v.ROOT.mkdir(exist_ok=True)
s.frelled_analysis.filepath=str(OUT/'source.fits');s.frelled.spectral_stretch=2
p=s.frelled_mapping.survey;s.frelled_mapping.product='SURVEY';p.survey='SDSS';p.survey_format='RGB'
for ob in bpy.context.selected_objects:ob.select_set(False)
owner=regions.create(bpy.context,'Async_001','CUBOID',(20,3,16),np.diag((40,6,32)))
report={}
def check(name,value):assert value,name;report[name]=True
def finish():
    deadline=time.monotonic()+180
    while v.active:
        assert time.monotonic()<deadline,'Async timeout'
        v.poll();time.sleep(.05)
check('generate_operator',bpy.ops.frelled.mapping_placeholder(action='GENERATE')=={'FINISHED'})
job=v.active;check('contained',job['tree'].counts()[0]==1)
finish();check('committed',len(v.objects(s))==1)
ob=v.objects(s)[0];check('rgb_packed',ob.data.materials[0].node_tree.nodes['Survey'].image.packed_file is not None)
before=set(v.objects(s));v.start(bpy.context);process=v.active['process'];v.cancel()
check('cancel_process',process.poll() is not None)
check('cancel_retains',set(v.objects(s))==before)
v.start(bpy.context);owner.location.x+=1;bpy.context.view_layer.update();finish()
check('stale_retains',set(v.objects(s))==before and 'changed' in s.frelled_mapping.status)
owner.location.x-=1;bpy.context.view_layer.update();v.start(bpy.context);finish()
check('cache_commit',len(v.objects(s))==1 and json.loads(v.objects(s)[0]['frelled_survey_provenance'])['cache_hit'])
v.start(bpy.context);process=v.active['process'];viewer.unregister()
check('unregister_cancels',v.active is None and process.poll() is not None)
(OUT/'async-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SURVEY ASYNC',len(report),'PASSED')
