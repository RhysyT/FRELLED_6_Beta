"""Small exact-value checks, run with standalone scientific Python."""
from regression_paths import work as check_work
from pathlib import Path
import sys
import json
import subprocess
import numpy as np
from astropy.io import fits
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'viewer'))
from fits_data import select_cube, compute_levels, scale_cube
OUT=check_work('viewer-checks/science')
OUT.mkdir(parents=True,exist_ok=True)
data=np.arange(24,dtype=float).reshape(2,3,4)
fits.writeto(OUT/'asymmetric.fits',data,overwrite=True)
read,meta=select_cube(OUT/'asymmetric.fits')
np.testing.assert_array_equal(read,data)
assert compute_levels(data,50,95)==(11.5,21.849999999999998)
sample=np.array([[[float('nan'),float('inf'),-1,0,1,2,3]]])
np.testing.assert_array_equal(scale_cube(sample,0,2,False), [[[0,0,0,0,32768,65535,65535]]])
np.testing.assert_array_equal(scale_cube(np.array([[[.01,.1,1]]]),.01,1,True),[[[0,32768,65535]]])
shifted=scale_cube(np.array([[[-2.,-1.,0.,2.]]]),-1,2,True)
assert shifted[0,0,0]==shifted[0,0,1]==0 and shifted[0,0,3]==65535
assert 0<shifted[0,0,2]<65535
for bounds in [(1,1),(2,1),(float('nan'),1)]:
    try: scale_cube(data,*bounds,False)
    except ValueError: pass
    else: raise AssertionError(bounds)
for invalid in [np.ones((2,3)),np.ones((2,2,3,4))]:
    fits.writeto(OUT/'invalid.fits',invalid,overwrite=True)
    try: select_cube(OUT/'invalid.fits')
    except ValueError: pass
    else: raise AssertionError(invalid.shape)
hdu=fits.PrimaryHDU(np.arange(24,dtype=np.int16).reshape(2,3,4))
hdu.header['BSCALE']=2; hdu.header['BZERO']=10
hdu.writeto(OUT/'scaled.fits',overwrite=True)
np.testing.assert_array_equal(select_cube(OUT/'scaled.fits')[0],data*2+10)
fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(data)]).writeto(OUT/'extension.fits',overwrite=True)
assert select_cube(OUT/'extension.fits')[1]['hdu']==1
request=dict(version=1,operation='export',source=str(OUT/'asymmetric.fits'),directory=str(OUT/'images'),
             settings=dict(low=0,high=23,log=False))
(OUT/'request.json').write_text(json.dumps(request))
subprocess.run([sys.executable,str(ROOT/'viewer/External_RenderImages.py'),'--request',str(OUT/'request.json'),
                '--result',str(OUT/'result.json')],check=True)
manifest=json.loads((OUT/'result.json').read_text())
encoded=scale_cube(data,0,23,False)
for p,axis in [('XY',0),('XZ',1),('ZY',2)]:
    assert len(manifest['projections'][p])==data.shape[axis]
    for i,path in enumerate(manifest['projections'][p]):
        np.testing.assert_array_equal(np.array(Image.open(path)),np.flipud(np.take(encoded,i,axis=axis)))
(OUT/'checks.json').write_text(json.dumps(dict(success=True,checks=['percentiles','linear','log','shifted log',
    'invalid values/ranges/shapes','BSCALE/BZERO','extension HDU','external process','three PNG orientations']),indent=2))
print('VIEWER_SCIENCE_OK')
