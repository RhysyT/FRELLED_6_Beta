"""Small live HTML/type-filter regression, using a private cookie jar."""
from pathlib import Path
from urllib.request import build_opener, HTTPCookieProcessor
from http.cookiejar import CookieJar
from urllib.parse import parse_qs, urlparse
import json
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks/simbad-web'
OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer import query_links

field = dict(ra=23.4621, dec=30.6602, width=2/60, height=1.5/60,
             radius=1.25/60, redshift_range=(-.001, .01))
settings = dict(ned=False, simbad=True, images=False, ned_mode='MODERN',
                redshifts_only=False, in_range=False, types=[])
opener = build_opener(HTTPCookieProcessor(CookieJar()))
report = {}


def fetch(label, url, html=True):
    with opener.open(url, timeout=25) as response:
        body = response.read(2000000).decode('utf-8', errors='replace')
        content_type = response.headers.get('Content-Type', '')
    (OUT/(label+'.html' if html else label+'.txt')).write_text(body, encoding='utf-8')
    report[label] = dict(url=url, content_type=content_type, bytes=len(body),
                         object_links=body.count('sim-id?Ident='),
                         m33=('>M  33</A>' in body or 'astronomical object called M  33' in body))
    if html:
        assert 'text/html' in content_type.lower(), (label, content_type)
        assert 'cdsPageTitle' in body and 'sim-fout' in body, label
        assert 'QUERY ERROR' not in body.upper() and 'UNRECOGNIZED' not in body.upper(), label
    print(label, report[label], flush=True)
    return body


try:
    url = query_links.links(field, settings)[0]['url']
    fetch('ascii-preference', url.replace('output.format=HTML', 'output.format=ASCII'), html=False)
    fetch('coordinate-html', url)
    assert report['coordinate-html']['object_links'] > 0
    settings.update(redshifts_only=True, in_range=True, types=['GROUPS:GALAXIES'])
    fetch('galaxies-range-html', query_links.links(field, settings)[0]['url'])
    assert report['galaxies-range-html']['m33']
    settings['types'] = ['SIMBAD:GiG']
    fetch('native-type-html', query_links.links(field, settings)[0]['url'])
    assert report['native-type-html']['m33']
    settings['types'] = ['SIMBAD:GiG', 'SIMBAD:*']
    fetch('or-types-html', query_links.links(field, settings)[0]['url'])
    assert report['or-types-html']['object_links'] > report['native-type-html']['object_links']
    settings.update(redshifts_only=False, in_range=False, types=['SIMBAD:GiG'])
    fetch('type-without-redshift-html', query_links.links(field, settings)[0]['url'])
    assert report['type-without-redshift-html']['m33']
    report['passed'] = True
finally:
    (OUT/'checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
