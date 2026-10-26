"""M7 resolution, ALFALFA units, masking, Quick terminal and plot checks."""
from regression_paths import work as check_work
from contextlib import redirect_stdout
from dataclasses import asdict, replace
from io import StringIO
import json
import os
from pathlib import Path
import sys
import types
from uuid import uuid4
import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
OUT = check_work('spectral-m7')/('checks-'+uuid4().hex[:10]); OUT.mkdir(parents=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]; sys.modules['viewer'] = package
from viewer.spectrum_science import SpectrumRequest, extract_spectrum
from viewer.spectrum_snr import resolution_channels, pre_hanning_coefficients
from viewer.spectrum_controls import overlaps, build_request
from viewer.spectrum_plot import PlotEntry, PlotOptions, make_figure, save_figure
from viewer.spectrum_worker import run_request
from viewer.spectrum_job import print_reports

checks = {}
def check(name, condition):
    assert condition, name
    checks[name] = True
def close(name, actual, expected, rtol=1e-6):
    np.testing.assert_allclose(actual, expected, rtol=rtol, atol=1e-6, err_msg=name); checks[name] = True

close('no smoothing is one channel', resolution_channels(0, 0), 1.)
close('prior Hanning three is two channels', resolution_channels(3, 0), 2.)
close('mbspect Hanning three is two channels', resolution_channels(0, 3), 2.)
close('successive Hanning threes are eight thirds', resolution_channels(3, 3), 8/3)
close('successive unequal passes commute', resolution_channels(5, 7), resolution_channels(7, 5))
for n in (2, 4, -1, 3.5, True):
    try: pre_hanning_coefficients(n)
    except ValueError: checks['reject prior width '+str(n)] = True
    else: raise AssertionError('Invalid prior width accepted')
from viewer.spectrum_baseline import hanning_coefficients
for n in range(1,16,2):
    close('prior kernel retains compatible coefficients '+str(n),pre_hanning_coefficients(n),hanning_coefficients(n))
for n in (17,101,2049):
    kernel=pre_hanning_coefficients(n)
    check('large prior width accepted and finite '+str(n),len(kernel)==n and np.isfinite(kernel).all())
    close('large prior kernel normalized '+str(n),kernel.sum(),1.)
    check('large prior resolution finite '+str(n),np.isfinite(resolution_channels(n,3)))

def rect(a, b):
    return [[[a[0],a[1]], [b[0],a[1]], [b[0],b[1]]], [[a[0],a[1]], [b[0],b[1]], [a[0],b[1]]]]
for axis in (0, 1):
    for depth, expected in ((0.,False),(2.999,False),(3.,True),(3.001,True)):
        a = [2.,2.]; a[axis] = 10-depth
        check(f'mask depth {axis} {depth}', overlaps(rect(a,[13.,13.]), [0.,0.], [10.,10.], minimum=3) == expected)
check('projected triangle false positive', not overlaps([[[0,0],[4,0],[0,4]]], [3,3], [7,7], minimum=3))
check('triangulation does not split overlap span', overlaps(rect([0,0],[3,3]), [0,0], [3,3], minimum=3))

header = fits.Header(dict(CTYPE1='RA---SIN', CTYPE2='DEC--SIN', CTYPE3='VRAD',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=6., CRPIX2=6., CRPIX3=1.,
    CRVAL1=30., CRVAL2=20., CRVAL3=1000000., CDELT1=-.01, CDELT2=.01, CDELT3=5500.,
    RESTFRQ=1420405750., BMAJ=.03, BMIN=.03, BUNIT='Jy/beam'))
z,y,x = np.indices((121,11,11))
rng = np.random.default_rng(829)
data = (.08*np.exp(-.5*((z-60)/8)**2)*np.exp(-4*np.log(2)*((x-5)**2+(y-5)**2)/9)
        +rng.normal(0,.001,z.shape)).astype(np.float32)
source = OUT/'cube.fits'; fits.writeto(source, data, header)
req = SpectrumRequest(str(source), position=(5,5), widths=(7,7), convention='radio',
    pre_hanning=3, baseline_enabled=True, baseline_degree=1, masks=((1200,1460),), profile=(1200,1460))
