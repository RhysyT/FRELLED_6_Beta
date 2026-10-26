"""Launch bounded GPU checks, then exercise cancellation, preflight failure and external viewer input."""
from regression_paths import isolated_job
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import time

sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from frelled_animation import client,recipe
fixture=Path(sys.argv[1]).resolve()
out=isolated_job('s16-ext')
print('OUTPUT: '+str(out),flush=True)
(out/'config').mkdir()
(out/'temp').mkdir()
env=dict(os.environ,BLENDER_USER_CONFIG=str(out/'config'),PYTHONDONTWRITEBYTECODE='1',TEMP=str(out/'temp'),TMP=str(out/'temp'))
tree=client.helper('process_tree').ProcessTree(max(16,(os.cpu_count() or 4)+8))
checks=[]


def check(name,value):
    assert value,name
    checks.append(name);print('PASS: '+name,flush=True)


try:
    with (out/'review.log').open('w',encoding='utf-8') as log:
        client.bootstrap_config(client.blender_binary(),out/'config',env,log)
        p=tree.start([str(client.blender_binary()),'--factory-startup','--enable-autoexec','--python-exit-code','1',
            '--python',str(REPO/'tools/review_stage16_animation.py'),'--',str(fixture),str(out)],
            log,hide_window=True,env=env)
        p.wait(timeout=300)
    tree.stop();tree.close()
    review=json.loads((out/'review.json').read_text())
    if not review['success']:
        print((out/'review.log').read_text(encoding='utf-8',errors='replace')[-7000:],flush=True)
        raise AssertionError(review['error'])
    check('Bounded GUI and all-family checks passed',review['success'])
    tree=client.helper('process_tree').ProcessTree(16)
    with (out/'panel.log').open('w',encoding='utf-8') as log:
        p=tree.start([str(client.blender_binary()),'--factory-startup','--enable-autoexec','--python-exit-code','1',
            '--python',str(REPO/'tools/review_stage16_panel.py'),'--',str(out/'Copy/viewer.blend'),str(out)],
            log,hide_window=True,env=env)
        p.wait(timeout=60)
    tree.stop();tree.close()
    check('Native Stage 16 panel screenshot captured',(out/'stage16-panel.png').is_file() and not (out/'panel-error.txt').exists())
    project=out/'External'
    package=client.prepare(dict(viewer=str(fixture),project=str(project),product=None,
        start=dict(frame=1),end=dict(frame=1000),
        output=dict(path=str(project/'Movies/cancel.png'),format='PNG')),project/'Animations/Cancel')
    check('External preparation accepts a saved viewer',package.is_file())
    job=client.run(package)
    deadline=time.monotonic()+90
    while job.progress.get('frames',0)<1:
        if job.poll() is not None:raise AssertionError(job.result)
        if time.monotonic()>deadline:raise TimeoutError(job.progress)
        time.sleep(.05)
    result=job.cancel()
    check('Cancellation retains completed images',result['status']=='Cancelled' and bool(list((project/'Movies').glob('cancel_*.png'))))
    check('Cancellation terminates worker and children',job.process.poll() is not None)
    check('Cancellation removes transient exports and incomplete output',not (job.directory/'transient').exists() and not list((project/'Movies').glob('.frelled-*')))
    # Reopening a prepared file never dispatches a renderer. A short remaining interval uses original endpoints.
    result=client.run(package,output=dict(path=str(project/'Movies/remaining.png')),interval=(999,1000)).wait(180)
    check('Explicit remaining interval can render late frames',result.get('success') and result['frames']==2)
    record,_,root=recipe.read(package)
    # A missing source is rejected by validation without exporting any PNGs.
    bad=deepcopy(record)
    vid=bad['end']['active_volume']
    bad['sequences']={vid:{str(f):str(project/'missing.fits') for f in range(1,1001)}}
    bad_path=package.parent/'missing.json'
    recipe.write_json(bad_path,recipe.relativize(bad,root))
    result=client.validate(bad_path)
    check('Missing FITS member fails preflight',not result['success'] and 'Missing FITS' in result['error'])
    # A conflicting output introduced after launch forces a worker failure, preserving completed output.
    failing=client.run(package,output=dict(path=str(project/'Movies/failure.png')),interval=(998,999))
    collision=project/'Movies/failure_0999.png'
    collision.write_bytes(b'preserve this file')
    result=failing.wait(180)
    check('A worker failure retains completed output',not result['success'] and result.get('frames')==1 and (project/'Movies/failure_0998.png').is_file())
    check('A worker failure preserves conflicting output bytes',collision.read_bytes()==b'preserve this file')
    check('A worker failure removes transient data',not (failing.directory/'transient').exists())
    recipe.write_json(out/'results.json',dict(success=True,checks=checks,review=review,package=str(package)))
except BaseException:
    import traceback
    recipe.write_json(out/'results.json',dict(success=False,checks=checks,error=traceback.format_exc()))
    raise
finally:
    if tree.handle:tree.stop();tree.close()
