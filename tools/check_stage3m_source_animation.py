"""Two-frame source-route compatibility smoke after the installed-worker fix."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

REPO = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def inside(job):
    sys.path.insert(0,str(REPO/'FRELLED 6'))
    import numpy as np
    from astropy.io import fits
    from frelled_animation import client, recipe
    checks = {}
    def check(name, value):
        assert value, name
        checks[name]=True
    handles=[]
    try:
        z,y,x=np.mgrid[:6,:10,:12]
        data=(10*np.exp(-((x-5.5)**2/10+(y-4.5)**2/8+(z-2.5)**2/3))).astype('f4')
        fits.writeto(job/'cube.fits',data)
        config=dict(fits=str(job/'cube.fits'),project=str(job/'Project'),product=None,
            image=dict(width=160,height=120),start=dict(frame=1,display=dict(opacity=.1)),
            end=dict(frame=2,display=dict(opacity=.8)),
            output=dict(path=str(job/'Project/Movies/tiny.png'),format='PNG'))
        check('source import stays outside Blender','bpy' not in sys.modules)
        handle=client.Job(dict(operation='prepare',config=config,destination=str(job/'Project/Animations/A')))
        handles.append(handle)
        prepared=handle.wait(120)
        check('source prepare succeeds',prepared.get('success'))
        check('source viewer namespace retained',prepared['runtime']['viewer_module']=='viewer')
        handles.append(client.run(prepared['package']))
        result=handles[-1].wait(120)
        check('source rendering succeeds',result.get('success'))
        check('source worker origin retained',Path(result['runtime']['viewer_file']).resolve()==REPO/'FRELLED 6/viewer/__init__.py')
        check('two frames rendered',result['frames']==2 and result['exports']==0)
        record,_,_=recipe.read(prepared['package'])
        from PIL import Image
        images=[np.array(Image.open(p).convert('RGB')) for p in recipe.frame_paths(record)]
        check('frame dimensions retained',all(im.shape==(120,160,3) for im in images))
        check('frames visibly differ',np.abs(images[0].astype(float)-images[1]).mean()>.1)
        check('transient resources removed',all(not (h.directory/'config').exists() and not (h.directory/'transient').exists() for h in handles))
        report=dict(passed=True,checks=checks)
    except Exception:
        import traceback
        report=dict(passed=False,checks=checks,error=traceback.format_exc())
    finally:
        for handle in handles:
            if not handle.done:
                handle.cancel()
    (job/'source-animation.json').write_text(json.dumps(report,indent=2)+'\n')
    return 0 if report['passed'] else 1


if __name__=='__main__':
    if '--inside' in sys.argv:
        raise SystemExit(inside(Path(sys.argv[-1])))
    root=REPO.parent/'Beta Release Testing'
    job=Path(tempfile.mkdtemp(prefix='ms-',dir=root)).resolve()
    profile=load('source_profile',REPO/'FRELLED 6/launch_profile.py')
    preservation=load('preservation',REPO/'tools/stage3c_runner.py')
    prefs=preservation.snapshot(preservation.normal_preferences())
    metadata=[p for pattern in ('*.dist-info/METADATA','*.dist-info/RECORD')
              for p in (Path(sys.prefix)/'Lib/site-packages').glob(pattern)]
    before=preservation.snapshot(metadata)
    env=profile.environment(job/'p')
    env.update(FRELLED_WORK_DIR=str(job/'w'),FRELLED_BLENDER=str(REPO.parent/'blender-5.2.1-windows-x64/blender.exe'))
    print('Source compatibility job: '+str(job),flush=True)
    with (job/'source.log').open('w',encoding='utf-8') as log:
        code=subprocess.call([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--inside',str(job)],env=env,stdout=log,stderr=subprocess.STDOUT)
    report=json.loads((job/'source-animation.json').read_text())
    report['checks']['normal preferences preserved']=prefs==preservation.snapshot(preservation.normal_preferences())
    report['checks']['established metadata preserved']=before==preservation.snapshot(metadata)
    report['passed']=code==0 and report['passed'] and all(report['checks'].values())
    report['job']=str(job)
    report['checked_metadata_files']=len(before)
    (REPO/'docs/phase6-installation/stage3m/evidence/source-animation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if report['passed'] else 1)
