"""Deterministic provider protocol, WCS, cache and fallback checks; optional live smoke."""
import json
import os
from pathlib import Path
import sys
import types
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import survey_backups as backup, survey_worker as worker, survey_catalog as catalog, survey_science as science, work_paths

OUT = work_paths.job('s31-backups')
checks = []
def check(value, label):
    assert value, label
    checks.append(label)

def fixture(name, matrix=None, galactic=False, longitude=143.042):
    w = WCS(naxis=3)
    w.wcs.ctype = ['GLON-TAN', 'GLAT-TAN', 'FREQ'] if galactic else ['RA---TAN', 'DEC--TAN', 'FREQ']
    w.wcs.crpix = [12.5, 8.5, 1]; w.wcs.crval = [longitude, 21.5, 1.4e9]
    w.wcs.cdelt = [-1/3600, 1/3600, 1e4]
    if matrix is not None:
        w.wcs.pc = [[*matrix[0], 0], [*matrix[1], 0], [0, 0, 1]]
    path = OUT/(name+'.fits')
    fits.writeto(path, np.ones((3,16,24), dtype='f4'), w.to_header())
    return path

source = fixture('source')
def product(family='DSS2', rgb=False, band=None):
    entry = catalog.CATALOG[family]
    selected = entry['rgb'] if rgb else band or entry['bands'][0]
    return dict(hips=entry['root']+'/'+selected, rgb=rgb, native=entry['native'], survey=family,
                variant=family+' '+('RGB' if rgb else selected))

def request(name, p=None, src=source, regions=None):
    directory = OUT/name; directory.mkdir()
    return directory, dict(source=str(src), product=p or product(), max_side=64, cache=str(directory/'cache'),
                          regions=regions or [dict(bounds=[[0,0,0],[24,16,3]])])

def tan(ra, dec, width, height, scale):
    w = WCS(naxis=2); w.wcs.ctype = ['RA---TAN', 'DEC--TAN']
    w.wcs.crpix = [(width+1)/2, (height+1)/2]; w.wcs.crval = [ra, dec]
    w.wcs.cdelt = [-scale/3600, scale/3600]
    return w

