"""Small live checks of Stage 9 browser destinations. Run explicitly."""
from pathlib import Path
from urllib.request import Request, urlopen
import json
import subprocess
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
             radius=1.25/60)
settings = dict(ned=True, simbad=True, images=False, ned_mode='MODERN',
                redshifts_only=False, image_server='SDSS', types=[])
targets = {}
for mode in ('MODERN', 'CLASSIC'):
    settings['ned_mode'] = mode
    targets['NED '+mode] = query_links.links(field, settings)[0]['url']
targets['SIMBAD'] = query_links.links(field, settings)[1]['url']
settings['ned'] = settings['simbad'] = False
settings['images'] = True
for server in ('SDSS', 'LEGACY', 'GALEX', 'PANSTARRS', 'DSS2', '2MASS', 'CUSTOM'):
    settings['image_server'] = server
    targets[server] = query_links.links(field, settings, 'CDS/P/DSS2/color')[0]['url']

report = {}
for label, url in targets.items():
    try:
        req = Request(url, headers={'User-Agent': 'FRELLED/6 link-check (small, one-off browser URL verification)'})
        with urlopen(req, timeout=18) as response:
            head = response.read(2000)
            report[label] = dict(status=response.status, final_url=response.url,
                                 content_type=response.headers.get('Content-Type', ''),
                                 sample=head[:300].decode('utf-8', errors='replace'))
        print(label, report[label]['status'], report[label]['content_type'], flush=True)
    except Exception as exc:
        if 'CERTIFICATE_VERIFY_FAILED' in str(exc):
            try:
                result = subprocess.run(['curl.exe', '-L', '-s', '-o', 'NUL',
                    '-w', '%{http_code}|%{url_effective}|%{content_type}',
                    '--max-time', '18', url], capture_output=True, text=True, check=True)
                status, final_url, content_type = result.stdout.split('|', 2)
                report[label] = dict(status=int(status), final_url=final_url,
                                     content_type=content_type, verified_by='Windows curl')
                print(label, status, content_type, flush=True)
                continue
            except Exception as fallback:
                exc = fallback
        report[label] = dict(error=type(exc).__name__+': '+str(exc), url=url)
        print(label, report[label]['error'], flush=True)
(OUT/'live-destinations.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
