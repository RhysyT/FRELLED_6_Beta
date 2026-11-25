"""Contained, sequential HiPS2FITS downloads with bounded files and reusable cache."""
if __package__:
    from .worker_bootstrap import wait_for_start
else:
    from worker_bootstrap import wait_for_start
from pathlib import Path
import hashlib
import json
import math
import sys
import time
import types
import uuid
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

if __package__ in (None, ''):
    package = types.ModuleType('viewer'); package.__path__ = [str(Path(__file__).parent)]
    sys.modules['viewer'] = package
    __package__ = 'viewer'
from . import survey_science

ENDPOINTS = ('https://alasky.cds.unistra.fr/hips-image-services/hips2fits',
             'https://alaskybis.cds.unistra.fr/hips-image-services/hips2fits')
METADATA_ENDPOINTS = ('https://alasky.cds.unistra.fr/MocServer/query',
                      'https://alaskybis.cds.unistra.fr/MocServer/query')
MAX_BYTES = 256*1024*1024
VERSION = 1
CDS_KEYS = ('cds_main', 'cds_secondary')
METADATA_TIMEOUT = 10
PROVIDER_KEYS = {'ESA DSS2 HiPS': 'esa', 'SDSS SkyServer': 'sdss',
                 'STScI Pan-STARRS': 'stsci', 'NASA SkyView': 'skyview', 'Legacy Surveys': 'legacy'}


class InvalidServiceResponse(ValueError):
    """The server answered, but did not return a usable service response."""


def offline(error):
    # Coverage, unsupported products and field/pixel limits do not mean an outage.
    if isinstance(error, HTTPError):
        return error.code >= 500 or error.code in (401, 403, 408, 429)
    if isinstance(error, InvalidServiceResponse):
        return True
    if error.__cause__ is not None:
        return offline(error.__cause__)
    return (isinstance(error, (URLError, TimeoutError, ConnectionError)) or
            isinstance(error, OSError) and error.filename is None)


def enabled(progress, key):
    return getattr(progress, 'sources', {}).get(key, True)


def unavailable(progress, key, error):
    if progress and offline(error) and hasattr(progress, 'failed_sources'):
        progress.failed_sources.add(key)
        if not progress.fixed:
            progress.sources[key] = False


def write_json(path, value):
    path = Path(path); temp = path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    temp.write_text(json.dumps(value,allow_nan=False),encoding='utf-8'); temp.replace(path)


class ServiceFailure(ValueError):
    """Technical retrieval diagnostics, kept separate from the panel message."""


class BackupFailure(ServiceFailure):
    """CDS and every eligible independent image source failed."""


class UserMessage(BackupFailure):
    user_message = True


def service_failure(stage, failures):
    details = '. '.join(f'{urlparse(endpoint).hostname}: {error}' for endpoint, error in failures)
    return ServiceFailure(f'CDS survey {stage} requests failed. '+details)


def failed_attempt(stage, endpoint, error, index, progress):
    unavailable(progress, CDS_KEYS[index], error)
    if progress:
        status = ('CDS main server failed, attempting secondary...' if index == 0 else
                  'CDS image query failed. Please try again later.')
        progress(status, f'CDS survey {stage} request failed ({urlparse(endpoint).hostname}): {error}')