class Network:
    def __init__(self, metadata_down=True, reject=(), fault=None):
        self.metadata_down = metadata_down; self.reject = reject; self.fault = fault
        self.calls = []; self.sky = None
    def __call__(self, url, path, **kwargs):
        self.calls.append(url)
        parsed = urlparse(url); q = {k:v[0] for k,v in parse_qs(parsed.query).items()}
        path = Path(path)
        if 'cds.unistra.fr' in parsed.netloc:
            if 'ID' in q and not self.metadata_down:
                path.write_text(json.dumps([dict(ID=q['ID'], hips_order=10, hips_tile_width=512, hips_tile_format='fits png', s_pixel_scale=2/3600)]))
                return
            raise OSError('controlled CDS outage')
        if any(host in parsed.netloc for host in self.reject):
            raise OSError('controlled provider outage')
        band = None; bands = None
        if 'legacysurvey' in parsed.netloc:
            width, height = int(q['width']), int(q['height'])
            w = tan(float(q['ra']), float(q['dec']), width, height, float(q['pixscale']))
            bands = q.get('bands', 'nf' if q['layer']=='galex' else 'griz' if q['layer']=='ls-dr10' else 'gri')
            image = 'jpeg-cutout' in parsed.path
        elif 'stsci' in parsed.netloc:
            if 'filenames' in parsed.path:
                path.write_text('projcell subcell filter filename\n'+''.join(f'1 2 {b} /data/stack.{b}.fits\n' for b in q['filters']))
                return
            width = height = int(q['size'])
            w = tan(float(q['ra']), float(q['dec']), width, height, .25)
            band = q['red'].split('.')[-2]
            image = q['format'] == 'jpg'
        elif 'cgi-bin' in parsed.path:
            width, height = map(int,q['Pixels'].split(','))
            ra, dec = map(float,q['Position'].split(','))
            w = tan(ra,dec,width,height,float(q['Size'].split(',')[0])*3600/width)
            self.sky = (width,height,w,q['Survey'].split(','))
            if q['Return'] == 'filename':
                path.write_text('controlled_stem'); return
            band = q['Survey']; image = False
        else:
            width,height,w,surveys = self.sky
            image = parsed.path.endswith('.jpg')
            band = surveys[0 if image else int(parsed.path.rsplit('_',1)[-1].split('.')[0])-1]
        yy,xx = np.mgrid[:height,:width]
        if image:
            if self.fault == 'missing-rgb':
                raise OSError('Provider RGB unavailable, scalar companions still available')
            # These bytes model an EXTERNAL provider RGB, unrelated to scalar values.
            rgb = np.stack([xx*2 % 255, yy*3 % 255, np.full_like(xx,111)], axis=2).astype('u1')
            if self.fault == 'grayscale':
                Image.fromarray(rgb[::-1,:,0]).save(path, format='PNG')
            else:
                Image.fromarray(rgb[::-1]).save(path, format='PNG')
            return
        header = w.to_header(); data = (10+xx+2*yy).astype('f4')
        if bands:
            header['BANDS'] = bands
            for i,b in enumerate(bands): header['BAND'+str(i)] = b
            if len(bands)>1: data = np.stack([data+i*100 for i in range(len(bands))])
            if self.fault == 'wrong-band': header['BANDS'] = 'x'
        elif 'stsci' in parsed.netloc:
            header['HIERARCH FPA.FILTER'] = band+'.00000' if self.fault != 'wrong-band' else 'x.00000'
        else:
            header['HISTORY'] = 'Survey: '+(band if self.fault != 'wrong-band' else 'wrong-survey')
        if self.fault == 'wrong-wcs': header['CRVAL1'] += .1
        if self.fault == 'partial': data[..., :width//2] = np.nan
        if self.fault == 'empty': data[:] = np.nan
        if self.fault == 'shape': data = data[..., :-1]
        fits.writeto(path, data, header, overwrite=True)

if '--live' in sys.argv:
    evidence = []
    for family,rgb in [('LEGACY',False),('GALEX',True),('PANSTARRS',True),('DSS2',False),('2MASS',True)]:
        if '--survey' in sys.argv and family != sys.argv[sys.argv.index('--survey')+1]:
            continue
        p = product(family,rgb); directory, req = request('live-'+family,p)
        grid = science.grid(source, req['regions'][0]['bounds'],p['native'],32)
        cache = Path(req['cache']); cache.mkdir()
        provider = backup.routes(p)[0]
        try:
            result = backup.cutout(provider,p,grid,cache,directory,worker.fetch,worker.validate,worker.write_json)
            evidence.append(dict(family=family,rgb=rgb,ok=True,result=result))
            print('LIVE',family,rgb,'OK',result['stats'],flush=True)
        except Exception as exc:
            evidence.append(dict(family=family,rgb=rgb,ok=False,error=str(exc)))
            print('LIVE',family,rgb,type(exc).__name__,str(exc),flush=True)
        (OUT/'live.json').write_text(json.dumps(evidence,indent=2))
    (work_paths.root()/'s31-backups-live-latest.txt').write_text(str(OUT))
    print('Evidence:',OUT,flush=True)
    sys.exit()

examples = []
# Every named band, both modes and all production provider protocols.
for family,entry in catalog.CATALOG.items():
    for selected in [None,*entry['bands']]:
        p = product(family,selected is None,selected)
        directory,req = request(family+'-'+str(selected),p)
        net = Network()
        with patch.object(worker,'fetch',side_effect=net):
            result = worker.run(req,directory)['results'][0]
        check(result['source']==backup.routes(p)[0] and result['product']==p, family+' '+str(selected)+' metadata outage preserves survey and mode')
        check(result['grid']['minimum_pixel_arcsec']==entry['native'] and min(result['grid']['pixel_arcsec'])>=entry['native'], family+' '+str(selected)+' local native sampling')
        calls = len(net.calls)
        with patch.object(worker,'fetch',side_effect=net):
            cached = worker.run(req,directory)['results'][0]
        check(cached['cache_hit'] and cached['source'].endswith(' cache') and len(net.calls)==calls+2, family+' '+str(selected)+' cache reused after CDS attempts')
        check(Path(result['path']).name.startswith('backup-') and result['attribution']['rgb']==p['rgb'],family+' '+str(selected)+' separate cache and provenance')
        examples.append(result)

for family in ('SDSS','PANSTARRS'):
    directory,req = request('secondary-'+family,product(family,True))
    net=Network(reject=('skyview','stsci'))
    with patch.object(worker,'fetch',side_effect=net): result=worker.run(req,directory)['results'][0]
    check(result['source']=='Legacy Surveys',family+' independent provider failure reaches eligible viewer')
    for b in ('u','z') if family=='SDSS' else ('z','y'):
        check(backup.routes(product(family,False,b))==[backup.routes(product(family,True))[0]],family+' '+b+' has no incomplete viewer route')

# Metadata available, both cutout hosts fail, retaining metadata's coarser sampling.
directory,req=request('cutout-outage',product('GALEX',True))
net=Network(metadata_down=False)
with patch.object(worker,'fetch',side_effect=net): result=worker.run(req,directory)['results'][0]
check(any('hips2fits' in u for u in net.calls) and result['source']=='Legacy Surveys','Cutout outage reaches backup after both CDS image hosts')
check(result['grid']['minimum_pixel_arcsec']>req['product']['native'],'Cutout fallback retains the CDS metadata sampling floor')

for provider,family in [('Legacy Surveys','LEGACY'),('STScI Pan-STARRS','PANSTARRS'),('NASA SkyView','DSS2')]:
    for rgb in (False,True):
        for fault in ('wrong-band','wrong-wcs','shape','empty')+ (('grayscale','missing-rgb') if rgb else ()):
            directory,req=request(f'bad-{family}-{rgb}-{fault}',product(family,rgb))
            net=Network(fault=fault,reject=('legacysurvey',) if family=='PANSTARRS' else ())
            try:
                with patch.object(worker,'fetch',side_effect=net): worker.run(req,directory)
            except worker.BackupFailure: pass
            else: raise AssertionError(f'{family} {rgb} accepted {fault}')
            check(not list(Path(req['cache']).glob('backup-*')),f'{family} {rgb} rejects {fault} without publishing cache')

# Numeric reprojection using asymmetric affine data, rotated/sheared/wrapped/frame WCS.
for name,matrix,galactic in [('ordinary',None,False),('sheared',[[.8,-.6],[.3,1.1]],False),('rotated',[[0,-1],[1,0]],False),('galactic',None,True),('wrap',None,False)]:
    src=fixture(name+'-alignment',matrix,galactic, .00001 if name=='wrap' else 143.042)
    grid=science.grid(src,[[0,0,0],[24,16,3]],1.)
    plan=backup.envelope(grid,min(grid['pixel_arcsec']),512)
    sy,sx=np.mgrid[:plan['height'],:plan['width']]
    data=(10+sx+2*sy).astype('f4');valid=np.ones(data.shape,dtype=bool)
    output,stats=backup.reproject(data,valid,plan['wcs'],grid,False)
    y,x=np.mgrid[:grid['height'],:grid['width']]
    px,py=plan['wcs'].world_to_pixel(WCS(grid['wcs']).pixel_to_world(x,y))
    check(np.max(abs(output-(10+px+2*py)))<1e-4 and not stats['partial_coverage'],name+' analytic scalar orientation and full target coverage')
    rgb=np.stack([sx*2,sy*3,np.full_like(sx,111)],axis=2).astype('u1')
    output,stats=backup.reproject(rgb,valid,plan['wcs'],grid,True)
    check(np.max(abs(output[:,:,0]-2*px))<=.51 and np.max(abs(output[:,:,1]-3*py))<=.51 and np.all(output[:,:,2]==111),name+' provider RGB geometry without band assembly')
    # Check envelope boundaries, not only pixel centres.
    x,y=np.meshgrid(np.linspace(-.5,grid['width']-.5,33),np.linspace(-.5,grid['height']-.5,33))
    px,py=plan['wcs'].world_to_pixel(WCS(grid['wcs']).pixel_to_world(x,y))
    check(px.min()>1 and py.min()>1 and px.max()<plan['width']-2 and py.max()<plan['height']-2,name+' envelope encloses entire footprint with margin')

for family in ('LEGACY','PANSTARRS','DSS2'):
    for rgb in (False,True):
        directory,req=request(f'partial-{family}-{rgb}',product(family,rgb))
        net=Network(fault='partial')
        with patch.object(worker,'fetch',side_effect=net): result=worker.run(req,directory)['results'][0]
        check(result['stats']['partial_coverage'] and 0<result['stats']['covered_pixels']<result['stats']['total_pixels'],family+' '+str(rgb)+' partial coverage recorded')
        if rgb:
            rgba=np.array(Image.open(result['path']))
            check(set(np.unique(rgba[:,:,3]))=={0,255},family+' RGB missing coverage is transparent')
        else:
            check(np.isnan(fits.getdata(result['path'])).any(),family+' scalar missing coverage remains NaN')

grid=science.grid(source,[[0,0,0],[24,16,3]],1.)
for limit,square in [(10,False),(10,True)]:
    try: backup.envelope(grid,1.,limit,square)
    except ValueError: check(True,'Provider size refusal '+str(square))
    else: raise AssertionError('Oversize provider footprint accepted')
check(not backup.routes(dict(hips='custom',rgb=True,survey='CUSTOM',native=None)),'Custom HiPS has no invented independent equivalent')

for rgb in (False,True):
    directory,req=request('cache-separation-'+str(rgb),product('DSS2',rgb))
    net=Network()
    with patch.object(worker,'fetch',side_effect=net): first=worker.run(req,directory)['results'][0]
    cds_key=worker.hashlib.sha256(json.dumps(dict(version=worker.VERSION,hips=req['product']['hips'],rgb=rgb,grid=first['grid']),sort_keys=True).encode()).hexdigest()
    cds=Path(req['cache'])/(cds_key+('.png' if rgb else '.fits'))
    cds.write_bytes(b'preserved CDS product sentinel')
    # Corrupt only coverage, retaining dimensions/type/WCS. It must be refetched.
    if rgb:
        Image.new('RGBA',(first['grid']['width'],first['grid']['height']),(0,0,0,0)).save(first['path'])
    else:
        fits.writeto(first['path'],np.full((first['grid']['height'],first['grid']['width']),np.nan,dtype='f4'),fits.Header(first['grid']['wcs']),overwrite=True)
    calls=len(net.calls)
    with patch.object(worker,'fetch',side_effect=net): repaired=worker.run(req,directory)['results'][0]
    check(not repaired['cache_hit'] and len(net.calls)>calls+2,'Corrupted '+str(rgb)+' backup coverage is retrieved again')
    check(cds.read_bytes()==b'preserved CDS product sentinel','Backup '+str(rgb)+' never overwrites the CDS cache identity')

# Multi-region failure returns no result envelope, so the Blender transaction cannot commit a subset.
directory,req=request('multi-region',product('PANSTARRS',False,'y'),regions=[dict(bounds=[[0,0,0],[24,16,3]]),dict(bounds=[[0,0,0],[2400,1600,3]])])
with patch.object(worker,'fetch',side_effect=Network()):
    try: worker.run(req,directory)
    except worker.BackupFailure: check(True,'Later region failure prevents partial result commit')
    else: raise AssertionError('Partial multi-region request succeeded')

(OUT/'checks.json').write_text(json.dumps(dict(count=len(checks),checks=checks),indent=2))
(OUT/'examples.json').write_text(json.dumps(examples,indent=2))
(work_paths.root()/'s31-backups-latest.txt').write_text(str(OUT))
print('STAGE31 SURVEY BACKUPS PASSED:',len(checks),'Evidence:',OUT,flush=True)
