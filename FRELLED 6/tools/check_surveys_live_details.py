"""Additional live checks: PNG/FITS orientation and Legacy covered sky."""
from pathlib import Path
import sys,types,json
from urllib.parse import urlencode
import numpy as np
from PIL import Image
from astropy.io import fits
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'work/viewer-checks/surveys'
package=types.ModuleType('viewer');package.__path__=[str(ROOT/'viewer')];sys.modules['viewer']=package
from viewer import survey_worker as worker
results=json.loads((OUT/'live-results.json').read_text(encoding='utf-8'))
result=next(r for r in results if r['product']['hips']=='CDS/P/SDSS9/u');grid=result['grid']
path=OUT/'band-orientation.png'
worker.fetch(worker.ENDPOINTS[0]+'?'+urlencode(dict(hips=result['product']['hips'],wcs=json.dumps(grid['wcs']),
             width=grid['width'],height=grid['height'],format='png',cmap='gray',min_cut='0.5%',max_cut='99.5%')),path)
with Image.open(path) as im: pixels=np.asarray(im.convert('RGB'))[:,:,0]/255.
data=fits.getdata(result['path']);expected=np.clip((data-result['stats']['low'])/(result['stats']['high']-result['stats']['low']),0,1)
direct=float(np.corrcoef(pixels.ravel(),expected.ravel())[0,1]);flipped=float(np.corrcoef(pixels[::-1].ravel(),expected.ravel())[0,1])
assert flipped>.995 and flipped>direct+.1,(direct,flipped)
print('PNG/FITS orientation',direct,flipped,flush=True)
header=fits.getheader(OUT/'source.fits');header['CRVAL1']=180.;header['CRVAL2']=10.
source=OUT/'legacy-covered.fits';fits.writeto(source,np.zeros((3,32,40),dtype='f4'),header,overwrite=True)
cache=OUT/'live-cache'
product=dict(hips='CDS/P/DESI-Legacy-Surveys/DR10/g',rgb=False,native=.262,survey='LEGACY',variant='Legacy g')
record,pixel=worker.metadata(product,cache)
extra=worker.cutout(dict(source=str(source)),dict(bounds=[[0,0,0],[40,32,3]]),cache,product,record,pixel)
assert extra['stats']['coverage']=='data',extra['stats']
(OUT/'legacy-covered-result.json').write_text(json.dumps(extra,indent=2),encoding='utf-8')
(OUT/'live-details.json').write_text(json.dumps(dict(png_fits_correlation=flipped,unflipped_correlation=direct,legacy=extra['stats']),indent=2),encoding='utf-8')
print('LEGACY COVERED',extra['stats'],flush=True)
