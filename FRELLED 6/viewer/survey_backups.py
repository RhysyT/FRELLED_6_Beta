"""Independent survey cutouts. RGB pixels always originate in a provider image.

FITS companions establish geometry/coverage only. They never supply colour
channels. Pixel limits reduce resolution rather than cropping the footprint.
"""
import hashlib
import json
import math
import re
import tempfile
from pathlib import Path
from urllib.parse import urlencode

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image
from scipy.ndimage import map_coordinates

from . import survey_catalog

VERSION = 2
LEGACY = 'https://www.legacysurvey.org/viewer/'
PS1 = 'https://ps1images.stsci.edu/cgi-bin/'
SKYVIEW = 'https://skyview.gsfc.nasa.gov/'
SDSS = 'https://skyserver.sdss.org/dr20/SkyServerWS/ImgCutout/getjpeg'
SKY_BANDS = {
    'SDSS': {b: 'SDSS'+b for b in 'ugriz'},
    'DSS2': dict(blue='DSS2 Blue', red='DSS2 Red', NIR='DSS2 IR'),
    '2MASS': dict(J='2MASS-J', H='2MASS-H', K='2MASS-K'),
}
# These are requests to external composite services, never local colour recipes.
SKY_RGB = {'SDSS': ('i', 'r', 'g'), 'DSS2': ('NIR', 'red', 'blue'), '2MASS': ('K', 'H', 'J')}
LAYERS = dict(LEGACY='ls-dr10', GALEX='galex', SDSS='sdss', PANSTARRS='ps1')
RELEASES = dict(LEGACY='Legacy DR10', GALEX='GALEX GR6/7', SDSS='SDSS viewer layer', PANSTARRS='PS1 viewer layer')


class FieldLimit(ValueError):
    def __init__(self):
        super().__init__('STScI native skycell field limit exceeded. Reducing output pixels cannot enlarge its native field.')


def routes(product):
    """Only known products are eligible, including older serialized requests."""
    family = product.get('survey')
    entry = survey_catalog.CATALOG.get(family)
    if not entry:
        return []
    selected = product['hips'].rsplit('/', 1)[-1]
    if product['hips'] != entry['root']+'/'+selected:
        return []
    if (product['rgb'] and selected != entry['rgb']) or (not product['rgb'] and selected not in entry['bands']):
        return []
    if family in ('LEGACY', 'GALEX'):
        return ['Legacy Surveys']
    if family == 'DSS2' and product['rgb']:
        return ['ESA DSS2 HiPS', 'NASA SkyView']
    if family == 'SDSS' and product['rgb']:
        return ['SDSS SkyServer', 'Legacy Surveys', 'NASA SkyView']
    primary = 'STScI Pan-STARRS' if family == 'PANSTARRS' else 'NASA SkyView'
    # The viewer has gri only. Never silently substitute g/r/i for u/z/y.
    extra = ['Legacy Surveys'] if family in ('SDSS', 'PANSTARRS') and (product['rgb'] or selected in 'gri') else []
    return [primary]+extra


def descriptor(provider, product):
    family = product['survey']
    band = product['hips'].rsplit('/', 1)[-1]
    if provider == 'Legacy Surveys':
        release = RELEASES[family]
        selection = ('provider default RGB' if product['rgb'] else
                     dict(FUV='f', NUV='n').get(band, band))
        dataset = LAYERS[family]
    elif provider == 'STScI Pan-STARRS':
        release, dataset = 'PS1 public 3PI stacks', 'stack'
        selection = 'provider i/r/g RGB' if product['rgb'] else band
    elif provider == 'SDSS SkyServer':
        release, dataset = 'SkyServer DR20 (final SDSS imaging calibration DR13)', 'ImgCutout/getjpeg'
        selection = 'provider default RGB'
    elif provider == 'ESA DSS2 HiPS':
        release, dataset = 'DSSColor 2019-05-07', 'https://skies.esac.esa.int/DSSColor'
        selection = 'provider DSS2 color HiPS'
    else:
        release, dataset = 'SkyView '+family, family
        bands = SKY_RGB[family] if product['rgb'] else (band,)
        selection = ','.join(SKY_BANDS[family][b] for b in bands)
    return dict(provider=provider, release=release, dataset=dataset, selection=selection,
                rgb=product['rgb'], hips=product['hips'], version=VERSION,
                processing=('provider RGB HiPS; HEALPix bilinear sampling to FRELLED target WCS' if provider == 'ESA DSS2 HiPS' else
                            'provider cutout; bilinear reprojection to FRELLED target WCS'))


