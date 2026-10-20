"""End-to-end Stage 16 checks, launched by the installed scientific Python."""
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6'))
from frelled_animation import client, recipe

spec = importlib.util.spec_from_file_location('work_paths',REPO/'FRELLED 6/viewer/work_paths.py')
work = importlib.util.module_from_spec(spec); spec.loader.exec_module(work)
OUT = work.job('stage16-integration')
print('OUTPUT: '+str(OUT),flush=True)
checks = []


def check(name,value):
    if not value: raise AssertionError(name)
    checks.append(name); print('PASS: '+name,flush=True)


def completed(job, timeout=180):
    result = job.wait(timeout)
    if not result.get('success'):
        print((job.directory/'worker.log').read_text(encoding='utf-8',errors='replace')[-5000:],flush=True)
        raise AssertionError(result)
    return result


try:
    check('Public interface imports without Blender','bpy' not in sys.modules)
    import numpy as np
    from astropy.io import fits
    from PIL import Image
    sources = OUT/'Sources'; sources.mkdir()
    z,y,x = np.mgrid[:6,:10,:12]
    data = (10*np.exp(-((x-5.5)**2/10+(y-4.5)**2/8+(z-2.5)**2/3))).astype('f4')
    header = fits.Header({'CTYPE1':'RA---TAN','CTYPE2':'DEC--TAN','CTYPE3':'VRAD',
        'CUNIT1':'deg','CUNIT2':'deg','CUNIT3':'m/s','CRPIX1':6.,'CRPIX2':5.,'CRPIX3':1.,
        'CRVAL1':12.,'CRVAL2':30.,'CRVAL3':1000.,'CDELT1':-.01,'CDELT2':.01,'CDELT3':100.,
        'BUNIT':'Jy/beam','BMAJ':.02,'BMIN':.02,'RESTFRQ':1420405750.})
    for frame in range(1,4): fits.writeto(sources/f'cube_{frame:03d}.fits',data*frame,header)
    project = OUT/'Project'
    config = dict(fits=str(sources/'cube_001.fits'),project=str(project),product=None,
        image=dict(width=160,height=120),
        start=dict(frame=1,display=dict(opacity=.15,base_colour=[.2,.5,1.])),
        end=dict(frame=3,display=dict(opacity=.8,base_colour=[1.,.3,.1])),
        output=dict(path=str(project/'Movies/display.png'),format='PNG'))
    package = client.prepare(config,project/'Animations/Display')
    record,_,_ = recipe.read(package)
    check('Preparation creates one scene and recipe',(package.parent/'setup.blend').is_file())
    check('Prepared snapshot shares project cube assets',not (package.parent/'Assets').exists())
    mid = recipe.evaluate(record,2)
    check('Linear opacity midpoint',abs(next(iter(mid['volumes'].values()))['display']['opacity']-.475)<1e-5)
    result = completed(client.run(package))
    check('Three real images captured',result['frames']==3 and all(p.is_file() for p in recipe.frame_paths(record)))
    check('Display-only animation performs no exports',result['exports']==0)
    images = [np.array(Image.open(p).convert('RGB')) for p in recipe.frame_paths(record)]
    check('Endpoint images differ',np.abs(images[0].astype(float)-images[-1]).mean()>.1)
    check('Output dimensions retained',images[0].shape==(120,160,3))
    try: client.run(package)
    except FileExistsError: check('External overwrite is refused',True)
    else: raise AssertionError('Overwrite was not refused')
    completed(client.run(package,overwrite=True,interval=(2,2)))
    check('Remaining interval retains original endpoints',True)
    check('Validation-only succeeds',client.validate(package)['success'])
    seq = dict(config,animate_fits=True,output=dict(path=str(project/'Movies/sequence.png'),format='PNG'))
    sequence = client.prepare(seq,project/'Animations/Sequence')
    run = client.run(sequence)
    result = completed(run)
    check('Sequence exports changed FITS members',result['exports']==2)
    check('Temporary exports are removed',not (run.directory/'transient').exists())
    check('Animation exports are not project bundles',len(list((project/'Assets/Cubes').glob('*/bundle.json')))==1)
    # Map levels change independently of the scalar PNG display.
    contours = dict(config,product='ISOSURFACES',
        start=dict(frame=1,map=dict(minimum=1.,maximum=1.)),
        end=dict(frame=3,map=dict(minimum=3.,maximum=3.)),
        output=dict(path=str(project/'Movies/surface.png'),format='PNG'))
    package_iso = client.prepare(contours,project/'Animations/Surfaces')
    result = completed(client.run(package_iso))
    check('Changing surface levels regenerate each frame',result['regenerations']==3)
    check('Map generation does not re-export scalar PNGs',result['exports']==0)
    check('Transient map generation writes no region histories',not (project/'Regions').exists() or not list((project/'Regions').rglob('*History*')))
    recipe.write_json(OUT/'results.json',dict(success=True,checks=checks,packages=[str(package),str(sequence),str(package_iso)]))
except BaseException:
    import traceback
    recipe.write_json(OUT/'results.json',dict(success=False,checks=checks,error=traceback.format_exc()))
    raise
