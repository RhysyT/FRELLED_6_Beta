"""M5 numerical isolation, artists, files, worker and offscreen Qt checks."""
from regression_paths import work as check_work
from copy import deepcopy
from dataclasses import asdict, fields, replace
import importlib.abc
import json
import os
from pathlib import Path
import subprocess
import sys
import types
from unittest.mock import patch
from uuid import uuid4

import numpy as np
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
WORK = check_work('spectral-plotting')/('checks-'+uuid4().hex[:10])
WORK.mkdir(parents=True)
package = types.ModuleType('viewer')
package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer.spectrum_science import SpectrumRequest, extract_spectrum
from viewer.spectrum_plot import (PlotEntry, PlotOptions, automatic_plot, draw_spectrum,
                                 intensity_scale, make_figure, options_from_payload,
                                 publication_font, save_figure)
from viewer.spectrum_worker import FRELLED_DIRECTORY, graphical_preview, run_request

checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def fails(label, function, exception=ValueError):
    try:
        function()
    except exception:
        checks.append(label)
    else:
        raise AssertionError(label)


# A sloping baseline, emission line and deterministic noise, independently planted.
x = np.arange(1, 81, dtype=float)
line = 5*np.exp(-.5*((x-40)/5)**2)
baseline = 2+.02*x
data = np.broadcast_to((baseline+line+.02*np.sin(x))[:, None, None], (80, 9, 9)).copy()
header = fits.Header(dict(CTYPE1='RA---SIN', CTYPE2='DEC--SIN', CTYPE3='VRAD',
    CUNIT1='deg', CUNIT2='deg', CUNIT3='m/s', CRPIX1=5., CRPIX2=5., CRPIX3=1.,
    CRVAL1=20., CRVAL2=30., CRVAL3=100000., CDELT1=-.01, CDELT2=.01,
    CDELT3=5000., RESTFRQ=1420405750., BUNIT='JY/BEAM', BMAJ=.06, BMIN=.06))
source = WORK/'line.fits'
fits.writeto(source, data, header)
request = SpectrumRequest(str(source), position=(4, 4), widths=(3, 3),
    convention='channel', weighting='average', baseline_enabled=True, baseline_degree=1,
    masks=((20, 60),), profile=(22, 58))
result = extract_spectrum(request)
entry = PlotEntry('Planted line', result, PlotOptions())
before = deepcopy(result)

# None must tolerate environments where importing *any* plotting library is forbidden.
class NoPlotImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in ('matplotlib', 'PySide6'):
            raise AssertionError('None imported '+fullname)

guard = NoPlotImports()
sys.meta_path.insert(0, guard)
check('None returns no file', automatic_plot(entry, 'none', WORK/'none') is None)
none_status = run_request(asdict(request), WORK/'request.json', WORK/'none-worker')
check('None real extraction succeeds', none_status['status'] == 'complete')
check('None creates no plotting folder', not (WORK/'none').exists())
check('None imports no plotting modules', not any(k.startswith(('matplotlib', 'PySide6')) for k in sys.modules))
check('Automatic destination defaults to FRELLED directory', FRELLED_DIRECTORY == ROOT)
with patch('viewer.spectrum_worker.show_graphical', side_effect=AssertionError('No empty preview')):
    check('All-failed batch avoids GUI', graphical_preview([], WORK, WORK/'none-worker'))
sys.meta_path.remove(guard)

figure = make_figure(entry)
ax, groups = draw_spectrum(figure, entry)
check('Display is residual', np.array_equal(groups['spectrum'][0].get_ydata(), result.residual))
check('Dashed masks at both requested boundaries', len(groups['masks']) == 2 and
      all(a.get_linestyle() == '--' for a in groups['masks']) and
      [a.get_xdata()[0] for a in groups['masks']] == [20, 60])
check('Dotted profile at requested bounds', all(a.get_linestyle() == ':' for a in groups['profile']) and
      [a.get_xdata()[0] for a in groups['profile']] == [22, 58])
check('Baseline is zero for residual display', not np.any(groups['baseline'][0].get_ydata()))
check('Peak symbol at independently planted channel 40', groups['peak'][0].get_xdata()[0] == 40)
check('Circle and cross width markers', [a.get_marker() for a in groups['widths']] == ['o', 'o', 'x', 'x'])
check('All four widths marked', len(groups['widths']) == 4)
check('Region name replaces blank comment', ax.get_title() == entry.name)
check('Channel and intensity units labelled', ax.get_xlabel().startswith('Channel') and 'Jy/beam' in ax.get_ylabel())
automatic_limits = ax.get_ylim()
for key in ('masks', 'profile', 'baseline', 'peak', 'widths'):
    axes, hidden = draw_spectrum(figure, entry, replace(entry.options, **{key: False}))
    check(key+' independently hidden', all(not a.get_visible() for a in hidden[key]) and
          all(a.get_visible() for k, group in hidden.items() if k != key for a in group))
    check(key+' does not change automatic limits', axes.get_ylim() == automatic_limits)
