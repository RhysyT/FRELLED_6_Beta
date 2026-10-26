"""Independent numerical acceptance checks; run with the bundled standalone Python."""
from regression_paths import work as check_work, input_fits as check_input
from pathlib import Path
import sys, types, json, time, warnings
import numpy as np
from astropy import units as u
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('viewer-checks/analysis-axes/science')
OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer import coordinates as c

report = {}
def check(name, condition):
    assert condition, name
    report[name] = True

def fixture(name, ctype='VRAD', angle=0., wrap=False, shape=(9,17,21)):
    h = fits.Header()
    h['CTYPE1'],h['CTYPE2'],h['CTYPE3'] = 'RA---TAN','DEC--TAN',ctype
    h['CUNIT1'],h['CUNIT2'],h['CUNIT3'] = 'deg','deg','Hz' if ctype == 'FREQ' else 'm/s'
    h['CRVAL1'],h['CRVAL2'],h['CRVAL3'] = (.02 if wrap else 32),-28, (1.42e9 if ctype=='FREQ' else 22000)
    h['CRPIX1'],h['CRPIX2'],h['CRPIX3'] = 11,9,1
    h['CDELT1'],h['CDELT2'],h['CDELT3'] = -.05,.05,(-1e5 if ctype=='FREQ' else -1500)
    theta = np.deg2rad(angle)
    h['PC1_1'],h['PC1_2'],h['PC2_1'],h['PC2_2'] = np.cos(theta),-np.sin(theta),np.sin(theta),np.cos(theta)
    h['RESTFRQ'] = 1420405750.
    h['RADESYS']='ICRS';h['SPECSYS']='LSRK'
    path=OUT/(name+'.fits'); fits.writeto(path,np.zeros(shape,dtype='f4'),h,overwrite=True)
    return path

def residuals(source, model):
    worst = 0.
    for projection, variant in model['projections'].items():
        for edge in variant['edges']:
            axis, coord = edge['axis'],edge['coordinate']
            for tick in edge['ticks']:
                point = np.array(tick['anchor'])-c.OFFSETS[projection]
                perturb = np.zeros(3);perturb[axis]=.001
                actual = source.evaluate([point-perturb,point,point+perturb])[:,coord]
                error = actual[1]-tick['value']
                if coord==0 and source.celestial is not None:
                    error=(error+180)%360-180
                    difference=(actual[2]-actual[0]+180)%360-180
                else:difference=actual[2]-actual[0]
                if abs(difference)>1e-14:
                    worst=max(worst,abs(error/difference)*.002)
    return worst

