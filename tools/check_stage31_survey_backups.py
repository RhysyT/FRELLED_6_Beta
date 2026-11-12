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

from regression_paths import isolated_job
OUT = isolated_job('s31-backups')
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
        self.calls = []; self.sky = None; self.stem_calls = 0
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
        if 'esac.esa' in parsed.netloc:
            if parsed.path.endswith('/properties'):
                path.write_text('creator_did=ivo://CDS/P/DSS2/color\nhips_frame=equatorial\nhips_tile_width=512\nhips_tile_format=jpeg\nhips_release_date=2019-05-07T10:55Z\nhips_order=9\n')
                return
            if self.fault in ('wrong-band','wrong-wcs','empty','missing-rgb','partial'):
                raise OSError('Controlled ESA tile unavailability')
            image=Image.new('L' if self.fault=='grayscale' else 'RGB',(511 if self.fault=='shape' else 512,512),30 if self.fault=='grayscale' else (40,100,190))
            image.save(path,format='PNG'); return
        if parsed.netloc == 'skyserver.sdss.org':
            if self.fault in ('wrong-band','wrong-wcs','empty'):
                raise OSError('Controlled SDSS unavailability')
            width,height=int(q['width']),int(q['height'])
            image=True
        elif 'legacysurvey' in parsed.netloc:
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
                self.stem_calls += 1
                path.write_text('<html>Temporary service error</html>' if self.fault=='bad-stem' or
                                (self.fault=='stem-once' and self.stem_calls==1) else 'controlled_stem'); return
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
            if self.fault=='shape': rgb=rgb[:,:-1]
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
    net=Network(reject=('skyview','stsci','skyserver.sdss'))
    with patch.object(worker,'fetch',side_effect=net): result=worker.run(req,directory)['results'][0]
    check(result['source']=='Legacy Surveys',family+' independent provider failure reaches eligible viewer')
    for b in ('u','z') if family=='SDSS' else ('z','y'):
        check('Legacy Surveys' not in backup.routes(product(family,False,b)),family+' '+b+' has no incomplete viewer route')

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
            net=Network(fault=fault,reject=('legacysurvey',) if family=='PANSTARRS' else ('esac.esa',) if family=='DSS2' else ())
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
    plan=backup.envelope(grid,1.,limit,square)
    check(max(plan['width'],plan['height'])<=limit and plan['scale']>1,'Provider size reduces resolution '+str(square))
check(not backup.routes(dict(hips='custom',rgb=True,survey='CUSTOM',native=None)),'Custom HiPS has no invented independent equivalent')

# Radio-sized footprints: image pixel budgets must coarsen, never crop/refuse.
radio=OUT/'radio-sized.fits'
rw=WCS(naxis=3); rw.wcs.ctype=['RA---TAN','DEC--TAN','FREQ']
rw.wcs.crpix=[10.5,10.5,1]; rw.wcs.crval=[143.042,21.5,1.4e9]
rw.wcs.cdelt=[-1/60,1/60,1e4]
fits.writeto(radio,np.ones((3,20,20),dtype='f4'),rw.to_header())
for maximum in (4096,0,300):
    initial=science.grid(radio,[[0,0,0],[20,20,3]],.262,maximum)
    for provider,limit in [('Legacy Surveys',512),('NASA SkyView',4096),('SDSS SkyServer',2048)]:
        reduced=backup.bounded_grid(provider,initial)
        plan=backup.envelope(reduced,min(reduced['pixel_arcsec']),limit)
        check(max(plan['width'],plan['height'])<=limit,provider+' radio footprint fits pixel budget '+str(maximum))
        check(reduced['bounds']==initial['bounds'] and max(reduced['width'],reduced['height'])<=max(initial['width'],initial['height']),provider+' coarsening retains bounds and FRELLED cap '+str(maximum))
        x,y=np.meshgrid(np.linspace(-.5,reduced['width']-.5,9),np.linspace(-.5,reduced['height']-.5,9))
        before=WCS(initial['wcs']).pixel_to_world((x+.5)*initial['width']/reduced['width']-.5,(y+.5)*initial['height']/reduced['height']-.5)
        after=WCS(reduced['wcs']).pixel_to_world(x,y)
        check(np.max(before.separation(after).arcsec)<1e-6,provider+' coarsened WCS retains all sampled footprint boundaries '+str(maximum))
