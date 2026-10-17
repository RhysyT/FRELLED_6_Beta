"""Two aligned derived M33 crops, original FITS read only; no random noise."""
from pathlib import Path
import sys,json,time,subprocess
import numpy as np
from astropy.io import fits
sys.path.insert(0,str(Path(__file__).resolve().parent));from fixtures import ROOT,OUT,scale_cube,default_workers
source=ROOT.parent/'FRELLED_v5.0.2_reference/M33.fits'
raw=fits.getdata(source).squeeze();assert raw.shape==(80,270,300)
cube=np.zeros((100,100,100),dtype=np.float32);cube[:80]=np.nan_to_num(raw[:,85:185,100:200]);cube=np.clip(cube,0,1);cube[cube<.001]=0
# Second field preserves registration and supplies a smooth intensity weighting;
# it is a derived stress fixture, not a second observed tracer.
z,y,x=np.mgrid[:100,:100,:100];weight=.25+.75*np.exp(-((x-65)/35)**2-((y-40)/45)**2)
records=[];out=OUT/'m33-fixtures';out.mkdir(exist_ok=True)
for v,data in enumerate((cube,(cube*weight).astype(np.float32))):
    path=out/f'm33-derived-{v}.fits';fits.writeto(path,data,overwrite=True);settings=dict(low=0.,high=1.,log=bool(v))
    encoded=scale_cube(data,low=0,high=1,logarithmic=bool(v));encoded_path=out/f'm33-derived-{v}-encoded.npy';np.save(encoded_path,encoded)
    dest=out/f'slices-{v}';dest.mkdir(exist_ok=True);req=dest/'request.json';result=dest/'result.json'
    req.write_text(json.dumps(dict(version=2,operation='export',source=str(path),directory=str(dest),settings=settings,projections=['XY','XZ','ZY'],sparse_factor=0,workers=default_workers())))
    start=time.perf_counter()
    with (dest/'worker.log').open('w') as log:subprocess.run([sys.executable,str(ROOT/'viewer/External_RenderImages.py'),'--request',str(req),'--result',str(result)],stdout=log,stderr=subprocess.STDOUT,check=True)
    seconds=time.perf_counter()-start;manifest=json.loads(result.read_text());assert manifest['success']
    records.append(dict(id=v,manifest=manifest,encoded=str(encoded_path),export_seconds=seconds,zero_fraction=float(np.mean(data==0)),appearance=dict(log_scale=True,low=.001,high=1.),source_note='M33[:,85:185,100:200], trailing 20 channels zero-padded; second field weighted on same grid'))
(OUT/'m33-fixtures.json').write_text(json.dumps(records,indent=2));print('M33_DERIVED_READY',flush=True)