result = extract_spectrum(req); snr = result.measurements['integrated_snr']
check('ALFALFA S/N available', snr['available'])
close('five point five spacing with prior three gives eleven', snr['resolution_kms'], 11., rtol=3e-5)
flux = result.measurements['robust_moments']['integral']; width = result.measurements['widths']['maximised']['50']['width']
expected = (1000*flux/width)*np.sqrt(min(width,400)/(2*snr['resolution_kms']))/(1000*result.measurements['rms'])
close('independent attached ALFALFA formula', snr['value'], expected, rtol=3e-5)
plain = extract_spectrum(replace(req, pre_hanning=0))
check('declaring smoothing does not alter spectrum', np.array_equal(result.extracted, plain.extracted))
close('declared resolution changes S/N by sqrt two', plain.measurements['integrated_snr']['value']/snr['value'], np.sqrt(2))
smoothed = extract_spectrum(replace(req,hanning=3))
close('successive smoothing resolution', smoothed.measurements['integrated_snr']['resolution_kms'], 5.5*8/3, rtol=3e-5)
check('RMS comes from final smoothed spectrum', smoothed.measurements['integrated_snr']['available'] and smoothed.measurements['rms'] < result.measurements['rms'])
from viewer.spectrum_snr import integrated_snr
from viewer.spectrum_science import SpectralAxis
from astropy.wcs import WCS
from copy import deepcopy
wide = deepcopy(result.measurements)
wide['widths']['maximised']['50'].update(width=500., centre=1330., crossings=[1080.,1580.])
wide_snr = integrated_snr(wide,result.channels,result.residual,SpectralAxis(WCS(header),'radio'),WCS(header),'Jy',req)
close('ALFALFA smoothing caps at four hundred',wide_snr['smoothing_bins'],400/(2*wide_snr['resolution_kms']))
for convention in ('channel','frequency'):
    from viewer.spectrum_science import SpectralAxis
    from astropy.wcs import WCS
    axis = SpectralAxis(WCS(header),convention)
    def convert(pair): return tuple(sorted(axis.values([1+(v-1000)/5.5 for v in pair]).tolist()))
    other = extract_spectrum(replace(req,convention=convention,profile=convert(req.profile),masks=(convert(req.masks[0]),)))
    close('physical S/N independent of '+convention+' display', other.measurements['integrated_snr']['value'], snr['value'],rtol=3e-3)
check('baseline disabled gives unavailable S/N', not extract_spectrum(replace(req,baseline_enabled=False)).measurements['integrated_snr']['available'])
check('Average has no Jy total flux', not extract_spectrum(replace(req,weighting='average')).measurements['integrated_snr']['available'])
descending_header = header.copy(); descending_header['CDELT3'] = -5500.; descending_header['CRVAL3'] = 1660000.
descending = OUT/'descending.fits'; fits.writeto(descending,data[::-1],descending_header)
reverse = extract_spectrum(replace(req,source=str(descending)))
close('descending velocity S/N',reverse.measurements['integrated_snr']['value'],snr['value'],rtol=2e-3)

stream = StringIO()
with redirect_stdout(stream):
    status = run_request(dict(asdict(req),name='Quick galaxy'),OUT/'request.json',OUT/'quick',save_mode='quick',ages_directory=OUT/'quick')
check('Quick succeeds',status['status']=='complete')
check('Quick terminal includes measurements and integrated S/N', '#MR' in status['terminal_report'] and '#SN3' in status['terminal_report'])
check('Quick terminal excludes full spectrum', '#SP' not in status['terminal_report'])
check('Quick retains inputs only',len(list((OUT/'quick').glob('*_mbspect.txt')))==1 and not list((OUT/'quick').glob('*_logspec.txt')))
forwarded=StringIO(); seen=set()
with redirect_stdout(forwarded):
    state=dict(regions=[dict(status,id='one',name='Quick galaxy')])
    print_reports(state,seen); print_reports(state,seen)
check('Blender terminal forwards report once',forwarded.getvalue().count('Mbspect: Quick galaxy')==1 and '#MR' in forwarded.getvalue())

entry=PlotEntry('M7 synthetic galaxy',result,PlotOptions())
for size in ((12,6),(7,7),(10,6)):
    fig=make_figure(entry); fig.set_size_inches(*size); fig.canvas.draw(); fig.canvas.draw()
    renderer=fig.canvas.get_renderer(); ax=fig.axes[0]
    d,p=[t.get_window_extent(renderer) for t in fig.texts]
    check('plot parameters stay inside '+str(size),p.x0>=0 and p.y0>=0 and p.x1<=fig.bbox.width and p.y1<=fig.bbox.height)
    close('parameters align with axes right '+str(size),p.x1,ax.bbox.x1)
    check('footnotes do not overlap '+str(size),not d.overlaps(p))
    save_figure(fig,OUT/('plot-'+str(size[0])+'.png'))
check('plot labels include all requested properties',all(label in fig.texts[1].get_text() for label in ('Total flux','Peak S/N','Integrated S/N','Line centre','W50','W20')))
fitted=deepcopy(result)
fitted.position_fit=dict(enabled=True,accepted=True,physical=dict(sky_degrees=[30.001,20.001]))
fitfig=make_figure(PlotEntry('Galaxy with an accepted position fit',fitted,PlotOptions()))
fitfig.set_size_inches(7,7)
fitfig.canvas.draw(); fitfig.canvas.draw(); renderer=fitfig.canvas.get_renderer()
dbox,pbox=[t.get_window_extent(renderer) for t in fitfig.texts]
check('long fitted coordinates stack measurements below',pbox.y1<dbox.y0 and pbox.y0>=0)
save_figure(fitfig,OUT/'fitted-stacked.png')
os.environ['QT_QPA_PLATFORM']='offscreen'
from PySide6.QtWidgets import QApplication
from viewer.spectrum_plot_window import SpectrumWindow
app=QApplication.instance() or QApplication([])
window=SpectrumWindow([entry],OUT); window.show(); app.processEvents()
window.grab().save(str(OUT/'qt.png'))
window.toggles['description'].setChecked(False); app.processEvents()
check('Qt description hides both parameter blocks', all(not t.get_visible() for t in window.canvas.figure.texts))
window.close(); app.processEvents()
(OUT/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print(f'{len(checks)} M7 checks passed. Evidence: {OUT}')
