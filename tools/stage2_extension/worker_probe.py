"""Private child interpreter bootstrap. Never alters Blender's module state."""
import argparse
import importlib
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import site
import sys
import types


def owned(path):
    value = os.path.realpath(path)
    if value.startswith('\\\\?\\'):
        value = value[4:]
    value = Path(value)
    root = Path(os.environ['FRELLED_STAGE2_ROOT']).resolve()
    assert value.is_relative_to(root), value
    return value


def collect():
    roots = ['numpy', 'astropy', 'astropy_healpix', 'scipy', 'skimage', 'PIL',
             'matplotlib', 'parmap', 'PySide6', 'PySide6.QtWidgets', 'OpenImageIO']
    return {name: dict(path=getattr(module, '__file__', None),
                      version=str(getattr(module, '__version__', None)))
            for name in roots for module in [importlib.import_module(name)]}


def smoke(output):
    import numpy as np
    from astropy.io import fits
    from astropy import units as u
    from astropy_healpix import HEALPix
    from scipy.ndimage import gaussian_filter
    from skimage.measure import find_contours
    from PIL import Image
    import parmap
    import OpenImageIO as oiio
    array = np.eye(5, dtype='float32')
    assert fits.PrimaryHDU(array).data.shape == (5, 5)
    assert 0 <= int(HEALPix(nside=1).lonlat_to_healpix(0*u.deg, 0*u.deg)) < 12
    assert np.isfinite(gaussian_filter(array, 1)).all()
    assert find_contours(array, .5)
    assert parmap.map(abs, [-2, 0, 3], pm_parallel=False) == [2, 0, 3]
    Image.fromarray((array*255).astype('uint8')).save(output / 'pillow-smoke.png')
    exr = oiio.ImageOutput.create(str(output / 'oiio-smoke.exr'))
    assert exr.open(str(output / 'oiio-smoke.exr'), oiio.ImageSpec(5, 5, 1, oiio.FLOAT))
    assert exr.write_image(array)
    exr.close()
    image = oiio.ImageInput.open(str(output / 'oiio-smoke.exr'))
    assert np.allclose(image.read_image().reshape(5, 5), array)
    image.close()
    return ['numpy', 'FITS memory', 'HEALPix', 'scipy filter', 'skimage contours',
            'parmap serial', 'Pillow PNG', 'OpenImageIO EXR roundtrip']


def qt_window(output):
    from PySide6 import QtCore, QtWidgets
    import numpy as np
    # Read-only snapshot of authoritative plotting code, packaged only as a test fixture.
    package = types.ModuleType('viewer')
    package.__path__ = [str(Path(__file__).parent / 'viewer_fixture')]
    sys.modules['viewer'] = package
    from viewer.spectrum_plot import PlotEntry, PlotOptions, save_figure
    from viewer.spectrum_plot_window import SpectrumWindow
    x = np.linspace(-100, 100, 101)
    y = np.exp(-.5*(x/25)**2)
    result = types.SimpleNamespace(coordinates=x, display=y, baseline=np.zeros_like(x),
        measurements=dict(available=False, coordinate_unit='km/s'),
        position_fit=dict(enabled=False), metadata=dict(
            intensity_unit='Jy/beam', coordinate_unit='km/s', spectral_kind='VRAD',
            spectral_type='VRAD', kind='VRAD', convention='radio',
            initial_sky_degrees=(23.0, 31.0), job_label='Stage 2 isolated packaging',
            request=dict(baseline_enabled=False, subtract_for_display=True,
                         masks=[], profile=None, spectral_range=None, weighting='point')))
    entries = [PlotEntry('Packaging demonstration', result, PlotOptions())]
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    app.setOrganizationName('FRELLEDStage2')
    app.setApplicationName('PackagingProbe')
    QtCore.QSettings.setDefaultFormat(QtCore.QSettings.Format.IniFormat)
    QtCore.QSettings.setPath(QtCore.QSettings.Format.IniFormat, QtCore.QSettings.Scope.UserScope,
                             str(output / 'qt-settings'))
    window = SpectrumWindow(entries, output)
    window.show()
    results = {}

    def inspect():
        try:
            app.processEvents()
            assert window.isVisible()
            window.toggles['legend'].setChecked(False)
            window.canvas.draw()
            save_figure(window.canvas.figure, output / 'spectrum-export.png', overwrite=True)
            assert window.grab().save(str(output / 'spectrum-window.png'))
            dialog = QtWidgets.QFileDialog(window, 'Stage 2 file chooser')
            dialog.setOption(QtWidgets.QFileDialog.Option.DontUseNativeDialog, True)
            dialog.setDirectory(str(output))
            dialog.show()
            app.processEvents()
            assert dialog.isVisible()
            dialog.reject()
            results.update(window=True, canvas=True, controls=True, export=True,
                           non_native_file_dialog=True, qt_platform=app.platformName())
        except Exception as exc:
            results['error'] = f'{type(exc).__name__}: {exc}'
        finally:
            window.close()
            app.quit()

    QtCore.QTimer.singleShot(1500, inspect)
    QtCore.QTimer.singleShot(20000, app.quit)
    app.exec()
    assert results and 'error' not in results, results
    assert not window.isVisible()
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--qt', action='store_true')
    args = parser.parse_args()
    private_site = owned(args.site)
    assert private_site.is_dir()
    site.addsitedir(str(private_site))
    output = owned(args.output)
    output.mkdir(parents=True, exist_ok=True)
    pins = json.loads(Path(__file__).with_name('pins.json').read_text())
    observed = {name: metadata.version(name) for name in pins}
    assert observed == pins, (observed, pins)
    for excluded in ('pyside6', 'pyside6-addons'):
        try:
            metadata.version(excluded)
        except metadata.PackageNotFoundError:
            pass
        else:
            raise AssertionError(f'Unexpected package: {excluded}')
    results = dict(executable=sys.executable, isolated_mode=bool(sys.flags.isolated),
                   modules=collect(), pins=observed, excluded_qt_packages_absent=True)
    results['qt' if args.qt else 'smoke'] = qt_window(output) if args.qt else smoke(output)
    (output / 'result.json').write_text(json.dumps(results, indent=2)+'\n', encoding='utf-8')
    print('Stage 2 child check passed:', 'Qt window' if args.qt else 'science imports/I-O')
