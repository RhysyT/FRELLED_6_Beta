"""Bounded survey WCS, native-sampling and optional live-service checks."""
from regression_paths import work as check_work
from pathlib import Path
import sys, types, json
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('viewer-checks/surveys'); OUT.mkdir(parents=True,exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]; sys.modules['viewer'] = package
from viewer import survey_science as science, survey_worker as worker, survey_catalog as catalog
report = {}
def check(name, value):
    assert value,name
    report[name] = True

def fixture(name, rotation=0, longitude=202.4696, galactic=False):
    w = WCS(naxis=3)
    w.wcs.ctype = ['GLON-TAN','GLAT-TAN','FREQ'] if galactic else ['RA---TAN','DEC--TAN','FREQ']
    w.wcs.cunit = ['deg','deg','Hz']; w.wcs.crval = [longitude,47.1952,1.42e9]
    w.wcs.crpix = [20.5,16.5,1]; w.wcs.cdelt = [-1/3600,1/3600,1e5]
    a = np.deg2rad(rotation); w.wcs.pc = [[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]
    path = OUT/(name+'.fits'); fits.writeto(path,np.zeros((3,32,40),dtype='f4'),w.to_header(),overwrite=True)
    return path

source = fixture('source')
for name,angle,lon,galactic in [('ordinary',0,202.4696,False),('rotated',35,202.4696,False),('wrap',70,.0001,False),('galactic',15,45,True)]:
    path = fixture(name,angle,lon,galactic)
    for native in (.262,.396,.25,1,1.5):
        g = science.grid(path,[[3,5,0],[35,28,3]],native)
        check(name+str(native),g['alignment_error_pixels']<1e-4 and min(g['pixel_arcsec'])>=native)
        check(name+'bounds'+str(native),np.allclose(g['bounds'],[[3,5,0],[35,28,3]]))
g = science.grid(source,[[0,0,0],[4000,3200,3]],.262)
check('4k_cap',max(g['width'],g['height'])==4096 and min(g['pixel_arcsec'])>=.262)
check('aspect',abs(g['width']/g['height']-1.25)<.001)
g = science.grid(source,[[10,10,1],[10.01,10.02,2]],1.5)
check('tiny_padded',g['padded'] and (g['width'],g['height'])==(1,1) and min(g['pixel_arcsec'])>=1.5)
check('tiny_centred',np.allclose(np.mean(g['bounds'],axis=0),[10.005,10.01,1.5]))
g = science.grid(source,[[0,0,0],[40,32,3]],1)
array = np.arange(g['width']*g['height'],dtype='f4').reshape(g['height'],g['width'])
array[0,0]=np.nan
fits.writeto(OUT/'scalar.fits',array,fits.Header(g['wcs']),overwrite=True)
stats = worker.validate(OUT/'scalar.fits',False,g)
check('scalar_validation',stats['coverage']=='data' and stats['finite_pixels']==array.size-1)
array[:]=np.nan; fits.writeto(OUT/'empty.fits',array,fits.Header(g['wcs']),overwrite=True)
check('empty_coverage',worker.validate(OUT/'empty.fits',False,g)['coverage']=='empty')
wrong = fits.Header(g['wcs']); wrong['CRVAL1']+=.01
fits.writeto(OUT/'wrong.fits',array,wrong,overwrite=True)
try: worker.validate(OUT/'wrong.fits',False,g)
except ValueError: check('wrong_wcs_rejected',True)
else: raise AssertionError('wrong WCS accepted')
result = dict(grid=g,path=str(OUT/'scalar.fits'),product=dict(hips='fixture',rgb=False,variant='DSS2 Red',survey='DSS2'),stats=stats,cache_hit=False,attribution={})
(OUT/'fixture-result.json').write_text(json.dumps(result),encoding='utf-8')
(OUT/'science-checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('SURVEY SCIENCE',len(report),'PASSED',flush=True)

if '--live' in sys.argv:
    cache = OUT/'live-cache'; cache.mkdir(exist_ok=True)
    live = {}; results = []
    for key,entry in catalog.CATALOG.items():
        for rgb in (True,False):
            band = entry['rgb'] if rgb else entry['bands'][0]
            product = dict(hips=entry['root']+'/'+band,rgb=rgb,native=entry['native'],survey=key,
                           variant=entry['label']+' '+('RGB' if rgb else catalog.BAND_LABELS.get(band,band)))
            print('LIVE',product['hips'],flush=True)
            record,pixel = worker.metadata(product,cache)
            request = dict(source=str(source),product=product,cache=str(cache))
            result = worker.cutout(request,dict(bounds=[[0,0,0],[40,32,3]]),cache,product,record,pixel)
            assert min(result['grid']['pixel_arcsec'])>=entry['native']
            results.append(result); live[product['hips']] = result['stats']
            (OUT/'live-results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
            print('OK',result['grid']['width'],result['grid']['height'],result['stats'],flush=True)
    # Same request must reuse validated data rather than re-download it.
    again = worker.cutout(request,dict(bounds=[[0,0,0],[40,32,3]]),cache,product,record,pixel)
    assert again['cache_hit']
    live['cache_reuse']=True
    (OUT/'live-checks.json').write_text(json.dumps(live,indent=2),encoding='utf-8')
    print('LIVE SURVEYS PASSED',len(results),flush=True)