for title in ('', '  ', 'Comments ?'):
    axes, _ = draw_spectrum(figure, entry, PlotOptions(comment=title))
    check('Default comment '+repr(title), axes.get_title() == entry.name)
axes, _ = draw_spectrum(figure, entry, PlotOptions(comment='A custom comment', ylim=(-1, 9)))
check('Custom comment and Y limits', axes.get_title() == 'A custom comment' and axes.get_ylim() == (-1, 9))
check('Custom comment keeps region identification', entry.name in figure.texts[0].get_text())
for limits in ((1, 1), (2, 1), (0, float('nan')), (1,), ('bad', 2)):
    fails('Reject Y limits '+repr(limits), lambda: PlotOptions(ylim=limits))
check('Historical presentation adapter', options_from_payload(None,
      dict(comment='Comments ?', yrange='-2,8', options='measure,histo')).histogram)

raw = extract_spectrum(replace(request, subtract_for_display=False))
axes, raw_groups = draw_spectrum(figure, PlotEntry('Raw', raw, PlotOptions()))
check('Positive order displays extracted spectrum', np.array_equal(raw_groups['spectrum'][0].get_ydata(), raw.extracted))
check('Raw baseline shown', np.array_equal(raw_groups['baseline'][0].get_ydata(), raw.baseline))
for artist, (mode, fraction) in zip(raw_groups['widths'],
        [('maximised', '20'), ('maximised', '50'), ('minimised', '20'), ('minimised', '50')]):
    width = raw.measurements['widths'][mode][fraction]
    expected = [width['level']+raw.baseline[raw.measurements['profile_indices'][pair[0]]]
                for pair in width['bracket_indices']]
    check('Raw '+mode+fraction+' baseline offsets', np.array_equal(artist.get_ydata(), expected))
check('Raw/residual choice leaves measurements identical', raw.measurements == result.measurements)

for suffix, signature in (('.png', b'\x89PNG'), ('.ps', b'%!PS'), ('.pdf', b'%PDF'), ('.svg', b'<?xml')):
    path = WORK/('saved'+suffix)
    save_figure(figure, path)
    content = path.read_bytes()
    check(suffix+' valid signature', content.startswith(signature) and len(content) > 1000)
    fails(suffix+' overwrite refused', lambda: save_figure(figure, path), FileExistsError)
    check(suffix+' existing file preserved', path.read_bytes() == content)
fails('Unsafe automatic filename rejected', lambda: automatic_plot(replace(entry, name='../bad'), 'png', WORK))
fails('Unsupported save format rejected', lambda: save_figure(figure, WORK/'bad.txt'))
with patch.object(figure, 'savefig', side_effect=OSError('simulated rendering failure')):
    fails('Rendering failure raised', lambda: save_figure(figure, WORK/'failed.png'), OSError)
check('Failed render creates no file', not (WORK/'failed.png').exists())
check('File rendering imports no Qt', not any(k.startswith('PySide6') for k in sys.modules))
check('File rendering imports no pyplot', 'matplotlib.pyplot' not in sys.modules)
preview_dir = WORK/'preview-failure'
preview_dir.mkdir()
with patch('viewer.spectrum_worker.show_graphical', side_effect=RuntimeError('Unavailable display')):
    check('GUI initialization failure reported', not graphical_preview([entry], WORK, preview_dir))
check('GUI failure has separate status', json.loads((preview_dir/'plot-preview-status.json').read_text())['status'] == 'failed')
occupied = WORK/'occupied'
occupied.mkdir()
(occupied/'Planted line_mbspect.txt').write_text('preserve me')
failed = run_request(dict(asdict(request), name='Planted line'), WORK/'request.json',
    WORK/'rollback-worker', save_mode='quick', ages_directory=occupied, plot_mode='png', plot_directory=WORK/'rollback-plots')
check('AGES collision fails the region', failed['status'] == 'failed')
check('AGES collision removes its newly created plot', not (WORK/'rollback-plots/Planted line.png').exists())
check('AGES collision preserves existing file', (occupied/'Planted line_mbspect.txt').read_text() == 'preserve me')
plot_file = WORK/'preserved-plots/Planted line.png'
plot_file.parent.mkdir()
plot_file.write_bytes(b'preserve existing plot')
failed = run_request(dict(asdict(request), name='Planted line'), WORK/'request.json',
    WORK/'collision-worker', save_mode='quick', plot_mode='png', plot_directory=plot_file.parent)
