"""One bounded NED TAP cone beyond the NED web form's 60 arcmin limit."""
from pathlib import Path
import json
import sys
import time
import types

ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]
sys.modules['viewer']=package
from viewer import query_catalog

field=dict(ra=192.099625,dec=8.4874083,radius=1.1,
           redshift_range=[.003365,.003367])
settings=dict(types=['NED:G'],redshifts_only=True,in_range=True)
start=time.monotonic()
rows=query_catalog.fetch('NED',field,settings)
report=dict(radius_deg=field['radius'],elapsed_s=round(time.monotonic()-start,3),
            count=len(rows),ngc4698=any('4698' in row['name'] for row in rows))
assert report['ngc4698'],report
out=ROOT/'work/viewer-checks/query-import/large-cone.json'
out.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