def fetch(url, path, limit=MAX_BYTES, timeout=60):
    temp = Path(path).with_name(Path(path).name+'.'+uuid.uuid4().hex+'.part')
    start = time.monotonic()
    try:
        with urlopen(Request(url,headers={'User-Agent':'FRELLED/6'}),timeout=timeout) as response, temp.open('wb') as out:
            if limit is not None and int(response.headers.get('Content-Length',0)) > limit:
                raise ValueError('Survey response exceeds the download size limit.')
            size = 0
            while True:
                chunk = response.read(1024*1024)
                if not chunk: break
                size += len(chunk)
                if (limit is not None and size > limit) or time.monotonic()-start > 240:
                    raise ValueError('Survey response exceeded the size or time limit.')
                out.write(chunk)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def metadata(product, cache, progress=None):
    hips = product['hips']
    key = hashlib.sha256(hips.encode()).hexdigest()
    path = cache/('metadata-'+key+'.json')
    if path.is_file() and time.time()-path.stat().st_mtime < 7*86400:
        record = json.loads(path.read_text(encoding='utf-8'))
    else:
        parsed = urlparse(hips)
        if parsed.scheme:
            if parsed.scheme not in ('https','http') or not parsed.netloc:
                raise ValueError('Custom HiPS must be an HTTP(S) URL or a registered dataset identifier.')
            raw = cache/('metadata-'+key+'.txt')
            fetch(hips.rstrip('/')+'/properties',raw,limit=2*1024*1024)
            record = {}
            for line in raw.read_text(encoding='utf-8').splitlines():
                if '=' in line and not line.lstrip().startswith('#'):
                    k,v = line.split('=',1); record[k.strip()] = v.strip()
        else:
            raw = cache/('metadata-'+key+'.txt')
            failures = []
            for index, endpoint in enumerate(METADATA_ENDPOINTS):
                if not enabled(progress, CDS_KEYS[index]): continue
                try:
                    url = endpoint+'?'+urlencode(dict(ID=hips,get='record',fmt='json'))
                    fetch(url,raw,limit=2*1024*1024,timeout=METADATA_TIMEOUT)
                    try:
                        rows = json.loads(raw.read_text(encoding='utf-8'))
                    except (ValueError, UnicodeError) as exc:
                        raise InvalidServiceResponse('Invalid CDS survey metadata response.') from exc
                    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                        raise InvalidServiceResponse('Invalid CDS survey metadata records.')
                    exact = [r for r in rows if r.get('ID') == hips]
                    if len(exact) != 1: raise ValueError('No unique HiPS dataset found for '+hips)
                    record = exact[0]
                    break
                except Exception as exc:
                    failures.append((endpoint, exc))
                    failed_attempt('metadata', endpoint, exc, index, progress)
            else:
                raise service_failure('metadata', failures)
        write_json(path,record)
    formats = str(record.get('hips_tile_format','')).lower().split()
    if not product['rgb'] and 'fits' not in formats:
        raise ValueError('This HiPS dataset does not offer scalar FITS tiles. Choose an individual-band dataset.')
    if product['rgb'] and not any(v in formats for v in ('jpeg','png')):
        raise ValueError('This HiPS dataset does not offer image tiles.')
    # Hierarchy sampling is a lower bound on useful output sampling. Native
    # source sampling is authoritative when supplied for a supported survey.
    order = int(record['hips_order']); tile = int(record.get('hips_tile_width',512))
    if not 0 <= order <= 29 or not 1 <= tile <= 8192:
        raise ValueError('Invalid HiPS resolution metadata.')
    hips_scale = math.degrees(math.sqrt(math.pi/3)/(2**order*tile))*3600
    native = product['native']
    if native is None:
        native = float(record.get('s_pixel_scale',record.get('hips_pixel_scale',hips_scale/3600)))*3600
    elif record.get('s_pixel_scale'):
        # Published nominal scales are rounded. Honour a coarser source-image
        # scale from the product metadata as well (e.g. DSS plate sampling).
        native = max(float(native),float(record['s_pixel_scale'])*3600)
    pixel = max(float(native),hips_scale)
    if not math.isfinite(pixel) or pixel <= 0: raise ValueError('No usable native pixel scale for this HiPS.')
    return record,pixel


