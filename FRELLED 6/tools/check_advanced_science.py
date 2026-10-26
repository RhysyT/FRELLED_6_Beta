"""Small scientific fixtures and actual external sparse export/cache checks."""
from regression_paths import work as check_work
from pathlib import Path
import json
import sys
import types
import subprocess
import numpy as np
from astropy.io import fits
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
OUT=check_work('viewer-checks/advanced')
OUT.mkdir(parents=True,exist_ok=True)
pkg=types.ModuleType('viewer'); pkg.__path__=[str(ROOT/'viewer')]; sys.modules['viewer']=pkg
from viewer import sampling, cache, transfer
from viewer.fits_data import scale_cube
report={}
for factor, counts in ((0,[80,270,300]),(1,[80,90,100]),(2,[40,45,50])):
    assert [len(v) for v in sampling.indices([80,270,300],factor).values()]==counts
assert sampling.indices([10,2,7],1)=={'XY':[0,5],'XZ':[0,1],'ZY':[0,3,6]}
assert sampling.indices([1,1,1],100)=={'XY':[0],'XZ':[0],'ZY':[0]}
for bad in (-1,1.5,True):
    try: sampling.indices([5,8,11],bad)
    except ValueError: pass
    else: raise AssertionError(bad)
report['sampling']=True
source=OUT/'tiny.fits'
data=np.linspace(-.2,1.2,5*8*11).reshape(5,8,11)
data[0,0,:3]=[np.nan,-np.inf,np.inf]
if not source.exists():
    fits.PrimaryHDU(data).writeto(source)
settings=dict(low=-.1,high=1.,log=False)
request=dict(version=2,operation='export',source=str(source.resolve()),source_identity=cache.identity(source),
             exporter=cache.exporter_id(),settings=settings,workers=2,sparse_factor=0,projections=list(sampling.AXIS))
cache_root=OUT/'science-cache'
cache_root.mkdir(exist_ok=True)

def run(label, **changes):
    from viewer.naming import cache_name
    folder=cache_root/cache_name(source,'export',label)
    folder.mkdir(exist_ok=True)
    req=dict(request,**changes,directory=str(folder.resolve()))
    (folder/'request.json').write_text(json.dumps(req),encoding='utf-8')
    result=subprocess.run([sys.executable,str(ROOT/'viewer/External_RenderImages.py'),'--request',str(folder/'request.json'),
        '--result',str(folder/'result.json')],capture_output=True,text=True,timeout=90)
    (folder/'test-process.log').write_text(result.stdout+result.stderr,encoding='utf-8')
    assert result.returncode==0,result.stdout+result.stderr
    manifest=json.loads((folder/'result.json').read_text())
    cache.validate(folder,manifest,req)
    encoded=scale_cube(data,settings['low'],settings['high'],settings['log'])
    for projection,paths in manifest['projections'].items():
        for i,path in zip(manifest['indices'][projection],paths):
            expected={'XY':lambda:encoded[i,:,:],'XZ':lambda:encoded[:,i,:],'ZY':lambda:encoded[:,:,i]}[projection]()
            with Image.open(path) as im: assert np.array_equal(np.asarray(im),np.flipud(expected))
    assert not (folder/'scalar-working.npy').exists()
    return folder,manifest

folder,dense=run('dense')
_,sparse=run('sparse',sparse_factor=2,projections=['XZ'],workers=1)
assert list(sparse['projections'])==['XZ'] and sparse['indices']['XZ']==[0,2,4,6]
resolved=cache.resolve(cache_root,dict(request,sparse_factor=2),['XY','XZ','ZY'])
assert resolved['indices']==sampling.indices(list(data.shape),2)
# Corrupt one required file and preserve the other usable projections.
path=Path(dense['projections']['ZY'][0]); saved=path.read_bytes(); path.write_bytes(b'broken')
assert set(cache.resolve(cache_root,request,['XY','XZ','ZY'])['projections'])=={'XY','XZ'}
path.write_bytes(saved)
assert cache.resolve(cache_root,dict(request,source_identity=dict(request['source_identity'],size=0))) is None
assert cache.resolve(cache_root,dict(request,settings=dict(settings,high=2))) is None
# Legacy reader is contiguous; a legacy source fingerprint is explicitly supported.
legacy=dict(dense,version=1)
for key in ('indices','encoding','sparse_factor'): legacy.pop(key,None)
assert sampling.normalize(legacy)['indices']==sampling.indices(list(data.shape))
assert cache.resolve(cache_root,dict(request,settings=dict(settings,log=True)))['settings']['log'] is False
assert cache.resolve(cache_root,dict(request,settings=dict(settings,log=True)),exact_log=True) is None
# Real version-1 cache compatibility, not just normalization.
original_request=(folder/'request.json').read_text()
original_result=(folder/'result.json').read_text()
legacy_request=json.loads(original_request)
legacy_request.update(version=1, exporter=next(iter(cache.LEGACY_EXPORTERS)))
(folder/'request.json').write_text(json.dumps(legacy_request))
(folder/'result.json').write_text(json.dumps(legacy))
assert cache.resolve(cache_root,dict(request,sparse_factor=2),['XY'])['indices']['XY']==[0,2,4]
(folder/'request.json').write_text(original_request)
# Unrecognized encoding is never used; insufficient sparse coverage is rejected.
(folder/'result.json').write_text(json.dumps(dict(dense,encoding='unknown')))
assert cache.resolve(cache_root,request,['XY']) is None
assert cache.resolve(cache_root,request,['XZ']) is None
(folder/'result.json').write_text(original_result)
report['version1_cache_and_encoding_rejection']=True
report['export_orientation_and_cache']=True
errors=[]
for a,b in ((.001,1.),(-.1,1.),(0.,1.),(1.,1.0001),(1e6,1e6+10)):
    raw=np.linspace(a,b,4097)
    for stored_log in (False,True):
        settings2=dict(low=a,high=b,log=stored_log)
        encoded=scale_cube(raw.reshape(1,1,-1),a,b,stored_log).reshape(-1)/65535.
        boost=abs(a)+1e-10 if a<=0 else 0
        if stored_log:
            decoded=np.exp(np.log(a+boost)+encoded*(np.log(b+boost)-np.log(a+boost)))-boost
        else: decoded=a+encoded*(b-a)
        for target_log in (False,True):
            lo=a+.13*(b-a); hi=a+.81*(b-a)
            expected=np.clip(decoded,lo,hi)
            if target_log:
                # Live logarithmic offsets depend on the live range. The export
                # offset is used only for decoding stored logarithmic PNGs.
                start=lo if lo>0 else 1e-10
                expected=np.log1p((expected-lo)/start)/np.log1p((hi-lo)/start)
            else: expected=(expected-lo)/(hi-lo)
            got=transfer.remap(encoded,settings2,lo,hi,target_log)
            error=float(np.max(abs(expected-got)))
            assert error<2e-8,(settings2,target_log,error)
            errors.append(error)
report['transfer_reference_max_error']=max(errors)
(OUT/'science.json').write_text(json.dumps(report,indent=2))
print('ADVANCED_SCIENCE_PASSED',report,flush=True)
