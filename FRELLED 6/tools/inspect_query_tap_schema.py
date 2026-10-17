"""Inspect public TAP metadata for spatial and survey-filter implementation."""
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
import json

queries = {
    'NED': ('https://ned.ipac.caltech.edu/tap/sync',
        "SELECT table_name,column_name,description FROM TAP_SCHEMA.columns WHERE table_name='NEDTAP.objdir'"),
    'SIMBAD': ('https://simbad.cds.unistra.fr/simbad/sim-tap/sync',
        "SELECT table_name,column_name,description FROM TAP_SCHEMA.columns WHERE table_name IN ('basic','ident','ids','ref','has_ref')"),
}
report = {}
for provider, (endpoint, query) in queries.items():
    request = Request(endpoint, data=urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',QUERY=query)).encode())
    with urlopen(request,timeout=60) as response:
        report[provider] = response.read(1000000).decode()
out = Path(__file__).resolve().parents[1]/'work/viewer-checks/query-import/tap-schema.json'
out.write_text(json.dumps(report,indent=2),encoding='utf-8')
for provider, body in report.items():
    print(provider)
    print('\n'.join(line for line in body.splitlines() if any(word in line.lower() for word in
        ('ref','name','oid','id','cat'))))