check('Plot collision preserves existing plot', failed['status'] == 'failed' and plot_file.read_bytes() == b'preserve existing plot')
check('Plot collision creates no AGES products', not (WORK/'collision-worker/Mbspect').exists())

# Descending frequency, absorption, missing measurements and constant data all render.
for label, changed in [('frequency', replace(request, convention='frequency')),
                        ('no measurements', replace(request, measure=False)),
                        ('no baseline', replace(request, baseline_enabled=False))]:
    item = extract_spectrum(changed)
    axes, artists = draw_spectrum(figure, PlotEntry(label, item, PlotOptions()))
    check(label+' finite axes', np.isfinite(axes.get_ylim()).all())
    if label == 'frequency':
        check('Descending frequency remains paired with original samples',
              np.all(np.diff(item.coordinates) < 0) and np.array_equal(artists['spectrum'][0].get_ydata(), item.display))
    if label == 'no measurements':
        check('Unavailable annotations omitted', not artists['widths'] and not artists['peak'])
fits.writeto(WORK/'absorption.fits', -data, header)
absorption = extract_spectrum(replace(request, source=str(WORK/'absorption.fits')))
axes, artists = draw_spectrum(figure, PlotEntry('Absorption', absorption, PlotOptions()))
check('Absorption peak below zero', artists['peak'][0].get_ydata()[0] < 0)
fits.writeto(WORK/'constant.fits', np.ones_like(data), header)
constant = extract_spectrum(replace(request, source=str(WORK/'constant.fits'), baseline_enabled=False))
axes, artists = draw_spectrum(figure, PlotEntry('Constant', constant, PlotOptions()))
check('Constant spectrum finite nonzero Y span', axes.get_ylim()[0] < 1 < axes.get_ylim()[1])

# Publication controls operate on display coordinates only.
fits.writeto(WORK/'faint.fits', data*.01, header)
faint = extract_spectrum(replace(request, source=str(WORK/'faint.fits')))
faint_before = deepcopy(faint)
faint_entry = PlotEntry('Faint line', faint, PlotOptions())
check('Faint Jy/beam scales to mJy/beam', intensity_scale(faint) == (1000., 'mJy/beam'))
check('Bright source retains Jy/beam', intensity_scale(result) == (1., 'Jy/beam'))
axes, artists = draw_spectrum(figure, faint_entry, PlotOptions(aspect_ratio=1))
figure.canvas.draw()
check('Scaled spectrum values', np.array_equal(artists['spectrum'][0].get_ydata(), faint.display*1000))
check('Scaled axis label', axes.get_ylabel() == 'Intensity [mJy/beam]')
check('Scaled peak', np.isclose(artists['peak'][0].get_ydata()[0], faint.measurements['maximum']['value']*1000))
check('Square axes physical dimensions', np.isclose(axes.bbox.width/axes.bbox.height, 1))
check('Times New Roman or serif font selected', any(s in Path(publication_font()).name.lower() for s in ('times', 'serif')))
from matplotlib.text import Text
check('All plot text uses selected publication font', all(t.get_fontproperties().get_file() == publication_font()
      for t in figure.findobj(match=Text)))
for axis in (axes.xaxis, axes.yaxis):
    check(axis.axis_name+' major ticks doubled and on both edges', all(
        t.tick1line.get_markersize() == 7 and t.tick2line.get_visible() for t in axis.get_major_ticks()))
    check(axis.axis_name+' minor ticks on both edges without labels', bool(axis.get_minor_ticks()) and all(
        t.tick1line.get_visible() and t.tick2line.get_visible() and t.tick1line.get_markersize() == 4
        and not t.label1.get_visible() and not t.label2.get_visible() for t in axis.get_minor_ticks()))
for key in ('title', 'legend', 'description'):
    axes, _ = draw_spectrum(figure, faint_entry, replace(faint_entry.options, **{key: False}))
    visibility = dict(title=axes.title.get_visible(), legend=axes.get_legend().get_visible(),
                      description=figure.texts[0].get_visible())
    check(key+' independently hidden', not visibility[key] and all(v for k, v in visibility.items() if k != key))
for ratio in (.5, 2.):
    axes, _ = draw_spectrum(figure, faint_entry, PlotOptions(aspect_ratio=ratio))
    figure.canvas.draw()
    check(f'Physical width/height {ratio}', np.isclose(axes.bbox.width/axes.bbox.height, ratio))
