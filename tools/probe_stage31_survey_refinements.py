"""Bounded live wide-field requests for the Stage 31 survey follow-up."""
import json
from pathlib import Path
import sys
import types
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'FRELLED 6/viewer')]
sys.modules['viewer']=package
from viewer import work_paths,survey_worker as worker,survey_science as science,survey_backups as backup,survey_catalog as catalog

OUT=work_paths.job('s31-wide-live')
results=[]
samples=[('m33','DSS2','ESA DSS2 HiPS',23.4621,30.6599,4096),
         ('outside-m33','DSS2','ESA DSS2 HiPS',24.2,31.2,512),
         ('wide-legacy','LEGACY','Legacy Surveys',143.042,21.5,4096),
         ('sdss','SDSS','SDSS SkyServer',143.042,21.5,4096)]
if '--only' in sys.argv:
    samples=[s for s in samples if s[0]==sys.argv[sys.argv.index('--only')+1]]
for name,family,provider,ra,dec,maximum in samples:
    directory=OUT/name; directory.mkdir(); cache=directory/'cache'; cache.mkdir()
    source=directory/'radio.fits'
    w=WCS(naxis=3); w.wcs.ctype=['RA---TAN','DEC--TAN','FREQ']
    w.wcs.crpix=[10.5,10.5,1]; w.wcs.crval=[ra,dec,1.4e9]
    w.wcs.cdelt=[-1/60,1/60,1e4]
    fits.writeto(source,np.ones((3,20,20),dtype='f4'),w.to_header())
    entry=catalog.CATALOG[family]
    product=dict(hips=entry['root']+'/'+entry['rgb'],rgb=True,native=entry['native'],survey=family,variant=entry['label']+' RGB')
    grid=science.grid(source,[[0,0,0],[20,20,3]],entry['native'],maximum)
    observation=dict(name=name,provider=provider,input_pixel_arcsec=60.,footprint_arcmin=20.,requested_grid=grid)
    try:
        result=backup.cutout(provider,product,grid,cache,directory,worker.fetch,worker.validate,worker.write_json)
        observation.update(ok=True,result=result)
        print(name,'OK',result['grid']['width'],result['grid']['height'],result['stats'],flush=True)
    except Exception as exc:
        observation.update(ok=False,error=str(exc)); print(name,'FAILED',str(exc),flush=True)
    results.append(observation)
    (OUT/'observations.json').write_text(json.dumps(results,indent=2))
(work_paths.root()/'s31-wide-live-latest.txt').write_text(str(OUT))
print('Evidence:',OUT,flush=True)