def validate(path, rgb, grid):
    import numpy as np
    if rgb:
        from PIL import Image
        with Image.open(path) as image:
            if image.size != (grid['width'],grid['height']): raise ValueError('Survey image dimensions differ from the request.')
            if image.mode not in ('RGB','RGBA'): raise ValueError('Survey response is not an RGB image.')
            image.verify()
        total = grid['width']*grid['height']
        with Image.open(path) as image:
            covered = int(np.count_nonzero(np.asarray(image.getchannel('A')))) if image.mode == 'RGBA' else total
        return dict(coverage='image' if covered else 'empty',format='png',
                    covered_pixels=covered,total_pixels=total,partial_coverage=covered<total)
    from astropy.io import fits
    from astropy.wcs import WCS
    with fits.open(path,memmap=False) as hdus:
        data = hdus[0].data
        if data is None or data.shape != (grid['height'],grid['width']):
            raise ValueError('Survey FITS dimensions differ from the request.')
        actual = WCS(hdus[0].header).celestial; expected = WCS(grid['wcs'])
        x,y = np.meshgrid(np.linspace(-.5,grid['width']-.5,5),np.linspace(-.5,grid['height']-.5,5))
        xx,yy = actual.world_to_pixel(expected.pixel_to_world(x,y))
        error = float(np.max(np.hypot(xx-x,yy-y)))
        if not math.isfinite(error) or error > .1: raise ValueError('Returned survey WCS differs from the requested footprint.')
        finite = data[np.isfinite(data)]
        low,high = (np.percentile(finite,[.5,99.5]).tolist() if finite.size else [0.,1.])
        if high <= low: high = low+max(abs(low)*1e-6,1.)
        return dict(coverage='data' if finite.size else 'empty',format='fits',
                    low=float(low),high=float(high),returned_wcs_error_pixels=error,
                    finite_pixels=int(finite.size))


def cutout(request, item, cache, product, record, pixel, progress=None):
    grid = survey_science.grid(request['source'],item['bounds'],pixel, request.get('max_side', survey_science.MAX_SIDE))
    key = hashlib.sha256(json.dumps(dict(version=VERSION,hips=product['hips'],rgb=product['rgb'],
                        grid=grid),sort_keys=True).encode()).hexdigest()
    path = cache/(key+('.png' if product['rgb'] else '.fits'))
    cache_hit = path.is_file()
    stats = None
    if cache_hit:
        try: stats = validate(path,product['rgb'],grid)
        except Exception: cache_hit = False
    source = 'CDS cache'
    if not cache_hit:
        failures = []
        for index, endpoint in enumerate(ENDPOINTS):
            if not enabled(progress, CDS_KEYS[index]): continue
            try:
                url = endpoint+'?'+urlencode(dict(hips=product['hips'],wcs=json.dumps(grid['wcs']),
                     width=grid['width'],height=grid['height'],format='png' if product['rgb'] else 'fits'))
                # Allow FITS float64 pixels plus header/transport overhead at the
                # requested dimensions. Disabled pixel limits impose no byte cap.
                byte_limit = max(MAX_BYTES, grid['width']*grid['height']*8 + 1024*1024) if request.get('max_side', survey_science.MAX_SIDE) else None
                fetch(url,path,limit=byte_limit)
                try:
                    stats = validate(path,product['rgb'],grid)
                except ValueError as exc:
                    raise InvalidServiceResponse('Invalid CDS survey image response: '+str(exc)) from exc
                source = 'CDS main server' if index == 0 else 'CDS secondary server'
                break
            except Exception as exc:
                path.unlink(missing_ok=True); failures.append((endpoint, exc))
                failed_attempt('cutout', endpoint, exc, index, progress)
        else:
            raise service_failure('cutout', failures)
    return dict(grid=grid,path=str(path),product=product,stats=stats,cache_hit=cache_hit,source=source,
                attribution={k:record.get(k,'') for k in ('obs_title','obs_ack','obs_copyright','obs_copyright_url',
                             'bib_reference','hips_service_url','hips_release_date','hips_order','hips_tile_width')})