for internal in (False, True):
    for ratio in (None, 1., 2.):
        axes, _ = draw_spectrum(figure, faint_entry, PlotOptions(internal_ticks=internal, aspect_ratio=ratio))
        figure.canvas.draw()
        renderer = figure.canvas.get_renderer()
        legend_box = axes.get_legend().get_window_extent(renderer)
        # This spectrum leaves the best legend location at the upper right.
        points = figure.dpi/72
        clearance = min(axes.bbox.x1-legend_box.x1, axes.bbox.y1-legend_box.y1)/points
        check(f'Legend gap internal={internal} aspect={ratio}', np.isclose(clearance-(7 if internal else 0), 4))
        description_box = figure.texts[0].get_window_extent(renderer)
        check(f'Description anchored internal={internal} aspect={ratio}', np.isclose(description_box.x0, axes.bbox.x0)
              and np.isclose((axes.bbox.y0-description_box.y1)/points, 56))
        check(f'Tick direction internal={internal} aspect={ratio}', all(
            tick.get_tickdir() == ('in' if internal else 'out')
            for axis in (axes.xaxis, axes.yaxis) for tick in axis.get_major_ticks()+axis.get_minor_ticks()))
        if ratio == 1.:
            save_figure(figure, WORK/('tick-layout-'+('internal' if internal else 'external')+'.png'))
check('External ticks default', not PlotOptions().internal_ticks)
for ratio in (0, -1, float('nan'), float('inf')):
    fails('Reject aspect '+str(ratio), lambda: PlotOptions(aspect_ratio=ratio))
axes, _ = draw_spectrum(figure, faint_entry, PlotOptions(ylim=(-.01, .09), aspect_ratio=1))
check('Native Y limits converted for display', axes.get_ylim() == (-10, 90))
for suffix in ('.png', '.pdf', '.ps', '.svg'):
    save_figure(figure, WORK/('publication-square'+suffix))
check('Scaled presentation preserves measurements', faint.measurements == faint_before.measurements)
check('Scaled presentation preserves arrays', all(np.array_equal(getattr(faint, f.name), getattr(faint_before, f.name), equal_nan=True)
      for f in fields(faint) if isinstance(getattr(faint, f.name), np.ndarray)))
unknown = deepcopy(faint)
unknown.metadata['intensity_unit'] = 'instrument counts'
check('Unknown units left unchanged', intensity_scale(unknown) == (1., 'instrument counts'))
prefixed = deepcopy(faint)
prefixed.metadata['intensity_unit'] = 'mJy/beam'
check('Existing SI prefix handled', intensity_scale(prefixed) == (1000., 'µJy/beam'))

# Qt uses an offscreen surface for automated controls and screenshot validation.
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6 import QtWidgets
from viewer.spectrum_plot_window import SpectrumWindow
app = QtWidgets.QApplication([])
window = SpectrumWindow([entry, PlotEntry('Second region', raw, PlotOptions()), faint_entry], WORK)
window.show()
app.processEvents()
check('Batch has one window and three region choices',
      sum(isinstance(w, SpectrumWindow) and w.isVisible() for w in app.topLevelWidgets()) == 1
      and window.regions.count() == 3)
check('Initial Y fields contain actual limits', np.allclose(
    [float(window.ymin.text()), float(window.ymax.text())], window.axes.get_ylim()))
window.toggles['masks'].click()
check('Qt mask toggle', all(not a.get_visible() for a in window.groups['masks']))
window.ymin.setText('-2')
window.ymax.setText('10')
window.apply_limits.click()
check('Qt manual limits', window.axes.get_ylim() == (-2, 10))
window.regions.setCurrentIndex(1)
check('Region selection updates data and title together', window.axes.get_title() == 'Second region' and
      np.array_equal(window.groups['spectrum'][0].get_ydata(), raw.display))
window.regions.setCurrentIndex(0)
check('Per-region options restored', not window.toggles['masks'].isChecked() and window.axes.get_ylim() == (-2, 10))
window.auto_limits.click()
check('Automatic limits restored', window.options[0].ylim is None)
check('Automatic Y fields refreshed', np.allclose(
    [float(window.ymin.text()), float(window.ymax.text())], window.axes.get_ylim()))