with warnings.catch_warnings():
    warnings.simplefilter('ignore')
    m33=check_input('M33.fits')
    ngc=check_input('NGC2903_CO_21_p2_SN.fits')
    for name,path,kind in [('m33',m33,'Optical'),('ngc',ngc,'Radio')]:
        header=fits.getheader(path);w=WCS(header)
        points=np.array([[0,0,0],[11,13,4],[20,25,7]],float)
        native=w.all_pix2world(points,0)[:,2]
        equiv=u.doppler_optical if name=='m33' else u.doppler_radio
        freq=(native*u.m/u.s).to_value(u.Hz,equivalencies=equiv(c.header_rest(header)*u.Hz))
        for mode in ['DEFAULT','FELO','VELO','FREQ','RELATIVISTIC','REDSHIFT']:
            s=c.Source(path,'1.5 GHz',mode)
            value=s.evaluate(points)[:,2]
            if mode=='DEFAULT':expected=native/1000
            elif mode=='FREQ':expected=freq/1e9
            elif mode=='REDSHIFT':expected=1.5e9/freq-1
            else:
                conversion={'FELO':u.doppler_optical,'VELO':u.doppler_radio,'RELATIVISTIC':u.doppler_relativistic}[mode]
                expected=(freq*u.Hz).to_value(u.km/u.s,equivalencies=conversion(1.5*u.GHz))
            check(name+'_'+mode,np.allclose(value,expected,rtol=1e-9,atol=1e-8))
            inverse=s.spectral_pixels(value)
            check(name+'_'+mode+'_inverse',inverse is not None and np.max(abs(inverse-points[:,2]))<1e-6)
        start=time.perf_counter();model=c.build_model(path)
        report[name+'_build_seconds']=time.perf_counter()-start
        check(name+'_native_convention',kind in model['titles'][2])
        report[name+'_max_pixel_residual']=residuals(c.Source(path,'1420.40575 MHz'),model)
        check(name+'_ticks_accurate',report[name+'_max_pixel_residual']<.001)
    m=c.build_model(m33)
    edges=m['projections']['XY']['edges']
    ra_edges=[e for e in edges if e['axis']==0]
    a={t['value']:t['anchor'][0] for t in ra_edges[0]['ticks']}
    b={t['value']:t['anchor'][0] for t in ra_edges[1]['ticks']}
    # Pick the opposite sky side (rather than only changing spectral face).
    a={t['value']:t['anchor'][0] for t in ra_edges[0]['ticks']}
    b={t['value']:t['anchor'][0] for t in ra_edges[2]['ticks']}
    check('opposite_edges_not_mirrored',any(abs(a[v]-b[v])>.1 for v in a.keys()&b.keys()))
    for sky in ['NATIVE','ICRS','GALACTIC']:
        s=c.Source(m33,'1.4 GHz',sky=sky)
        points=np.array([[20,40,3],[150,135,40]],float)
        native=WCS(fits.getheader(m33)).pixel_to_world(*points.T)[0]
        expected=native if sky=='NATIVE' else native.transform_to('icrs' if sky=='ICRS' else 'galactic')
        check('sky_'+sky,np.allclose(s.evaluate(points)[:,:2],np.column_stack([expected.spherical.lon.deg,expected.spherical.lat.deg]),atol=1e-9,rtol=0))
        model=c.build_model(m33,sky=sky)
        check('sky_'+sky+'_ticks',residuals(s,model)<.001)
    for angle in (0,35,90):
        path=fixture('rotated'+str(angle),angle=angle,wrap=True)
        model=c.build_model(path,sky='ICRS')
        check('rotated_wrap_'+str(angle),residuals(c.Source(path,'1.4 GHz',sky='ICRS'),model)<.001)
        if angle==35:
            group=[e for e in model['projections']['XY']['edges'] if e['axis']==0]
            check('independent_edge_tick_ranges',len({tuple(t['value'] for t in e['ticks']) for e in group})>1)
        if angle==90:check('rotated_assignment',model['projections']['XY']['assignment']==[1,0,2])
    path=fixture('freq',ctype='FREQ')
    model=c.build_model(path,convention='FREQ')
    check('frequency_input',residuals(c.Source(path,'1420.40575 MHz','FREQ'),model)<.001)
    # Missing rest frequency: chosen rest supplies decoding, without modifying disk.
    h=fits.getheader(path);del h['RESTFRQ']
    fits.writeto(OUT/'missing-rest.fits',np.zeros((9,17,21)),h,overwrite=True)
    check('missing_rest_supported',c.Source(OUT/'missing-rest.fits','1.4 GHz','FELO').spec_wcs is not None)
    h=fits.getheader(m33);del h['RESTFREQ']
    fits.writeto(OUT/'felo-no-rest.fits',np.zeros((3,4,5)),h,overwrite=True)
    s=c.Source(OUT/'felo-no-rest.fits','1.4 GHz','FELO')
    reference=h.copy();reference['RESTFRQ']=1.4e9
    points=np.array([[0,0,0],[2,3,1]],float)
    check('felo_missing_rest_initialization',s.spec_wcs is not None and np.allclose(s.evaluate(points)[:,2],WCS(reference).all_pix2world(points,0)[:,2]/1000,atol=1e-6))
    check('missing_rest_source_unmodified','RESTFRQ' not in fits.getheader(OUT/'felo-no-rest.fits') and 'RESTFREQ' not in fits.getheader(OUT/'felo-no-rest.fits'))
    plain=OUT/'pixels.fits';fits.writeto(plain,np.zeros((9,17,21)),overwrite=True)
    model=c.build_model(plain)
    check('no_wcs_pixel_fallback',all('pixels' in s for s in model['titles']))
    for projection,variant in model['projections'].items():
        for e in variant['edges']:
            for t in e['ticks']:
                check('pixel_alignment_'+projection,abs(t['anchor'][e['axis']]-c.OFFSETS[projection][e['axis']]-t['value'])<1e-6)
                check('integral_pixels',t['value']==round(t['value']))
    model=c.build_model(m33,convention='PIXELS')
    check('explicit_all_pixels',all('pixels' in s for s in model['titles']))
    single=fixture('singleton',shape=(1,9,17,21))
    model=c.build_model(single)
    check('singleton_shape',model['shape']==[9,17,21])
    check('singleton_wcs',residuals(c.Source(single,'1.4 GHz'),model)<.001)
    # Keep valid sky coordinates if spectral WCS is absent.
    h=fits.getheader(path);h['CTYPE3']='LINEAR';h['CUNIT3']=''
    fits.writeto(OUT/'sky-only.fits',np.zeros((9,17,21)),h,overwrite=True)
    model=c.build_model(OUT/'sky-only.fits')
    check('partial_sky_fallback','RA' in model['titles'][0] and 'pixels' in model['titles'][2])
    # Deliberately invalid projection should leave a valid independent spectral axis.
    h=fits.getheader(path);h['CTYPE1']='RA---XXX';h['CTYPE2']='DEC--XXX'
    fits.writeto(OUT/'spectral-only.fits',np.zeros((9,17,21)),h,overwrite=True)
    model=c.build_model(OUT/'spectral-only.fits')
    check('partial_spectral_fallback','pixels' in model['titles'][0] and 'Frequency' in model['titles'][2])
    h=fits.getheader(path)
    h['PC3_1']=.2
    fits.writeto(OUT/'coupled.fits',np.zeros((9,17,21)),h,overwrite=True)
    s=c.Source(OUT/'coupled.fits','1.4 GHz','FELO')
    check('coupled_no_false_separability',s.inverse_spectral is None)
    check('coupled_ticks',residuals(s,c.build_model(OUT/'coupled.fits','1.4 GHz','FELO'))<.001)
    h=fits.getheader(path)
    for i in range(1,4):
        for j in range(1,4):h[f'CD{i}_{j}']=h[f'CDELT{i}']*h.get(f'PC{i}_{j}',float(i==j))
    for key in list(h):
        if key.startswith('PC') or key.startswith('CDELT'):del h[key]
    fits.writeto(OUT/'cd.fits',np.zeros((9,17,21)),h,overwrite=True)
    check('cd_matrix_preserved',residuals(c.Source(OUT/'cd.fits','1.4 GHz'),c.build_model(OUT/'cd.fits','1.4 GHz'))<.001)
    h=fits.getheader(path);h['CTYPE1']='RA---SIN';h['CTYPE2']='DEC--SIN';h['CDELT1']=-8;h['CDELT2']=8
    fits.writeto(OUT/'singular.fits',np.zeros((9,17,21)),h,overwrite=True)
    start=time.perf_counter();model=c.build_model(OUT/'singular.fits')
    check('singular_boundaries_bounded',time.perf_counter()-start<15)
    check('singular_no_nonfinite_anchors',all(np.isfinite(t['anchor']).all() for v in model['projections'].values() for e in v['edges'] for t in e['ticks']))
    ambiguous=OUT/'ambiguous.fits'
    fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(np.zeros((2,3,4))),fits.ImageHDU(np.zeros((2,3,4)))]).writeto(ambiguous,overwrite=True)
    try:c.build_model(ambiguous)
    except ValueError:report['ambiguous_rejected']=True
    else:raise AssertionError('Ambiguous cube accepted')
    for bad in ['1.4','no units','-1 GHz','0 Hz','nan Hz','2 m','inf GHz']:
        try:c.frequency(bad)
        except ValueError:report['invalid_'+bad]=True
        else:raise AssertionError('Invalid frequency accepted: '+bad)
    check('valid_frequency_units',c.frequency('1.4 GHz').to_value(u.Hz)==1.4e9)

(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
