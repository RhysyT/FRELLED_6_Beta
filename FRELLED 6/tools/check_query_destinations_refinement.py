"""Bounded live checks of revised browser URLs; no catalogue download or import."""
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import json
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks/query-links'
OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer')
package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer import query_links

field = dict(ra=23.4621, dec=30.6602, width=2/60, height=1.5/60,
             radius=1.25/60, redshift_range=(-.001, .01))
settings = dict(ned=True, simbad=False, images=False, ned_mode='MODERN',
                redshifts_only=True, in_range=True, image_server='SDSS',
                types=['GROUPS:GALAXIES'])
settings['simbad'] = True
targets = {link['label']: link['url'] for link in query_links.links(field, settings)}
settings.update(ned=False, in_range=False)
targets['SIMBAD available'] = query_links.links(field, settings)[0]['url']

report = {}
for label, url in targets.items():
    try:
        request = Request(url, headers={'User-Agent': 'FRELLED/6 bounded link check'})
        with urlopen(request, timeout=20) as response:
            sample = response.read(2000000).decode('utf-8', errors='replace')
            report[label] = dict(status=response.status, final_url=response.url,
                                 content_type=response.headers.get('Content-Type', ''),
                                 sample=sample[:500])
            (OUT/(label.replace(' ', '_')+'.html')).write_text(sample, encoding='utf-8')
        if label == '2MASS':
            params = parse_qs(urlparse(report[label]['final_url']).query)
            report[label]['redirect_target'] = params.get('UserTargetWorldPt', [])
        print(label, report[label]['status'], flush=True)
    except Exception as exc:
        detail = exc.read(4096).decode('utf-8', errors='replace') if isinstance(exc, HTTPError) else ''
        report[label] = dict(error=type(exc).__name__+': '+str(exc), url=url, detail=detail[:1500])
        print(label, report[label]['error'], flush=True)
(OUT/'live-refinement.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