native_ps1=science.grid(radio,[[0,0,0],[20,20,3]],.25,4096)
plan=backup.envelope(native_ps1,.25,6000,square=True,degrade=False)
check(plan['width']<=6000 and native_ps1['width']<=4096,'20 arcmin STScI request fits native field while FRELLED coarsens output')
for rgb in (False,True):
    directory,req=request('wide-worker-'+str(rgb),product('LEGACY',rgb),src=radio,
                          regions=[dict(bounds=[[0,0,0],[20,20,3]])])
    req['max_side']=4096
    with patch.object(worker,'fetch',side_effect=Network()): wide=worker.run(req,directory)['results'][0]
    check(wide['grid']['width']<=512 and min(wide['grid']['pixel_arcsec'])>2 and wide['product']['rgb']==rgb,'Wide radio cube retrieves degraded Legacy '+str(rgb)+' without mode substitution')

# A transient SkyView RGB stem failure gets one bounded retry, not a bad image.
for fault,success in [('stem-once',True),('bad-stem',False)]:
    directory,req=request('retry-'+fault,product('DSS2',True))
    cache=Path(req['cache']);cache.mkdir(); net=Network(fault=fault)
    g=science.grid(source,req['regions'][0]['bounds'],1.,64)
    try: value=backup.cutout('NASA SkyView',req['product'],g,cache,directory,net,worker.validate,worker.write_json)
    except ValueError: check(not success and net.stem_calls==2,'Persistent SkyView RGB error stops after two attempts')
    else: check(success and net.stem_calls==2 and value['source']=='NASA SkyView','Transient SkyView RGB identifier failure recovers on one retry')

# An independent published HPX tile WCS establishes HiPS pixel orientation.
from viewer import survey_hips
from astropy_healpix import HEALPix
hp=HEALPix(nside=4096,order='nested',frame='icrs')
indices=448*512*512+np.random.default_rng(31).integers(0,512*512,100)
reference=WCS(naxis=2);reference.wcs.ctype=['RA---HPX','DEC--HPX'];reference.wcs.crpix=[-2047.5,-5631.5]
reference.wcs.cd=np.array([[-1,-1],[1,-1]])*.010986328125
reference.wcs.set_pv([(2,1,4),(2,2,3)])
xx,yy=reference.world_to_pixel(hp.healpix_to_skycoord(indices))
tile,rr,cc=survey_hips.tile_pixels(indices)
check(np.all(tile==448) and np.max(abs(xx-cc))<1e-6 and np.max(abs(yy-(511-rr)))<1e-6,'HiPS JPEG addressing agrees with independent published tile WCS')

# Smooth independent spherical colours test interpolation through tile borders,
# frame transforms, RA wrapping and the polar-cap/equatorial transition.
def colours(sky):
    lon=sky.icrs.ra.radian; lat=sky.icrs.dec.radian
    return np.stack([120+70*np.cos(lat)*np.cos(lon),120+70*np.cos(lat)*np.sin(lon),120+70*np.sin(lat)],axis=-1)
class SphericalTiles(Network):
    def __call__(self,url,path,**kw):
        if not url.endswith('.jpg') or 'esac.esa' not in url:
            return super().__call__(url,path,**kw)
        import re
        order,index=map(int,re.search(r'Norder(\d+)/Dir\d+/Npix(\d+)',url).groups())
        yy,xx=np.mgrid[:512,:512]; local=np.zeros_like(xx,dtype=np.int64)
        # JPEG row -> even bits, column -> odd bits, verified independently above.
        for bit in range(9):
            local |= ((yy>>bit)&1)<<(2*bit)
            local |= ((xx>>bit)&1)<<(2*bit+1)
        sky=HEALPix(nside=2**(order+9),order='nested',frame='icrs').healpix_to_skycoord(index*512*512+local)
        Image.fromarray(np.rint(colours(sky)).astype('u1')).save(path,format='PNG')