def envelope(grid, scale, limit, square=False, degrade=True):
    """ICRS TAN envelope of the target, with interpolation/centre-rounding margin."""
    target = WCS(grid['wcs'])
    centre = target.pixel_to_world((grid['width']-1)/2, (grid['height']-1)/2).icrs
    w = WCS(naxis=2)
    w.wcs.ctype = ['RA---TAN', 'DEC--TAN']
    w.wcs.crval = [centre.ra.deg, centre.dec.deg]
    w.wcs.crpix = [1., 1.]
    w.wcs.cdelt = [-scale/3600, scale/3600]
    x, y = np.meshgrid(np.linspace(-.5, grid['width']-.5, 33),
                       np.linspace(-.5, grid['height']-.5, 33))
    sky = target.pixel_to_world(x, y)
    if np.max(centre.separation(sky).deg) >= 89:
        raise ValueError('This footprint cannot be enclosed in a single TAN backup cutout.')
    px, py = w.world_to_pixel(sky)
    extent = np.array([np.max(np.abs(px)), np.max(np.abs(py))])
    if not np.isfinite(extent).all():
        raise ValueError('Cannot enclose this survey footprint in a backup TAN cutout.')
    if max(2*extent+8) > limit:
        if not degrade:
            raise FieldLimit()
        if limit <= 8:
            raise ValueError('Backup cutout limit must allow its interpolation margin.')
        factor = max(2*extent)/(limit-8)*(1+1e-12)
        scale *= factor
        extent /= factor
        w.wcs.cdelt = [-scale/3600, scale/3600]
    size = np.ceil(2*extent+8).astype(int)
    if square:
        size[:] = max(size)
    if max(size) > limit:
        raise ValueError(f'Backup footprint needs {size[0]} x {size[1]} pixels (backup cutout limit {limit}).')
    w.wcs.crpix = (size+1)/2
    return dict(ra=float(centre.ra.deg), dec=float(centre.dec.deg), width=int(size[0]),
                height=int(size[1]), scale=float(scale), wcs=w)


def bounded_grid(provider, grid):
    """Retain exact pixel boundaries, coarsening the map to the provider budget."""
    limits = {'Legacy Surveys':512, 'NASA SkyView':4096, 'SDSS SkyServer':2048}
    if provider not in limits:
        return grid
    native = min(grid['pixel_arcsec'])
    plan = envelope(grid, native, limits[provider])
    factor = plan['scale']/native
    if factor <= 1+1e-10:
        return grid
    count = np.array([grid['width'],grid['height']])
    reduced = np.maximum(1,np.floor(count/factor).astype(int))
    ratio = count/reduced
    w = WCS(grid['wcs'])
    matrix = w.pixel_scale_matrix @ np.diag(ratio)
    if w.wcs.has_cd(): del w.wcs.cd
    w.wcs.pc = matrix; w.wcs.cdelt = [1.,1.]
    w.wcs.crpix = (w.wcs.crpix-.5)/ratio+.5
    header = dict(w.to_header(relax=True))
    header.update(NAXIS=2,NAXIS1=int(reduced[0]),NAXIS2=int(reduced[1]))
    return dict(grid,wcs=header,width=int(reduced[0]),height=int(reduced[1]),
                pixel_arcsec=(np.array(grid['pixel_arcsec'])*ratio).tolist(),
                resolution_limited_by=provider,requested_dimensions=count.tolist())


def read_fits(path, bands=None, filter_band=None):
    with fits.open(path, memmap=False) as hdus:
        hdu = hdus[0]
        if hdu.data is None:
            raise ValueError('Provider returned no image data.')
        data = np.array(hdu.data, dtype=np.float32)
        header = hdu.header.copy()
    if bands is not None:
        actual = str(header.get('BANDS', ''))
        if actual != bands or any(str(header.get('BAND'+str(i), '')) != b for i, b in enumerate(bands)):
            raise ValueError(f'Provider returned bands {actual!r}, requested {bands!r}.')
        if data.ndim == 2 and len(bands) == 1:
            data = data[None, :, :]
        if data.ndim != 3 or data.shape[0] != len(bands):
            raise ValueError('Provider band count differs from the FITS header.')
    elif data.ndim != 2:
        raise ValueError('Expected a scalar FITS image from the provider.')
    if filter_band is not None:
        actual = str(header.get('FPA.FILTER', header.get('FPA.FILTERID', ''))).split('.')[0]
        if actual != filter_band:
            raise ValueError(f'Provider returned filter {actual!r}, requested {filter_band!r}.')
    w = WCS(header).celestial
    if not w.has_celestial or w.pixel_n_dim != 2:
        raise ValueError('Provider FITS has no usable celestial WCS.')
    return data, w, header


