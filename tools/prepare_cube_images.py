"""Convert only the supplied M33 or NGC2903 FITS cube into 16-bit slice PNGs."""
import argparse
import json
import time
from astropy.io import fits
from PIL import Image
from master_cube_common import DATASETS,OUT
import numpy as np
parser=argparse.ArgumentParser()
parser.add_argument('dataset',choices=DATASETS)
args=parser.parse_args()
config=DATASETS[args.dataset]
dest=OUT/'images'/args.dataset
dest.mkdir(parents=True,exist_ok=True)
started=time.perf_counter()
with fits.open(config['source'],mode='readonly',memmap=True) as hdus:
    raw=hdus[0].data
    assert raw.shape==config['shape'] # Never create a synthetic 8k image cube.
    encoded=np.empty(raw.shape,dtype=np.uint16)
    for z in range(raw.shape[0]):
        values=raw[z].astype(np.float64)
        valid=np.isfinite(values)&(values>config['low'])
        scaled=np.zeros(values.shape)
        if config['log']:
            scaled[valid]=(np.log10(values[valid])-np.log10(config['low']))/(np.log10(config['high'])-np.log10(config['low']))
        else:
            scaled[valid]=(values[valid]-config['low'])/(config['high']-config['low'])
        encoded[z]=np.rint(np.clip(scaled,0,1)*65535).astype(np.uint16)
scale_seconds=time.perf_counter()-started
t=time.perf_counter()
for p,axis in (('XY',0),('XZ',1),('ZY',2)):
    for i in range(encoded.shape[axis]):
        Image.fromarray(np.flipud(np.take(encoded,i,axis=axis)).copy()).save(dest/f'{p}_{i:05d}.png')
report=dict(dataset=args.dataset,shape_zyx=config['shape'],fits_and_scale_seconds=scale_seconds,
            png_write_seconds=time.perf_counter()-t,total_seconds=time.perf_counter()-started,
            image_count=sum(config['shape']),maximum_opacity='Not baked: the material multiplies the image scalar by 0.1.')
(dest/'generation.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report),flush=True)
