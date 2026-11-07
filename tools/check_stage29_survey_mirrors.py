"""Offline metadata/cutout mirror failures, payload validation and cache reuse."""
import json
from pathlib import Path
import sys
import types
from unittest.mock import patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlparse
import numpy as np
from astropy.io import fits
from PIL import Image
sys.dont_write_bytecode=True
REPO=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer');package.__path__=[str(REPO/'FRELLED 6/viewer')];sys.modules['viewer']=package
from viewer import survey_catalog, survey_worker as worker, work_paths
OUT=work_paths.directory('Stage29 survey mirrors');checks=[]
def check(name,value):
    assert value,name
    checks.append(name)
def cache(name):
    path=OUT/name;path.mkdir(parents=True,exist_ok=True)
    # A fresh run's disposable subdirectory avoids reusing an earlier test response.
    from uuid import uuid4
    path=path/uuid4().hex[:8];path.mkdir()
    return path
def record(hips):return dict(ID=hips,hips_order=10,hips_tile_width=512,hips_tile_format='png fits',obs_title='Fixture')
calls=[]
def metadata_fetch(url,path,**kwargs):
    calls.append(url)
    if url.startswith(worker.METADATA_ENDPOINTS[0]):raise URLError('primary timed out')
    hips=parse_qs(urlparse(url).query)['ID'][0]
    Path(path).write_text(json.dumps([record(hips)]),encoding='utf-8')
check('Only the two CDS mirrors are configured',len(worker.METADATA_ENDPOINTS)==len(worker.ENDPOINTS)==2 and
      {urlparse(u).hostname for u in worker.METADATA_ENDPOINTS}=={urlparse(u).hostname for u in worker.ENDPOINTS})
with patch.object(worker,'fetch',side_effect=metadata_fetch):
    for name,entry in survey_catalog.CATALOG.items():
        for rgb in (True,False):
            hips=entry['root']+'/'+(entry['rgb'] if rgb else entry['bands'][0])
            product=dict(hips=hips,rgb=rgb,native=entry['native'],variant=name,survey=name)
            folder=cache(name+str(rgb));calls.clear()
            result,pixel=worker.metadata(product,folder)
            check(name+(' RGB' if rgb else ' band')+' metadata falls back',result['ID']==hips and pixel>=entry['native'] and
                  len(calls)==2 and calls[1].startswith(worker.METADATA_ENDPOINTS[1]))
            calls.clear();worker.metadata(product,folder)
            check(name+(' RGB' if rgb else ' band')+' fresh cache avoids network',not calls)

product=dict(hips='CDS/P/DSS2/red',rgb=False,native=1.,variant='DSS2 Red',survey='DSS2')
folder=cache('bad-primary');calls.clear()
def invalid_primary(url,path,**kwargs):
    if url.startswith(worker.METADATA_ENDPOINTS[0]):
        calls.append(url);Path(path).write_text('invalid JSON',encoding='utf-8')
    else:metadata_fetch(url,path,**kwargs)
with patch.object(worker,'fetch',side_effect=invalid_primary):
    result,_=worker.metadata(product,folder)
check('Malformed primary metadata falls back',result['ID']==product['hips'] and len(calls)==2)
folder=cache('both-metadata-down')
with patch.object(worker,'fetch',side_effect=URLError('connection timed out')):
    try:worker.metadata(product,folder)
    except ValueError as exc:
        message=str(exc)
        check('Metadata error identifies stage and both hosts',all(v in message for v in ('metadata','alasky.cds.unistra.fr','alaskybis.cds.unistra.fr','connection timed out')))
    else:raise AssertionError('Both metadata failures were ignored')
check('Failed metadata leaves no cached record',not list(folder.glob('*.json')))

custom=dict(hips='https://custom.example/hips',rgb=False,native=None)
calls.clear()
def custom_fetch(url,path,**kwargs):
    calls.append(url);Path(path).write_text('hips_order=10\nhips_tile_width=512\nhips_tile_format=fits\ns_pixel_scale=0.001\n',encoding='utf-8')
with patch.object(worker,'fetch',side_effect=custom_fetch):worker.metadata(custom,cache('custom'))
check('Explicit Custom URL retains its own metadata source',calls==['https://custom.example/hips/properties'])

source=OUT/'source.fits'
header=fits.Header(dict(CTYPE1='RA---TAN',CTYPE2='DEC--TAN',CTYPE3='FREQ',CUNIT1='deg',CUNIT2='deg',CUNIT3='Hz',
                        CRPIX1=10.5,CRPIX2=8.5,CRPIX3=1.,CRVAL1=180.,CRVAL2=10.,CRVAL3=1.4e9,
                        CDELT1=-1/3600,CDELT2=1/3600,CDELT3=1e4))
fits.writeto(source,np.zeros((3,16,20),dtype='f4'),header,overwrite=True)
request=dict(source=str(source),max_side=64);item=dict(bounds=[[0,0,0],[20,16,3]])
def payload(url,path):
    query=parse_qs(urlparse(url).query);width,height=int(query['width'][0]),int(query['height'][0])
    if query['format']==['png']:Image.new('RGBA',(width,height),(60,120,180,255)).save(path)
    else:fits.writeto(path,np.arange(width*height,dtype='f4').reshape(height,width),fits.Header(json.loads(query['wcs'][0])),overwrite=True)
def cutout_fetch(url,path,**kwargs):
    calls.append(url)
    if url.startswith(worker.ENDPOINTS[0]):raise URLError('primary timed out')
    payload(url,path)
for rgb in (False,True):
    product=dict(product,rgb=rgb,hips='CDS/P/DSS2/'+('color' if rgb else 'red'))
    folder=cache('cutout'+str(rgb));calls.clear()
    with patch.object(worker,'fetch',side_effect=cutout_fetch):
        result=worker.cutout(request,item,folder,product,record(product['hips']),1.)
    check(('RGB' if rgb else 'FITS')+' cutout uses mirror and validates payload',len(calls)==2 and not result['cache_hit'] and Path(result['path']).is_file())
    if not rgb:check('Mirror FITS retains requested WCS',result['stats']['returned_wcs_error_pixels']<.1)
    with patch.object(worker,'fetch',side_effect=AssertionError('Network must not be used for cached cutouts')):
        hit=worker.cutout(request,item,folder,product,record(product['hips']),1.)
    check(('RGB' if rgb else 'FITS')+' cached cutout works with hosts unavailable',hit['cache_hit'])

calls.clear();folder=cache('bad-primary-cutout')
def invalid_cutout(url,path,**kwargs):
    calls.append(url)
    if url.startswith(worker.ENDPOINTS[0]):Path(path).write_bytes(b'not an image')
    else:payload(url,path)
with patch.object(worker,'fetch',side_effect=invalid_cutout):
    result=worker.cutout(request,item,folder,product,record(product['hips']),1.)
check('Invalid primary cutout retries validated mirror',len(calls)==2 and result['stats']['format']=='png')
folder=cache('both-cutouts-down')
with patch.object(worker,'fetch',side_effect=URLError('connection timed out')):
    try:worker.cutout(request,item,folder,product,record(product['hips']),1.)
    except ValueError as exc:
        message=str(exc)
        check('Cutout error identifies stage and both hosts',all(v in message for v in ('cutout','alasky.cds.unistra.fr','alaskybis.cds.unistra.fr','connection timed out')))
    else:raise AssertionError('Both cutout failures were ignored')
check('Failed cutouts leave no payload',not list(folder.iterdir()))
(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2),encoding='utf-8')
print('STAGE29_SURVEY_MIRROR_CHECKS',len(checks))