window.regions.setCurrentIndex(2)
check('Qt displays scaled units', 'mJy/beam' in window.ymin_label.text())
window.ymin.setText('-5')
window.ymax.setText('60')
window.apply_limits.click()
check('Qt applies scaled Y limits', window.axes.get_ylim() == (-5, 60) and window.options[2].ylim == (-.005, .06))
window.automatic_aspect.setChecked(False)
window.aspect.setValue(1)
window.canvas.draw()
check('Qt square aspect', np.isclose(window.axes.bbox.width/window.axes.bbox.height, 1))
window.internal_ticks.click()
check('Qt internal tick toggle', window.options[2].internal_ticks and
      all(t.get_tickdir() == 'in' for t in window.axes.xaxis.get_major_ticks()))
window.regions.setCurrentIndex(0)
window.regions.setCurrentIndex(2)
check('Per-region aspect restored', not window.automatic_aspect.isChecked() and window.aspect.value() == 1)
check('Per-region tick direction restored', window.internal_ticks.isChecked())
for key in ('title', 'legend', 'description'):
    window.toggles[key].click()
check('Qt decoration toggles', not window.axes.title.get_visible() and not window.axes.get_legend().get_visible()
      and not window.canvas.figure.texts[0].get_visible())
app.processEvents()
window.grab().save(str(WORK/'publication-controls.png'))
window.regions.setCurrentIndex(0)
with patch.object(QtWidgets.QFileDialog, 'getSaveFileName', return_value=(str(WORK/'dialog.png'), 'Postscript (*.ps)')):
    window.save_button.click()
check('Save As format choice determines output', (WORK/'dialog.ps').read_bytes().startswith(b'%!PS') and not (WORK/'dialog.png').exists())
original = (WORK/'dialog.ps').read_bytes()
with patch.object(QtWidgets.QFileDialog, 'getSaveFileName', return_value=(str(WORK/'dialog.ps'), 'Postscript (*.ps)')), \
     patch.object(QtWidgets.QMessageBox, 'question', return_value=QtWidgets.QMessageBox.StandardButton.No):
    window.save_as()
check('Save As declined overwrite preserves file', (WORK/'dialog.ps').read_bytes() == original)
with patch.object(QtWidgets.QFileDialog, 'getSaveFileName', return_value=('', '')):
    window.save_as()
check('Save As cancellation preserves output', (WORK/'dialog.ps').read_bytes() == original)
with patch.object(QtWidgets.QFileDialog, 'getSaveFileName', return_value=(str(WORK/'dialog.ps'), 'Postscript (*.ps)')), \
     patch.object(QtWidgets.QMessageBox, 'question', return_value=QtWidgets.QMessageBox.StandardButton.Yes):
    window.save_as()
check('Save As confirmed replacement writes valid output', (WORK/'dialog.ps').read_bytes().startswith(b'%!PS'))
window.toggles['masks'].click()
app.processEvents()
window.grab().save(str(WORK/'qt-window.png'))
window.close()
app.processEvents()
for field in fields(result):
    a, b = getattr(before, field.name), getattr(result, field.name)
    if isinstance(a, np.ndarray):
        check('Presentation preserves '+field.name, np.array_equal(a, b, equal_nan=True))
check('Presentation preserves measurements', before.measurements == result.measurements)
check('Presentation preserves provenance', before.metadata == result.metadata)

payload = dict(regions=[dict(asdict(request), name='First'),
    dict(asdict(request), source=str(WORK/'missing.fits'), name='Failed'),
    dict(asdict(request), name='Last')])
request_path = WORK/'batch.json'
request_path.write_text(json.dumps(payload))
for mode in ('png', 'postscript'):
    output = WORK/(mode+'-worker')
    plots = WORK/(mode+'-plots')
    process = subprocess.run([sys.executable, str(ROOT/'viewer/spectrum_worker.py'),
        '--request', str(request_path), '--output', str(output), '--save-mode', 'quick',
        '--plot-mode', mode, '--plot-directory', str(plots)], capture_output=True, text=True)
    (WORK/(mode+'-terminal.txt')).write_text(process.stdout+process.stderr)
    status = json.loads((output/'status.json').read_text())
    check(mode+' batch continues after failed region', process.returncode == 1 and
          [s['status'] for s in status['regions']] == ['complete', 'failed', 'complete'])
    check(mode+' only successful regions plotted', len(list(plots.iterdir())) == 2)
    check(mode+' Quick saves no logspec or diagnostics', not list(output.rglob('*logspec*')) and not list(output.rglob('diagnostics.npz')))
    provenance = json.loads((output/'Mbspect/First_provenance.json').read_text())
    check(mode+' provenance records saved plot', provenance['plotting_performed'])

(WORK/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'{len(checks)} M5 checks passed. Evidence: {WORK}')