def run(request, directory):
    from . import survey_backups
    cache = Path(request['cache']); cache.mkdir(parents=True,exist_ok=True)
    product = request['product']
    diagnostics = []
    def progress(status, detail=None):
        if detail:
            diagnostics.append(detail)
        write_json(directory/'progress.json',dict(status=status, diagnostics=diagnostics,
                                                failed_sources=sorted(progress.failed_sources)))
    progress.sources = dict(request.get('enabled_sources', {}))
    progress.fixed = request.get('fix_sources', False)
    progress.failed_sources = set()
    progress('Retrieving survey image...')
    providers = [p for p in survey_backups.routes(product) if enabled(progress, PROVIDER_KEYS[p])]
    use_cds = any(enabled(progress, key) for key in CDS_KEYS)
    if not use_cds and not providers:
        raise UserMessage('No enabled source supports this survey and band. Enable a source in "Survey mirrors" and try again.')
    metadata_error = None
    try:
        if not use_cds:
            raise ServiceFailure('CDS sources are disabled in "Survey mirrors".')
        record,pixel = metadata(product,cache,progress)
    except Exception as exc:
        if not providers:
            raise
        metadata_error = exc
        record,pixel = {},float(product['native'])
        if not isinstance(exc,ServiceFailure):
            progress('CDS image query failed.', 'CDS survey metadata failed: '+str(exc))
    results = []
    for i,item in enumerate(request['regions']):
        error = metadata_error
        if error is None:
            progress(f'Retrieving image from CDS: region {i+1}/{len(request["regions"])}...')
            try:
                results.append(cutout(request,item,cache,product,record,pixel,progress))
                continue
            except Exception as exc:
                if not providers:
                    raise
                error = exc
                if not isinstance(exc,ServiceFailure):
                    progress('CDS image query failed.', 'CDS survey cutout failed: '+str(exc))
        progress('CDS image query failed. Attempting backup sources...' if use_cds else 'Trying enabled survey sources...')
        grid = survey_science.grid(request['source'],item['bounds'],pixel, request.get('max_side',survey_science.MAX_SIDE))
        failures = [str(error)]
        for provider in providers:
            if not enabled(progress, PROVIDER_KEYS[provider]): continue
            progress(f'Retrieving image from {provider}: region {i+1}/{len(request["regions"])}...')
            try:
                results.append(survey_backups.cutout(provider,product,grid,cache,directory,fetch,validate,write_json))
                break
            except Exception as exc:
                unavailable(progress, PROVIDER_KEYS[provider], exc)
                detail = f'{provider} survey image request failed: {exc}'
                failures.append(detail)
                progress('Survey image source failed.',detail)
                if (isinstance(exc, survey_backups.FieldLimit) and product.get('survey') == 'PANSTARRS'
                        and not product['rgb'] and product['hips'].rsplit('/',1)[-1] in ('z','y')):
                    raise UserMessage("Image not shown : STScI z/y images cannot be larger than 25'. Reduce the region size and try again.") from exc
        else:
            progress('Survey image query failed. Please try again later.')
            raise BackupFailure('. '.join(failures))
    source = Path(request['source']); stat = source.stat()
    if [str(source.resolve()),stat.st_size,stat.st_mtime_ns] != results[0]['grid']['identity']:
        raise ValueError('Analysis FITS changed during survey generation.')
    return dict(results=results)


if __name__ == '__main__':
    if '--contained' in sys.argv and not wait_for_start(): sys.exit(2)
    directory = Path(sys.argv[1])
    try:
        result = run(json.loads((directory/'request.json').read_text(encoding='utf-8')),directory)
    except Exception as exc:
        result = dict(error=str(exc), service_error=isinstance(exc,ServiceFailure),
                      message=str(exc) if getattr(exc, 'user_message', False) else
                              'Survey image query failed. Please try again later.' if isinstance(exc,BackupFailure) else
                              'CDS image query failed. Please try again later.' if isinstance(exc,ServiceFailure) else
                              'Survey image retrieval failed. See "Blender controls" for details.')
    write_json(directory/'result.json',result)