def check_geometry(w, shape, plan, exact=True):
    if shape != (plan['height'], plan['width']):
        raise ValueError('Provider changed the requested cutout dimensions.')
    if exact:
        x, y = np.meshgrid(np.linspace(-.5, shape[1]-.5, 5), np.linspace(-.5, shape[0]-.5, 5))
        px, py = w.world_to_pixel(plan['wcs'].pixel_to_world(x, y))
        error = np.max(np.hypot(px-x, py-y))
        if not np.isfinite(error) or error > .1:
            raise ValueError('Provider returned a different cutout footprint or orientation.')
    else:
        # STScI uses the native skycell WCS, and rounds the requested centre.
        from astropy.coordinates import SkyCoord
        x, y = w.world_to_pixel(SkyCoord(plan['ra'], plan['dec'], unit='deg'))
        scale = np.sqrt(np.abs(np.linalg.det(w.pixel_scale_matrix)))*3600
        if not np.isfinite([x, y, scale]).all() or abs(scale-.25) > .005 or max(abs(x-(shape[1]-1)/2), abs(y-(shape[0]-1)/2)) > 2:
            raise ValueError('STScI returned an unexpected centre or native sampling.')


def read_rgb(path, shape):
    with Image.open(path) as image:
        if image.mode not in ('RGB', 'RGBA') or image.size != (shape[1], shape[0]):
            raise ValueError('Provider did not return the requested RGB image and dimensions.')
        data = np.array(image)
    # JPEG row zero is the top. FITS row zero is the bottom for these services.
    valid = np.ones(shape, dtype=bool) if data.shape[2] == 3 else data[:, :, 3] == 255
    return data[::-1, :, :3].copy(), valid[::-1].copy()


def check_skyview_band(header, survey):
    # SkyView binds the requested dataset to its output in HISTORY.
    if survey.lower() not in str(header.get('HISTORY', '')).lower():
        raise ValueError('SkyView FITS does not identify the requested survey.')


