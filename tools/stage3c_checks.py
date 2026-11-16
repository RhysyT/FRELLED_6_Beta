"""Private wheel preparation and real non-Qt worker checks. No runtime edits."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
import traceback
import types
import zipfile


JOB = Path(os.environ['FRELLED_PROBE_JOB']).resolve()
BUNDLE = Path(os.environ['FRELLED_STAGE3C_BUNDLE']).resolve()
SOURCE = BUNDLE / 'source/FRELLED 6'
MANIFEST = json.loads((BUNDLE / 'manifest.json').read_text(encoding='ascii'))
SITE = Path(os.environ['BLENDER_USER_EXTENSIONS']) / '.local/lib/python3.13/site-packages'


def canonical(path):
    value = os.path.realpath(path)
    if value.startswith('\\\\?\\UNC\\'):
        value = '\\\\' + value[8:]
    elif value.startswith('\\\\?\\'):
        value = value[4:]
    return Path(value)


def owned(path):
    path = canonical(path)
    if path != JOB and not path.is_relative_to(JOB):
        raise ValueError('Outside the private test job: ' + str(path))
    return path


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write(path, data):
    path = owned(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='ascii')
    temporary.replace(path)


def namespace():
    package = types.ModuleType('viewer')
    package.__path__ = [str(SOURCE / 'viewer')]
    sys.modules['viewer'] = package
    sys.path.insert(0, str(SOURCE / 'viewer'))


def discover():
    import bpy
    sys.dont_write_bytecode = True
    assert bpy.app.version == (5, 2, 1), bpy.app.version
    assert sys.version_info[:2] == (3, 13), sys.version
    assert canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config'
    bpy.context.preferences.use_preferences_save = False
    namespace()
    from runtime_locations import python_executable
    import numpy, OpenImageIO
    assert numpy.__version__ == MANIFEST['stock']['numpy']
    assert OpenImageIO.__version__ == MANIFEST['stock']['OpenImageIO']
    write(JOB / 'runtime.json', dict(blender=bpy.app.version_string,
        python=str(python_executable()), prefix=sys.prefix, version=sys.version,
        numpy=dict(version=numpy.__version__, path=numpy.__file__),
        OpenImageIO=dict(version=OpenImageIO.__version__, path=OpenImageIO.__file__)))


def prepare():
    """Extract verified wheels into a job-owned import site, not a Python install."""
    owned(SITE)
    SITE.mkdir(parents=True, exist_ok=True)
    files, routes = 0, []
    for name, wheel in MANIFEST['packages'].items():
        path = BUNDLE / 'wheels' / wheel['filename']
        assert sha(path) == wheel['sha256'], name
        with zipfile.ZipFile(path) as archive:
            for entry in archive.infolist():
                relative = PurePosixPath(entry.filename)
                if (relative.is_absolute() or '..' in relative.parts or '\\' in entry.filename or
                        (relative.parts and ':' in relative.parts[0]) or
                        stat.S_ISLNK(entry.external_attr >> 16)):
                    raise ValueError('Unsafe wheel entry: ' + entry.filename)
                if entry.is_dir():
                    continue
                parts = relative.parts
                if parts[0].endswith('.data'):
                    category = parts[1]
                    if category in ('purelib', 'platlib'):
                        destination = SITE.joinpath(*parts[2:])
                    elif category in ('data', 'scripts', 'headers'):
                        # Retain these bytes without installing man pages,
                        # command wrappers or headers into the Blender prefix.
                        destination = JOB / ('wheel-' + category) / name
                        destination = destination.joinpath(*parts[2:])
                        routes.append(dict(wheel=name, entry=entry.filename, category=category))
                    else:
                        raise ValueError('Unsupported wheel data category: ' + category)
                else:
                    destination = SITE.joinpath(*parts)
                owned(destination)
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists():
                    assert destination.read_bytes() == archive.read(entry), entry.filename
                else:
                    with archive.open(entry) as source, destination.open('wb') as output:
                        shutil.copyfileobj(source, output)
                files += 1
    write(JOB / 'wheel-extraction.json', dict(wheels=len(MANIFEST['packages']), files=files,
        site=str(SITE), data_routes=routes, pip_used=False, stock_prefix_modified=False))


def libraries():
    import importlib
    import importlib.metadata as metadata
    assert 'bpy' not in sys.modules
    assert sys.flags.isolated and sys.flags.dont_write_bytecode
    namespace()
    from viewer import work_paths
    import numpy as np
    from astropy.io import fits
    from astropy import units as u
    from astropy.utils import iers
    from astropy.config import get_config_dir, get_cache_dir
    from astropy_healpix import HEALPix
    from scipy.ndimage import gaussian_filter
    from skimage.measure import find_contours, marching_cubes
    from PIL import Image
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    import OpenImageIO as oiio
    iers.conf.auto_download = False
    owned(get_config_dir()); owned(get_cache_dir()); owned(matplotlib.get_configdir())
    pins = {name: metadata.version(name) for name in MANIFEST['packages']}
    assert pins == {name: p['version'] for name, p in MANIFEST['packages'].items()}, pins
    modules = {name: importlib.import_module(name) for name in
        ('numpy', 'astropy', 'astropy_healpix', 'scipy', 'skimage', 'PIL',
         'matplotlib', 'parmap', 'OpenImageIO', 'packaging')}
    origins = {name: str(module.__file__) for name, module in modules.items()}
    for name, path in origins.items():
        roots = ((canonical(sys.prefix),) if name in ('numpy', 'OpenImageIO') else
                 (canonical(sys.prefix), canonical(SITE)) if name == 'packaging' else (canonical(SITE),))
        assert any(canonical(path).is_relative_to(root) for root in roots), (name, path, roots)
    assert np.__version__ == MANIFEST['stock']['numpy']
    assert oiio.__version__ == MANIFEST['stock']['OpenImageIO']
    assert 'PySide6' not in sys.modules
    folder = work_paths.directory('stage3c-fixtures')
    eye = np.eye(5, dtype='float32')
    assert np.isfinite(gaussian_filter(eye, 1)).all()
    assert find_contours(eye, .5)
    volume = np.zeros((5, 5, 5), dtype='float32'); volume[1:4, 1:4, 1:4] = 1
    vertices, faces, _, _ = marching_cubes(volume, .5)
    assert len(vertices) and len(faces)
    assert 0 <= int(HEALPix(nside=1).lonlat_to_healpix(0*u.deg, 0*u.deg)) < 12
    image = folder / 'pillow.png'; Image.fromarray((eye*255).astype('uint8')).save(image)
    assert np.array_equal(np.asarray(Image.open(image)), (eye*255).astype('uint8'))
    figure = Figure(figsize=(4, 3)); FigureCanvasAgg(figure)
    axis = figure.subplots(); axis.plot([0, 1, 2], [0, 1, 0]); axis.set_xlabel('Channel')
    figure.savefig(folder / 'headless-plot.png')
    assert (folder / 'headless-plot.png').stat().st_size > 1000
    data = (np.arange(60, dtype='float32').reshape(3, 4, 5) - 12) / 6
    data[0, 0, 0] = np.nan
    source = folder / 'tiny.fits'
    hdu = fits.PrimaryHDU(data)
    hdu.header['CTYPE1'], hdu.header['CTYPE2'], hdu.header['CTYPE3'] = 'RA---TAN', 'DEC--TAN', 'VRAD'
    for i, value in enumerate((30., 20., 0.), 1):
        hdu.header['CRPIX%d' % i] = 1.
        hdu.header['CRVAL%d' % i] = value
    hdu.header['CDELT1'], hdu.header['CDELT2'], hdu.header['CDELT3'] = -.01, .01, 1000.
    hdu.writeto(source)
    with fits.open(source, memmap=False) as hdus:
        assert np.allclose(hdus[0].data, data, equal_nan=True)
    table = folder / 'particles.txt'; table.write_text('X Y Z\n1 2 3\n4 5 6\n')
    requests = []
    for storage, workers in (('PNG8', 1), ('PNG16', 2), ('TIFF32', 1), ('EXR32', 1)):
        requests.append(dict(name=storage, script='External_RenderImages.py', request=dict(
            version=2, operation='export', source=str(source), workers=workers,
            projections=['XY', 'XZ', 'ZY'], sparse_factor=0, storage=storage,
            settings=dict(low=-2., high=8., log=False))))
    requests.append(dict(name='levels', script='External_RenderImages.py', request=dict(
        version=2, operation='levels', source=str(source), workers=1, lower=0., upper=100., auto_import=True)))
    for name, path in (('particle-text', table), ('particle-fits', source)):
        requests.append(dict(name=name, script='particle_worker.py', request=dict(
            arguments=[str(path), False, 0, 1, 1, 0, None], frame=1)))
    write(JOB / 'requests.json', requests)
    write(JOB / 'library-checks.json', dict(passed=True, pins=pins, origins=origins,
        scipy_filter=True, contours=True, surfaces=True, healpix=True,
        pillow_roundtrip=True, fits_roundtrip=True, matplotlib_agg=True,
        config_paths=dict(astropy=get_config_dir(), astropy_cache=get_cache_dir(), matplotlib=matplotlib.get_configdir())))


def verify():
    namespace()
    import numpy as np
    from PIL import Image
    import OpenImageIO as oiio
    from viewer import scalar_encoding, fits_data
    requests = json.loads((JOB / 'requests.json').read_text())
    checked = {}
    for item in requests:
        folder = Path(item['directory'])
        result = json.loads((folder / 'result.json').read_text())
        if item['script'] == 'External_RenderImages.py':
            assert result['success'], result
            data, _ = fits_data.select_cube(item['request']['source'])
            if item['name'] == 'levels':
                assert result['levels'] == fits_data.auto_levels(data)
                assert result['automatic']['celestial'] is True
                checked['levels'] = True
                continue
            storage = item['name']; count = 0
            settings = item['request']['settings']
            expected = scalar_encoding.normalize_values(data, settings['low'], settings['high'], settings['log'])
            if storage in ('PNG8', 'PNG16'):
                expected = np.rint(expected * (255 if storage == 'PNG8' else 65535)).astype('uint8' if storage == 'PNG8' else 'uint16')
            else:
                expected = expected.astype('float32')
            for projection, paths in result['projections'].items():
                axis = {'XY': 0, 'XZ': 1, 'ZY': 2}[projection]
                for index, path in enumerate(paths):
                    if storage.startswith('PNG'):
                        with Image.open(path) as image:
                            actual = np.asarray(image)
                    else:
                        image = oiio.ImageInput.open(path)
                        assert image
                        try:
                            actual = image.read_image().squeeze(axis=2)
                        finally:
                            image.close()
                    assert np.array_equal(actual, np.flipud(np.take(expected, index, axis=axis))), (storage, path)
                    count += 1
            assert count == 12, (storage, count)
            assert not (folder / 'scalar-working.npy').exists()
            checked[storage] = count
        else:
            assert 'error' not in result, result
            actual = np.load(folder / 'rows.npy')
            if item['name'] == 'particle-text':
                expected = np.array([[1., 2., 3.], [4., 5., 6.]])
            else:
                data, _ = fits_data.select_cube(item['request']['arguments'][0])
                z, y, x = np.where(np.isfinite(data))
                expected = np.column_stack([x, y, z, data[z, y, x]])
            assert np.array_equal(actual, expected), item['name']
            checked[item['name']] = len(actual)
    write(JOB / 'verify-checks.json', dict(passed=True, exact_maps=48, checks=checked))


def driver():
    import bpy
    sys.dont_write_bytecode = True
    assert canonical(bpy.utils.user_resource('CONFIG')) == JOB / 'config'
    bpy.context.preferences.use_preferences_save = False
    namespace()
    from runtime_locations import worker_command, dependency_sites
    from process_tree import ProcessTree
    from worker_config import process_limit
    from work_paths import directory
    assert tuple(map(canonical, dependency_sites())) == (canonical(SITE),)
    baseline_path, baseline_modules = list(sys.path), dict(sys.modules)
    outcome = dict(passed=False, workers={}, failure=None)

    def execute(name, command, limit):
        folder = directory('stage3c-workers') / name
        folder.mkdir(exist_ok=True)
        log = (folder / 'worker.log').open('w', encoding='utf-8')
        tree = ProcessTree(limit)
        try:
            process = tree.start(command, log)
            code = process.wait(timeout=90)
            tree.stop()
            assert tree.counts()[0] == 0
            assert code == 0, (name, code, str(folder / 'worker.log'))
            outcome['workers'][name] = dict(exit_code=code, process_limit=limit)
        finally:
            tree.close(); log.close()
        return folder

    try:
        execute('libraries', worker_command(BUNDLE / 'checks.py', '--libraries'), 4)
        requests = json.loads((JOB / 'requests.json').read_text())
        for item in requests:
            folder = directory('stage3c-workers') / item['name']; folder.mkdir(exist_ok=True)
            item['directory'] = str(folder)
            request = dict(item['request'], directory=str(folder))
            write(folder / 'request.json', request)
            if item['script'] == 'External_RenderImages.py':
                command = worker_command(item['script'], '--request', folder / 'request.json', '--result', folder / 'result.json')
                limit = process_limit(request)
            else:
                command = worker_command(item['script'], folder)
                limit = 1
            execute(item['name'], command, limit)
        write(JOB / 'requests.json', requests)
        execute('verification', worker_command(BUNDLE / 'checks.py', '--verify'), 4)
        assert sys.path == baseline_path
        assert all(sys.modules.get(name) is module for name, module in baseline_modules.items())
        assert all(name not in sys.modules for name in ('astropy', 'scipy', 'skimage', 'PIL', 'matplotlib', 'parmap'))
        outcome.update(passed=True, blender_import_state_preserved=True)
    except Exception:
        outcome['failure'] = traceback.format_exc()
    write(JOB / 'checks.json', outcome)
    print(json.dumps(outcome, indent=2))
    if not outcome['passed']:
        raise RuntimeError('Scientific-worker checks failed. See report.')


if __name__ == '__main__':
    if '--discover' in sys.argv:
        discover()
    elif '--prepare' in sys.argv:
        prepare()
    elif '--driver' in sys.argv:
        driver()
    elif '--libraries' in sys.argv:
        libraries()
    elif '--verify' in sys.argv:
        verify()
    else:
        raise SystemExit('Use RUN_SCIENCE_TESTS.py from the offline bundle.')
