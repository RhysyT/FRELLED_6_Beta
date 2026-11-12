"""Stop owned workers during export/science, and run a copied then moved package."""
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
review=Path(sys.argv[1]).resolve()
out=isolated_job('s16-stop')
print('OUTPUT: '+str(out),flush=True)
checks=[]


def check(name,value):
    assert value,name
    checks.append(name);print('PASS: '+name,flush=True)


def wait_for(job,stage,timeout=120):
    deadline=time.monotonic()+timeout
    while stage not in job.progress.get('status',''):
        if job.poll() is not None:raise AssertionError(job.result)
        if time.monotonic()>deadline:raise TimeoutError(job.progress)
        time.sleep(.01)


try:
    copied=review/'Copy'
    package=max((copied/'Animations').glob('*/animation.json'),key=lambda p:p.stat().st_mtime_ns)
    record,_,root=recipe.read(package)
    output=dict(path=str(out/'copied.png'),format='PNG')
    job=client.run(package,output=output,interval=(record['start']['frame'],record['start']['frame']))
    result=job.wait(120)
    check('Copied prepared scene renders with shared cube images',result.get('success') and result['exports']==0)
    destination=review/'MovedCopy'
    assert copied.resolve().parent==review and destination.resolve().parent==review
    relative=package.relative_to(copied)
    copied.rename(destination)
    package=destination/relative
    record,_,root=recipe.read(package)
    job=client.run(package,output=dict(path=str(out/'moved.png')),interval=(record['end']['frame'],record['end']['frame']))
    result=job.wait(120)
    check('Moved prepared scene retains its shared cube references',result.get('success') and result['exports']==0)
    # This recipe deliberately needs temporary export at its first frame.
    temporary=deepcopy(record)
    for endpoint in ('start','end'):
        for v in temporary[endpoint]['volumes'].values():v['export']['high']*=2
    temporary['end']['product']=None
    path=package.parent/'cancel-export.json';recipe.write_json(path,recipe.relativize(temporary,root))
    job=client.run(path,output=dict(path=str(out/'export.png')))
    wait_for(job,'Exporting FITS')
    stopped=job.cancel()
    check('Cancellation interrupts an active FITS export',stopped['status']=='Cancelled' and job.process.poll() is not None)
    check('Export cancellation removes all frame PNGs',not (job.directory/'transient').exists())
    # A bounded synthetic cube makes scientific extraction long enough to interrupt deterministically.
    import numpy as np
    from astropy.io import fits
    z,y,x=np.mgrid[:64,:64,:64]
    data=(10*np.exp(-((x-31.5)**2+(y-31.5)**2+(z-31.5)**2)/300)).astype('f4')
    source=out/'science_001.fits';fits.writeto(source,data)
    project=out/'Science'
    config=dict(fits=str(source),project=str(project),product='ISOSURFACES',image=dict(width=128,height=128),
        start=dict(frame=1,map=dict(minimum=.2,maximum=9.,step=.2,scaling='ACTUAL',spacing='ADD')),
        end=dict(frame=2,map=dict(minimum=.2,maximum=9.,step=.2,scaling='ACTUAL',spacing='ADD')),
        output=dict(path=str(out/'science.png'),format='PNG'))
    science=client.prepare(config,project/'Animations/Science')
    original_assets=set((project/'Assets/Cubes').rglob('*.png'))
    job=client.run(science)
    wait_for(job,'Generating isosurfaces')
    result=job.cancel()
    check('Cancellation interrupts scientific map generation',result['status']=='Cancelled' and job.process.poll() is not None)
    check('Scientific cancellation preserves project cube assets',original_assets==set((project/'Assets/Cubes').rglob('*.png')) and all(p.is_file() for p in original_assets))
    check('Scientific cancellation removes transient data',not (job.directory/'transient').exists())
    # A stale marker represents a terminated contained worker. Cleanup owns only its transient folders.
    abandoned=client.helper('work_paths').job('display-animation')
    (abandoned/'transient').mkdir();(abandoned/'transient/unfinished.png').write_bytes(b'partial')
    recipe.write_json(abandoned/'owner.json',dict(pid=4294967295,process_token='gone',job=str(abandoned)))
    client.cleanup_abandoned_jobs()
    check('Abandoned job cleanup removes only its owned transient data',not (abandoned/'transient').exists() and json.loads((abandoned/'result.json').read_text())['status']=='Abandoned')
    recipe.write_json(out/'results.json',dict(success=True,checks=checks))
except BaseException:
    import traceback
    recipe.write_json(out/'results.json',dict(success=False,checks=checks,error=traceback.format_exc()))
    raise