def retrieve(provider, product, grid, directory, fetch):
    """Return scalar data OR an already composed provider RGB image, plus WCS."""
    family = product['survey']; rgb = product['rgb']
    band = product['hips'].rsplit('/', 1)[-1]
    urls = []
    def get(base, params, name, limit=256*1024*1024):
        url = base+('?' + urlencode(params) if params else '')
        path = directory/name
        fetch(url, path, limit=limit)
        urls.append(url)
        return path
    if provider == 'Legacy Surveys':
        plan = envelope(grid, min(grid['pixel_arcsec']), 512)
        params = {k: plan[k] for k in ('ra', 'dec', 'width', 'height')}
        params.update(pixscale=plan['scale'], layer=LAYERS[family])
        bands = ('nf' if family == 'GALEX' else 'griz' if family == 'LEGACY' else 'gri') if rgb else dict(FUV='f', NUV='n').get(band, band)
        data, w, header = read_fits(get(LEGACY+'fits-cutout', dict(params, bands=bands), 'geometry.fits'), bands=bands)
        check_geometry(w, data.shape[-2:], plan)
        valid = np.isfinite(data).all(axis=0)
        # Legacy zero-fills missing coverage. Do not present blank zero-filled
        # pixels as detections. This is a display-support mask, not photometry.
        valid &= np.any(data != 0, axis=0)
        if rgb:
            data, alpha = read_rgb(get(LEGACY+'jpeg-cutout', params, 'rgb.jpg'), valid.shape)
            valid &= alpha
        else:
            data = data[0]
    elif provider == 'STScI Pan-STARRS':
        from astropy.table import Table
        plan = envelope(grid, .25, 6000, square=True, degrade=False)
        bands = 'irg' if rgb else band
        params = dict(ra=plan['ra'], dec=plan['dec'])
        listing = get(PS1+'ps1filenames.py', dict(params, filters=bands, type='stack'), 'files.txt', 2*1024*1024)
        table = Table.read(listing.read_text().splitlines(), format='ascii.basic', guess=False)
        # Keep RGB files in the same skycell. Ambiguous/non-covering cells fail
        # rather than silently combining unrelated cutouts.
        groups = {}
        for row in table:
            key = (str(row['projcell']), str(row['subcell']))
            groups.setdefault(key, {}).setdefault(str(row['filter']), str(row['filename']))
        complete = [files for files in groups.values() if all(b in files for b in bands)]
        if not complete:
            raise ValueError('STScI has no matching stack files for all requested filters.')
        files = complete[0]
        params.update(size=plan['width'])
        companions = []
        for b in bands:
            scalar, actual, header = read_fits(get(PS1+'fitscut.cgi', dict(params, format='fits', red=files[b]), b+'.fits'), filter_band=b)
            check_geometry(actual, scalar.shape, plan, exact=False)
            if companions:
                check_geometry(actual, scalar.shape, dict(plan, wcs=w))
            else:
                w = actual
            companions.append(np.isfinite(scalar))
            if not rgb:
                data = scalar
        valid = np.logical_and.reduce(companions)
        if rgb:
            data, alpha = read_rgb(get(PS1+'fitscut.cgi', dict(params, format='jpg', red=files['i'], green=files['r'], blue=files['g']), 'rgb.jpg'), valid.shape)
            valid &= alpha
    elif provider == 'SDSS SkyServer':
        if not rgb or family != 'SDSS':
            raise ValueError('The direct SkyServer route supplies SDSS RGB only.')
        plan = envelope(grid,min(grid['pixel_arcsec']),2048)
        # Padding a source request to the service minimum does not alter the target.
        width,height = max(64,plan['width']),max(64,plan['height'])
        params = dict(ra=plan['ra'],dec=plan['dec'],scale=plan['scale'],width=width,height=height,
                      opt='',query='',TaskName='FRELLED.Survey')
        data,valid = read_rgb(get(SDSS,params,'rgb.jpg'),(height,width))
        if not np.any(data[:,:,0] != data[:,:,1]) and not np.any(data[:,:,1] != data[:,:,2]):
            raise ValueError('SkyServer returned a grayscale/error image instead of colour imagery.')
        valid &= np.any(data!=0,axis=2)
        w = plan['wcs'].deepcopy()
        # SkyServer's public TANProjection uses direction-vector dot products
        # without division by the normal: FITS calls this SIN. Screen origin is
        # top-left, with reference (width/2,height/2), before the image row flip.
        w.wcs.ctype = ['RA---SIN','DEC--SIN']
        w.wcs.crpix = [width/2+1,height/2]
    else:
        plan = envelope(grid, min(grid['pixel_arcsec']), 4096)
        bands = SKY_RGB[family] if rgb else (band,)
        surveys = [SKY_BANDS[family][b] for b in bands]
        params = dict(Position=f'{plan["ra"]},{plan["dec"]}', Coordinates='J2000', Projection='Tan',
                      Pixels=f'{plan["width"]},{plan["height"]}',
                      Size=f'{plan["width"]*plan["scale"]/3600},{plan["height"]*plan["scale"]/3600}',
                      Survey=','.join(surveys))
        if rgb:
            errors = []
            for attempt in range(2):
                try:
                    stem = get(SKYVIEW+'cgi-bin/images',dict(params,RGB='true',Return='filename'),f'stem-{attempt}.txt',1024*1024).read_text().strip()
                    if not re.fullmatch(r'[A-Za-z0-9_-]+',stem):
                        raise ValueError('SkyView returned no valid RGB output identifier: '+stem[:300])
                    break
                except Exception as exc:
                    errors.append(exc)
            else:
                raise ValueError('SkyView RGB identifier failed twice. '+'; '.join(map(str,errors))) from errors[-1]
            companions = []
            for i in range(3):
                scalar, actual, header = read_fits(get(SKYVIEW+'tempspace/fits/'+stem+f'_{i+1}.fits', None, f'{i}.fits'))
                check_geometry(actual, scalar.shape, plan)
                check_skyview_band(header, surveys[i])
                companions.append(np.isfinite(scalar))
                w = actual
            valid = np.logical_and.reduce(companions)
            data, alpha = read_rgb(get(SKYVIEW+'tempspace/fits/'+stem+'_rgb.jpg', None, 'rgb.jpg'), valid.shape)
            valid &= alpha
        else:
            data, w, header = read_fits(get(SKYVIEW+'cgi-bin/images', dict(params, Return='FITS'), 'scalar.fits'))
            check_geometry(w, data.shape, plan)
            check_skyview_band(header, surveys[0])
            valid = np.isfinite(data)
    if not valid.any():
        raise ValueError('Provider returned no usable survey coverage.')
    return data, valid, w, dict(urls=urls, returned_wcs=dict(w.to_header(relax=True)),
                                coverage_mask=('finite pixels; Legacy also excludes zero-filled support' if provider == 'Legacy Surveys' else
                                               'nonblack provider RGB support' if provider == 'SDSS SkyServer' else 'finite companion pixels'))