for name,lon,lat,frame in [('wrap',359.,0.,'RA'),('transition',45.,42.,'RA'),('polar',120.,88.,'RA'),('galactic',0.,0.,'GLON')]:
    d=OUT/('hips-'+name);d.mkdir()
    ww=WCS(naxis=2);ww.wcs.ctype=['RA---TAN','DEC--TAN'] if frame=='RA' else ['GLON-TAN','GLAT-TAN']
    ww.wcs.crpix=[12,9];ww.wcs.crval=[lon,lat];ww.wcs.cdelt=[-.5,.5]
    g=dict(wcs=dict(ww.to_header()),width=23,height=17,pixel_arcsec=[1800.,1800.])
    output,coverage,detail=survey_hips.rgb(g,d,SphericalTiles())
    yy,xx=np.mgrid[:17,:23];expected=colours(ww.pixel_to_world(xx,yy))
    good=output[:,:,3]>0
    check(good.all() and np.max(abs(output[:,:,:3].astype(float)-expected))<=1.1,name+' spherical provider colours preserve orientation and interpolate across tile borders')

for provider,family in [('SDSS SkyServer','SDSS'),('ESA DSS2 HiPS','DSS2')]:
    for fault in ('grayscale','missing-rgb','shape'):
        directory,req=request('new-rgb-'+family+'-'+fault,product(family,True))
        cache=Path(req['cache']);cache.mkdir()
        g=science.grid(source,req['regions'][0]['bounds'],req['product']['native'],64)
        try: backup.cutout(provider,req['product'],g,cache,directory,Network(fault=fault),worker.validate,worker.write_json)
        except (ValueError,OSError): check(not list(cache.iterdir()),provider+' refuses '+fault+' without generating RGB')
        else: raise AssertionError(provider+' accepted '+fault)

# The direct service's published direction-vector equations are orthographic
# (FITS SIN), despite its C# class name TANProjection. Include its row flip.
from astropy.coordinates import SkyCoord
directory,req=request('sdss-projection',product('SDSS',True))
g=science.grid(source,req['regions'][0]['bounds'],.396,64)
data,valid,actual,details=backup.retrieve('SDSS SkyServer',req['product'],g,directory,Network())
sky=SkyCoord([142.5,143.,143.5],[21.,21.5,22.],unit='deg')
lon=sky.ra.radian;lat=sky.dec.radian; a,d=np.deg2rad(actual.wcs.crval)
east=np.cos(lat)*np.sin(lon-a)
north=np.sin(lat)*np.cos(d)-np.cos(lat)*np.sin(d)*np.cos(lon-a)
scale=abs(actual.wcs.cdelt[0])*np.pi/180
xx,yy=actual.world_to_pixel(sky)
check(np.max(abs(xx-(data.shape[1]/2-east/scale)))<1e-6 and np.max(abs(yy-(data.shape[0]/2-1+north/scale)))<1e-6,
      'Direct SDSS WCS matches published projection equations and JPEG row direction')
check(backup.routes(product('SDSS',True))==['SDSS SkyServer','Legacy Surveys','NASA SkyView'],'SDSS RGB prefers direct service and leaves SkyView last')
check('SDSS SkyServer' not in backup.routes(product('SDSS',False,'u')),'Direct RGB service never substitutes for selected SDSS scalar band')
directory,req=request('esa-failure',product('DSS2',True))
with patch.object(worker,'fetch',side_effect=Network(reject=('esac.esa',))): fallback=worker.run(req,directory)['results'][0]
check(fallback['source']=='NASA SkyView','Unavailable ESA host permits independent SkyView RGB fallback')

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
