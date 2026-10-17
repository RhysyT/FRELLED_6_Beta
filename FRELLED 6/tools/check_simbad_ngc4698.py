"""Bounded regression for VCC 2070, whose SIMBAD primary type is Sy2."""
from pathlib import Path
from urllib.request import urlopen
import json
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'work/viewer-checks/simbad-ngc4698'
OUT.mkdir(parents=True, exist_ok=True)
package = types.ModuleType('viewer'); package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from viewer import query_links

# Rhys's resolved position, 3 arcmin square. Explicit test z interval encloses
# SIMBAD's reported z=0.003371; the original region's spectral width is unknown.
field = dict(ra=(12+48/60+22.91/3600)*15, dec=8+29/60+14.67/3600,
             width=.05, height=.05, radius=.05/2**.5,
             redshift_range=(.0033, .00345))
settings = dict(ned=False, simbad=True, images=False, ned_mode='MODERN',
                types=['NED:G', 'SIMBAD:G'])
report = {}
try:
    for label, redshifts, in_range in [('no-redshift', False, False),
                                      ('available', True, False), ('range', True, True)]:
        link = query_links.links(field, dict(settings, redshifts_only=redshifts, in_range=in_range))[0]
        assert not any('not applied' in note for note in link['notes'])
        with urlopen(link['url'], timeout=25) as response:
            body = response.read(1000000).decode('utf-8', errors='replace')
            content_type = response.headers.get('Content-Type', '')
        (OUT/(label+'.html')).write_text(body, encoding='utf-8')
        found = 'NGC  4698' in body and 'Sy2' in body
        assert 'text/html' in content_type and 'cdsPageTitle' in body and found, label
        report[label] = dict(url=link['url'], ngc4698_found=found, formatted_html=True)
        print(label, 'NGC 4698 found in formatted HTML', flush=True)
finally:
    (OUT/'checks.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