def reproject(data, valid, source, grid, rgb):
    """Bilinear geometric resampling. No scalar-to-RGB conversion exists here."""
    if (rgb and (data.ndim != 3 or data.shape[2] != 3)) or (not rgb and data.ndim != 2):
        raise ValueError('Backup image type differs from the selected RGB/scalar product.')
    target = WCS(grid['wcs'])
    shape = (grid['height'], grid['width'])
    output = np.zeros((*shape, 4), dtype=np.uint8) if rgb else np.full(shape, np.nan, dtype=np.float32)
    count = 0
    weights = valid.astype(np.float32)
    scalar = None if rgb else np.where(valid, data, 0)
    # Limit coordinate-array memory even when the user disables the target cap.
    for row in range(0, shape[0], 128):
        x, y = np.meshgrid(np.arange(shape[1]), np.arange(row, min(row+128, shape[0])))
        sx, sy = source.world_to_pixel(target.pixel_to_world(x, y))
        finite = np.isfinite(sx) & np.isfinite(sy)
        coords = [np.where(finite, sy, -100), np.where(finite, sx, -100)]
        support = map_coordinates(weights, coords, order=1, mode='constant', cval=0, prefilter=False)
        good = finite & (support > .999)
        count += int(good.sum())
        block = output[row:row+len(y)]
        if rgb:
            for channel in range(3):
                values = map_coordinates(data[:, :, channel], coords, output=np.float32, order=1, mode='constant', cval=0, prefilter=False)
                block[:, :, channel] = np.where(good, np.clip(np.rint(values), 0, 255), 0).astype(np.uint8)
            block[:, :, 3] = good*255
        else:
            values = map_coordinates(scalar, coords, order=1, mode='constant', cval=0, prefilter=False)
            block[:] = np.where(good, values, np.nan)
    if count == 0:
        raise ValueError('Provider image has no coverage on the requested footprint.')
    return output, dict(covered_pixels=count, total_pixels=math.prod(shape),
                        partial_coverage=count < math.prod(shape))


def cutout(provider, product, grid, cache, directory, fetch, validate, write_json):
    grid = bounded_grid(provider,grid)
    identity = descriptor(provider, product)
    key = hashlib.sha256(json.dumps(dict(identity=identity, grid=grid), sort_keys=True).encode()).hexdigest()
    path = cache/('backup-'+key+('.png' if product['rgb'] else '.fits'))
    manifest = path.with_suffix('.json')
    if path.is_file() and manifest.is_file():
        try:
            saved = json.loads(manifest.read_text())
            if saved['identity'] != identity or saved['grid'] != grid:
                raise ValueError('Backup cache identity differs.')
            stats = validate(path, product['rgb'], grid)
            actual = stats['covered_pixels'] if product['rgb'] else stats['finite_pixels']
            if actual == 0 or actual != saved['coverage']['covered_pixels']:
                raise ValueError('Cached backup coverage differs from its manifest.')
            return dict(grid=grid, path=str(path), product=product, stats=dict(stats, **saved['coverage']),
                        cache_hit=True, source=provider+' cache', attribution=saved['provenance'])
        except (ValueError, OSError, KeyError, TypeError):
            pass
    with tempfile.TemporaryDirectory(prefix='backup-', dir=directory) as temp:
        scratch = Path(temp)
        if provider == 'ESA DSS2 HiPS':
            from . import survey_hips
            output, coverage, details = survey_hips.rgb(grid,scratch,fetch)
        else:
            data, valid, w, details = retrieve(provider, product, grid, scratch, fetch)
            output, coverage = reproject(data, valid, w, grid, product['rgb'])
        staged = scratch/path.name
        if product['rgb']:
            Image.fromarray(output[::-1]).save(staged)
        else:
            fits.writeto(staged, output, fits.Header(grid['wcs']))
        stats = dict(validate(staged, product['rgb'], grid), **coverage)
        provenance = dict(identity, **details)
        staged.replace(path)
        write_json(manifest, dict(identity=identity, grid=grid, coverage=coverage, provenance=provenance))
    return dict(grid=grid, path=str(path), product=product, stats=stats, cache_hit=False,
                source=provider, attribution=provenance)
