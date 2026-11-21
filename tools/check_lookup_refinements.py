"""Regression for a live scheme changed after load and first-use mode colours."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
from unittest.mock import patch
sys.dont_write_bytecode=True
import bpy
import numpy as np
from astropy.io import fits
REPO=Path(__file__).resolve().parents[1];sys.path.insert(0,str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths,jobs,modes,volumes,geometry,saving
OUT=work_paths.directory('api');checks=[]
assert Path(bpy.utils.user_resource('CONFIG')).resolve()==Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save=False


def check(name,value):
    assert value,name
    checks.append(name);print('PASS',name,flush=True)


def finish():
    deadline=time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic()<deadline,'Timed out'
        jobs.poll_job();modes.poll();time.sleep(.01)
    assert not scene.frelled.status.startswith(('Operation failed','View preparation failed')),scene.frelled.status


def group():
    return next(g for g in bpy.data.node_groups if g.get('frelled_owner')==scene['frelled_dataset']
                and g.get('frelled_mode','3D')==modes.current(scene) and g.get('frelled_appearance_version')==6)


def run():
    global scene
    viewer.register();jobs.default_workers=lambda:2
    source=OUT/'tiny.fits';fits.writeto(source,np.linspace(0,1,120,dtype='f4').reshape(4,5,6))
    scene=bpy.context.scene;scene['frelled_viewer']=True
    p=scene.frelled;p.filepath=str(source);p.data_min,p.data_max=0.,1.
    scene.frelled_encoding.encoding='LINEAR'
    jobs.start_job(scene,'export');finish()
    p.scheme='viridis';geometry.set_appearance(scene)
    check('Regression starts with live Viridis and stale Grey bank',volumes.active(scene)['banks']['3D']['scheme']=='GREY' and p.scheme=='viridis')
    with patch.object(volumes,'stash',return_value=None):
        scene.frelled_encoding.half=True
    check('Omitting the new stash reproduces Grey shader control',group().nodes['Display parameters 0'].image.pixels[12]==0)
    scene.frelled_encoding.half=False
    scene.frelled_encoding.half=True
    check('Full to half preserves live colour control',group().nodes['Display parameters 0'].image.pixels[12]==1 and p.scheme=='viridis')
    check('Half precision captures the latest bank',volumes.active(scene)['banks']['3D']['scheme']=='viridis')
    scene.frelled_encoding.half=False
    modes.request_mode(scene,'2D');finish()
    check('First 3D to 2D inherits current scheme',p.scheme=='viridis' and group().nodes['Display parameters 0'].image.pixels[12]==1)
    p.scheme='hot'
    modes.request_mode(scene,'3D');finish()
    check('3D retains its independent scheme',p.scheme=='viridis')
    p.scheme='jet';modes.request_mode(scene,'2D');finish()
    check('2D retains its independent edited scheme',p.scheme=='hot')
    jobs.start_job(scene,'export');finish()
    modes.request_mode(scene,'3D');finish()
    check('Reload does not reseed an already-used other mode',p.scheme=='jet')
    project=OUT/'Project';project.mkdir()
    saving.save_project(str(project/'colours.blend'))
    bpy.ops.wm.open_mainfile(filepath=str(project/'colours.blend'),use_scripts=False)
    scene=bpy.context.scene;p=scene.frelled
    modes.request_mode(scene,'2D');finish()
    check('Independent mode scheme survives save and reopen',p.scheme=='hot')
    # Separate image variants use the asynchronous assembly/commit path.
    scene.frelled_encoding.separate=True;p.data_min,p.data_max=.1,.9
    jobs.start_job(scene,'export');finish()
    modes.request_mode(scene,'3D');finish()
    check('Separate-variant mode switch retains visited 3D choice',scene.frelled.scheme=='jet')
    scene=bpy.data.scenes.new('2D first');bpy.context.window.scene=scene
    scene['frelled_viewer']=True;scene['frelled_mode']='2D'
    p=scene.frelled;p.filepath=str(source);p.data_min,p.data_max=0.,1.
    scene.frelled_encoding.encoding='LINEAR';jobs.start_job(scene,'export');finish()
    p.scheme='hot';modes.request_mode(scene,'3D');finish()
    check('First 2D to 3D inherits current scheme',p.scheme=='hot')
    p.scheme='viridis';modes.request_mode(scene,'2D');finish()
    check('Original 2D scheme remains independent',p.scheme=='hot')
    viewer.unregister()


try:
    run();report=dict(passed=True,checks=checks)
except BaseException:
    report=dict(passed=False,checks=checks,error=traceback.format_exc());traceback.print_exc()
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
if not report['passed']:raise RuntimeError(report['error'])
