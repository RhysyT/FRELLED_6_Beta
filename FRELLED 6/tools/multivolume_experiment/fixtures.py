"""Structured, deterministic fixtures and measured stock-exporter preparation."""
from pathlib import Path
import sys,json,time,subprocess,hashlib
import numpy as np
from astropy.io import fits
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'work/viewer-checks/multivolume-step1'
sys.path.insert(0,str(ROOT/'viewer'))
from fits_data import scale_cube
from worker_config import default_workers

def main():
    out=OUT/'fixtures';out.mkdir(parents=True,exist_ok=True)
    grid=np.linspace(-1,1,100,dtype=np.float64);z,y,x=np.meshgrid(grid,grid,grid,indexing='ij')
    records=[]
    for v in range(8):
        angle=v*np.pi/4;u=x*np.cos(angle)+y*np.sin(angle);w=-x*np.sin(angle)+y*np.cos(angle)
        cloud=np.exp(-((u-.28*np.cos(angle))/.36)**2-((w+.24*np.sin(angle))/.25)**2-((z-.25*np.sin(angle+.4))/.37)**2)
        filament=np.exp(-((w-.25*z)/.13)**2-((z+.35*u-.18*np.cos(angle))/.16)**2-(u/.85)**4)
        radius=np.sqrt((u+.15)**2+(w-.12)**2+(.9*z)**2)
        shell=np.exp(-((radius-(.5+.025*v))/.09)**2)*np.exp(-((z-.2*np.cos(angle))/.65)**2)
        raw=np.clip(.85*cloud+.40*filament+.13*shell+.025*np.exp(-(x*x+y*y+z*z)/.9),0,1)
        raw[raw<.035]=0
        path=out/f'cloud-{v+1}.fits';fits.writeto(path,raw.astype(np.float32),overwrite=True)
        settings=dict(low=0.,high=1.,log=bool(v%2))
        encoded=scale_cube(raw.astype(np.float32),**dict(low=0,high=1,logarithmic=settings['log']))
        np.save(out/f'cloud-{v+1}-encoded.npy',encoded)
        dest=out/f'cloud-{v+1}-png';dest.mkdir(exist_ok=True)
        request=dict(version=2,operation='export',source=str(path),directory=str(dest),settings=settings,projections=['XY','XZ','ZY'],sparse_factor=0,workers=default_workers())
        req=dest/'request.json';req.write_text(json.dumps(request));result=dest/'result.json'
        start=time.perf_counter()
        with (dest/'worker.log').open('w') as log:
            subprocess.run([sys.executable,str(ROOT/'viewer/External_RenderImages.py'),'--request',str(req),'--result',str(result)],stdout=log,stderr=subprocess.STDOUT,check=True)
        seconds=time.perf_counter()-start
        manifest=json.loads(result.read_text());assert manifest['success']
        records.append(dict(id=v,manifest=manifest,encoded=str(out/f'cloud-{v+1}-encoded.npy'),export_seconds=seconds,zero_fraction=float(np.mean(raw==0)),below_point1_fraction=float(np.mean(raw<.1)),mean=float(raw.mean()),fits_bytes=path.stat().st_size,png_bytes=sum(Path(p).stat().st_size for paths in manifest['projections'].values() for p in paths)))
        print('FIXTURE',v+1,round(seconds,3),'seconds',flush=True)
    (OUT/'fixtures.json').write_text(json.dumps(records,indent=2))
    print('FIXTURES_READY',flush=True)
if __name__=='__main__':main()
