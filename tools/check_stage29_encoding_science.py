"""Standalone automatic policies, WCS/HDU selection and supplied-cube precision."""
import json
from pathlib import Path
import sys
import types
import numpy as np
from astropy.io import fits

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer'); package.__path__ = [str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import fits_data, scalar_encoding, work_paths
OUT = work_paths.directory('Stage29 Encoding Science')
checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='VRAD',
    CRVAL1=10., CRVAL2=20., CRVAL3=0., CRPIX1=3., CRPIX2=3., CRPIX3=1.,
    CDELT1=-.01, CDELT2=.01, CDELT3=1000.))
data = np.linspace(-1, 1, 120).reshape(4, 5, 6)
for label, h, celestial in [('usable', header, True), ('missing', fits.Header(), False),
                           ('invalid', fits.Header(dict(CTYPE1='RA---bad', CTYPE2='DEC--bad')), False)]:
    path = OUT/(label+'.fits'); fits.writeto(path, data, h, overwrite=True)
    loaded, metadata = fits_data.select_cube(path)
    check(label+' celestial classification', fits_data.celestial_wcs(path, metadata) == celestial)
    policy = fits_data.automatic_policy(loaded, celestial)
    check(label+' automatic 3D policy', policy['policies']['3D']['log'] == celestial)

path = OUT/'extension.fits'
fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(data=data, header=header)]).writeto(path, overwrite=True)
loaded, metadata = fits_data.select_cube(path)
check('Selected image HDU determines WCS', metadata['hdu'] == 1 and fits_data.celestial_wcs(path, metadata))
path = OUT/'scaled.fits'
hdu = fits.PrimaryHDU(np.arange(120, dtype='i2').reshape(4, 5, 6)); hdu.header['BSCALE']=2.; hdu.header['BZERO']=-40.
hdu.writeto(path, overwrite=True)
loaded, metadata = fits_data.select_cube(path)
check('Physical scaling retained', float(loaded.min()) == -40. and float(loaded.max()) == 198.)
check('MAD scaling is Gaussian-equivalent', fits_data.automatic_policy(np.array([0.,2.]),True)['sigma'] == 1.482602218505602)
outlier = np.array([-1e14,8.,9.,10.,11.,12.])
policy = fits_data.automatic_policy(outlier,True)
check('Outlier cannot inflate MAD sigma into a zero-based decision', abs(float(np.median(outlier))) <= float(np.std(outlier))
      and abs(float(np.median(outlier))) > policy['sigma'] and policy['policies']['3D']['low'] == float(outlier.min()))
check('Zero MAD with zero median keeps valid signal', fits_data.automatic_policy(np.array([0.,0.,0.,0.,1.]),True)['policies']['3D'] == dict(low=0.,high=1.,log=True))
check('Negative-only celestial fallback', fits_data.automatic_policy(np.array([-2.,-1.]),True)['policies']['3D']['high'] == -1.)

reports = {}
for filename in ('M33.fits', 'NGC2903_CO_21_p2_SN.fits'):
    path = REPO.parent/'User Stuff/FITS Files'/filename
    loaded, metadata = fits_data.select_cube(path)
    report = fits_data.automatic_policy(loaded, fits_data.celestial_wcs(path, metadata))
    report['warnings'] = {}
    for mode, settings in report['policies'].items():
        report['warnings'][mode] = {storage: scalar_encoding.precision_warnings(report['intervals'], settings, storage)
                                    for storage in scalar_encoding.FORMATS}
    if filename.startswith('NGC'):
        finite = loaded[np.isfinite(loaded)].astype(np.float64)
        minimum = float(finite.min())
        report['noise_audit'] = dict(finite_voxels=int(finite.size), minimum_count=int(np.count_nonzero(finite == minimum)),
            below_minus_100=int(np.count_nonzero(finite < -100)), ten_smallest=np.sort(np.partition(finite,9)[:10]).tolist(),
            mad_sigma=float(1.482602218505602*np.median(np.abs(finite-report['levels'][2]))),
            ordinary_sigma=float(np.std(finite)),
            minimum_zyx=np.argwhere(loaded == minimum).tolist())
        check('NGC 2903 exactly one extreme minimum', report['noise_audit']['minimum_count'] == report['noise_audit']['below_minus_100'] == 1)
        del finite
        check('NGC 2903 2D float32 collapse warning', bool(report['warnings']['2D']['TIFF32']))
        check('NGC 2903 MAD sigma accepts celestial zero-based 3D', report['policies']['3D']['low'] == 0. and report['policies']['3D']['log'])
        manual = dict(low=0., high=120., log=False)
        check('NGC 2903 manual 1–10 remains distinct in PNG8', not scalar_encoding.precision_warnings([('manual',1.,10.)],manual,'PNG8'))
    else:
        check('M33 celestial near-zero median selects log 3D', report['policies']['3D']['low'] == 0. and report['policies']['3D']['log'])
        check('M33 chosen logarithmic 0–100 preserves 0.0001–1', not scalar_encoding.precision_warnings([('manual',.0001,1.)],dict(low=0.,high=100.,log=True),'PNG8'))
    reports[filename] = report
    del loaded

(OUT/'checks.json').write_text(json.dumps(dict(passed=True, count=len(checks), checks=checks, supplied=reports),indent=2)+'\n')
print('STAGE29_ENCODING_SCIENCE',len(checks),flush=True)
