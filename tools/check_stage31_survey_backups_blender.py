"""Backup maps: contained worker/cache, cancellation, transactions and save/reopen.

Run deterministic check first. --gui captures the actual Region mapping sidebar.
The worker wrapper refuses all network access, forcing metadata fallback/cache.
"""
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import time
import traceback
from unittest.mock import patch

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'FRELLED 6'))
import viewer
from viewer import work_paths, surveys, regions, region_axes, project_folder, saving

from regression_paths import isolated_job
OUT = isolated_job('s31-backup-blender')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(OUT/'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(OUT/'management.json')
fixture = Path((work_paths.root()/'s31-backups-latest.txt').read_text())
examples = json.loads((fixture/'examples.json').read_text())
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
if '--gui' in sys.argv:
    for module in list(sys.modules.values()):
        if getattr(module,'__name__','').startswith('viewer.'):
            for cls in getattr(module,'CLASSES',()):
                if (isinstance(cls,type) and issubclass(cls,bpy.types.Panel) and
                    getattr(cls,'bl_category','')=='FITS Analysis' and cls.__name__!='FRELLED_PT_mapping'):
                    cls.poll = classmethod(lambda cls,context:False)
viewer.register()
if bpy.app.timers.is_registered(viewer.runtime.setup): bpy.app.timers.unregister(viewer.runtime.setup)
s = bpy.context.scene; s['frelled_viewer'] = True
s.frelled_analysis.filepath = examples[0]['grid']['identity'][0]
s.frelled.spectral_stretch = 1
s.frelled_safety.survey_pixels = 64
project = OUT/'Project'
project_folder.set_directory(s,str(project),adopt=False)
cache = project/'Assets/Surveys'; cache.mkdir(parents=True,exist_ok=True)
for result in examples:
    if result['product']['survey'] not in ('LEGACY','PANSTARRS','DSS2','SDSS'):
        continue
    path=Path(result['path'])
    shutil.copy2(path,cache/path.name)
    shutil.copy2(path.with_suffix('.json'),cache/path.with_suffix('.json').name)
s.frelled_mapping.product = 'SURVEY'
p = s.frelled_mapping.survey
owner = regions.create(bpy.context,'Backup_001','CUBOID',(12,1.5,8),np.diag((24,3,16)))
checks=[]
def check(value,label):
    assert value,label
    checks.append(label)
def choose(*owners):
    for ob in bpy.context.selected_objects: ob.select_set(False)
    for ob in owners: ob.select_set(True)
    bpy.context.view_layer.objects.active = owners[0] if owners else None
def select(family,rgb):
    p.survey=family; p.survey_format='RGB' if rgb else 'BAND'
    if not rgb: p.survey_band='g'
    choose(owner)
def counts(): return tuple(len(getattr(bpy.data,k)) for k in ('images','materials','objects','meshes'))

# The real contained worker executes the maintained survey_worker.py. Only its
# network is disabled. Every backup response comes from the project-owned cache.
wrapper = OUT/'offline_worker.py'
worker_path = ROOT/'FRELLED 6/viewer/survey_worker.py'
wrapper.write_text('import urllib.request, runpy\n'
                   'def unavailable(*args, **kwargs): raise OSError("controlled offline worker")\n'
                   'urllib.request.urlopen = unavailable\n'
                   f'runpy.run_path({str(worker_path)!r}, run_name="__main__")\n')
original_start = surveys.ProcessTree.start
def offline_start(tree,args,log):
    command=list(args)
    # Keep the current isolated interpreter/bootstrap and managed-site arguments.
    # Only substitute the worker payload, after the bootstrap's separator.
    worker_index=command.index('--')+1
    assert Path(command[worker_index]).resolve()==worker_path.resolve()
    command[worker_index]=str(wrapper)
    return original_start(tree,command,log)
def start():
    with patch.object(surveys.ProcessTree,'start',offline_start): surveys.start(bpy.context)
def finish():
    deadline = time.monotonic()+40
    while surveys.active:
        assert time.monotonic()<deadline,'Contained worker timeout'
        surveys.poll(); time.sleep(.02)

for family,rgb in [('LEGACY',False),('PANSTARRS',True),('SDSS',True),('DSS2',True)]:
    select(family,rgb)
    start(); job=surveys.active
    time.sleep(.1)
    check(job['tree'].counts()[0]>=1 and job['process'].poll() is None,family+' worker is active in its verified containment job')
    finish()
    current=[ob for ob in surveys.objects(s) if ob.get('frelled_mapping_variant')==job['request']['product']['variant']]
    check(len(current)==1 and 'cache' in s.frelled_mapping.status,family+' backup cache commits with source label')
    ob=current[0]; image=ob.data.materials[0].node_tree.nodes['Survey'].image
    result=json.loads(ob['frelled_survey_provenance'])
    check(image.packed_file is not None and result['attribution']['provider']==result['source'].removesuffix(' cache'),family+' pixels packed and provider retained')
    check(Path(result['path']).parent==cache,family+' cache remains project owned')
    if rgb:
        from PIL import Image
        expected=np.asarray(Image.open(result['path']))[::-1]/255
        actual=np.array(image.pixels[:]).reshape(*expected.shape)
        check(np.max(abs(expected-actual))<1e-6,family+' PNG orientation survives Blender import')

success_status=s.frelled_mapping.status
previous=set(surveys.objects(s))
select('DSS2',True); start(); process=surveys.active['process']; surveys.cancel()
check(process.poll() is not None and surveys.active is None and set(surveys.objects(s))==previous,'Cancellation kills contained worker, clears busy state and retains maps')
start(); owner.location.x+=1; bpy.context.view_layer.update(); finish()
check(set(surveys.objects(s))==previous and 'region changed' in s.frelled_mapping.status,'Changed region refuses worker result and retains maps')
owner.location.x-=1; bpy.context.view_layer.update()
start(); s.frelled_analysis.filepath=str(OUT/'changed.fits'); finish()
check(set(surveys.objects(s))==previous and 'source changed' in s.frelled_mapping.status,'Changed source refuses worker result and retains maps')
s.frelled_analysis.filepath=examples[0]['grid']['identity'][0]

# A late staging error and incomplete results cannot replace previous maps.
result=copy.deepcopy(next(r for r in examples if r['product']['survey']=='DSS2' and r['product']['rgb']))
result['path']=str(cache/Path(result['path']).name)
second=regions.create(bpy.context,'Backup_002','CUBOID',(12,1.5,8),np.diag((24,3,16)))
job=dict(scene=s,owners=[owner,second],bounds=[region_axes.bounds(s,o) for o in (owner,second)],
         request=dict(source=s.frelled_analysis.filepath,product=result['product']),appearance=surveys.settings(p))
before=counts(); bad=copy.deepcopy(result); bad['path']=str(OUT/'missing.png')
for values in ([result,bad],[result]):
    try: surveys.commit(job,values)
    except (ValueError,RuntimeError): pass
    else: raise AssertionError('Partial/invalid maps committed')
    check(counts()==before and set(surveys.objects(s))==previous,'Multi-region failure rolls back staging and preserves all previous maps '+str(len(values)))

# Complete worker failure uses the normal result envelope and deduplicated diagnostics.
select('GALEX',True); start(); finish()
check(set(surveys.objects(s))==previous and s.frelled_mapping.status=='Survey image query failed. Please try again later.','All-source failure clears job and retains previous maps')

snapshots={ob.name:(ob['frelled_survey_provenance'],np.array(ob.data.materials[0].node_tree.nodes['Survey'].image.pixels[:])) for ob in surveys.objects(s)}
saving.save_project(filepath=str(project/'backup-check.blend'))
bpy.ops.wm.open_mainfile(filepath=str(project/'backup-check.blend'),load_ui=False)
s=bpy.context.scene; owner=s.objects['Backup_001']; p=s.frelled_mapping.survey
for ob in surveys.objects(s):
    provenance,pixels=snapshots[ob.name]
    check(ob['frelled_survey_provenance']==provenance and np.allclose(ob.data.materials[0].node_tree.nodes['Survey'].image.pixels[:],pixels),ob.name+' save/reopen preserves pixels and provider provenance')

def report():
    (OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
    (work_paths.root()/('s31-backup-gui-latest.txt' if '--gui' in sys.argv else 's31-backup-blender-latest.txt')).write_text(str(OUT))
    print('STAGE31 BACKUP BLENDER PASSED:',len(checks),'Evidence:',OUT,flush=True)
if '--gui' not in sys.argv:
    report(); viewer.unregister()
else:
    window=bpy.context.window or bpy.context.window_manager.windows[0]; state=dict(step=0)
    states=['CDS image query failed. Attempting backup sources...',
            success_status,
            'Survey image query failed. Please try again later.']
    def tick():
        try:
            area=next(a for a in window.screen.areas if a.type=='VIEW_3D')
            region=next(r for r in area.regions if r.type=='WINDOW')
            with bpy.context.temp_override(window=window,area=area,region=region):
                if state['step']==0:
                    area.spaces.active.show_region_ui=True
                    state['step']=1; return 1
                if state['step']==1:
                    next(r for r in area.regions if r.type=='UI').active_panel_category='FITS Analysis'
                    surveys.active=dict(scene=s)  # Stage the native cancellable-job layout.
                    state['step']=2; s.frelled_mapping.status=states[0]; area.tag_redraw(); return 1
                index=state['step']-2
                bpy.ops.screen.screenshot(filepath=str(OUT/(['progress','success','failure'][index]+'.png')))
                if index<2:
                    surveys.active=None
                    state['step']+=1; s.frelled_mapping.status=states[index+1]; area.tag_redraw(); return 1
                report(); bpy.ops.wm.quit_blender(); return None
        except Exception:
            (OUT/'error.txt').write_text(traceback.format_exc()); traceback.print_exc(); bpy.ops.wm.quit_blender(); return None
    bpy.app.timers.register(tick,first_interval=1)
