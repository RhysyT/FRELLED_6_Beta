"""Bounded live investigation of independent survey cutout services, not a backend."""
import io
import json
from pathlib import Path
import sys
import time
import types
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer')
package.__path__ = [str(ROOT/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import work_paths

OUT = Path(sys.argv[sys.argv.index('--resume')+1]) if '--resume' in sys.argv else work_paths.job('stage31-survey-backups')
results = json.loads((OUT/'observations.json').read_text()) if '--resume' in sys.argv else []


def fetch(name, url, kind=None):
    suffix = '.fits' if kind == 'fits' else '.jpg' if kind == 'image' else '.txt'
    if any(r['name'] == name and r.get('ok') and r['url'] == url for r in results):
        return (OUT/(name+suffix)).read_bytes()
    start = time.monotonic()
    record = dict(name=name, url=url)
    try:
        with urlopen(Request(url, headers={'User-Agent': 'FRELLED/6 survey-service-investigation'}), timeout=15) as response:
            raw = response.read(4*1024*1024+1)
            if len(raw) > 4*1024*1024:
                raise ValueError('Probe response exceeded 4 MB')
            record.update(status=response.status, final_url=response.url, bytes=len(raw), content_type=response.headers.get('Content-Type'))
        (OUT/(name+suffix)).write_bytes(raw)
        if kind == 'fits':
            import numpy as np
            from astropy.io import fits
            from astropy.wcs import WCS
            with fits.open(io.BytesIO(raw)) as hdus:
                images = [h for h in hdus if h.data is not None]
                record['images'] = [dict(shape=list(h.data.shape), finite=int(np.isfinite(h.data).sum()),
                                         band=h.header.get('BAND', h.header.get('FILTER')), ctype=list(WCS(h.header).wcs.ctype)) for h in images]
        elif kind == 'image':
            from PIL import Image
            with Image.open(io.BytesIO(raw)) as image:
                record.update(size=list(image.size), mode=image.mode)
                image.verify()
        record['ok'] = True
    except Exception as exc:
        record.update(ok=False, error=str(exc))
        raw = None
    record['seconds'] = round(time.monotonic()-start, 2)
    results.append(record)
    (OUT/'observations.json').write_text(json.dumps(results, indent=2))
    print(name, 'OK' if record['ok'] else record['error'], record['seconds'], flush=True)
    return raw


position = dict(ra=143.042, dec=21.5)
legacy = 'https://www.legacysurvey.org/viewer/'
for layer, bands in [('ls-dr10', 'griz'), ('sdss', 'ugriz'), ('galex', 'nf'), ('2mass', 'jhk'), ('ps1', 'grizy')]:
    params = dict(position, layer=layer, width=32, height=24, pixscale=1.)
    fetch('legacy-'+layer+'-rgb', legacy+'jpeg-cutout?'+urlencode(params), 'image')
    fetch('legacy-'+layer+'-bands', legacy+'fits-cutout?'+urlencode(dict(params, bands=bands)), 'fits')

ps = 'https://ps1images.stsci.edu/cgi-bin/'
table = fetch('ps1-filenames', ps+'ps1filenames.py?'+urlencode(dict(position, filters='grizy', type='stack')))
if table:
    from astropy.table import Table
    rows = Table.read(table.decode().splitlines(), format='ascii.basic', guess=False)
    files = {str(r['filter']): str(r['filename']) for r in rows}
    if 'g' in files:
        fetch('ps1-g', ps+'fitscut.cgi?'+urlencode(dict(position, size=32, format='fits', red=files['g'])), 'fits')
    if all(b in files for b in 'irg'):
        fetch('ps1-rgb', ps+'fitscut.cgi?'+urlencode(dict(position, size=32, format='jpg', red=files['i'], green=files['r'], blue=files['g'])), 'image')

sky = 'https://skyview.gsfc.nasa.gov/cgi-bin/images?'
for survey in ['DSS2 Red', '2MASS-J', 'GALEX Near UV', 'SDSSg']:
    fetch('skyview-'+survey.replace(' ', '-'), sky+urlencode(dict(Survey=survey, Position='143.042,21.5',
          Coordinates='J2000', Projection='Tan', Pixels='32,24', Size='0.01,0.0075', Return='FITS')), 'fits')
stem = fetch('skyview-rgb', sky+urlencode(dict(Survey='DSS2 IR,DSS2 Red,DSS2 Blue', Position='143.042,21.5',
      Coordinates='J2000', Projection='Tan', Pixels='32,24', Size='0.01,0.0075', RGB='true', Return='filename')))
if stem:
    import re
    name = stem.decode().strip()
    if re.fullmatch(r'[A-Za-z0-9_-]+', name):
        fetch('skyview-rgb-image', 'https://skyview.gsfc.nasa.gov/tempspace/fits/'+name+'_rgb.jpg', 'image')
fetch('skyview-form', 'https://skyview.gsfc.nasa.gov/current/cgi/basicform.pl')
fetch('legacy-server-source', 'https://raw.githubusercontent.com/legacysurvey/imagine/main/map/views.py')
(work_paths.root()/'stage31-survey-backups-latest.txt').write_text(str(OUT))
print('Evidence:', OUT, flush=True)
