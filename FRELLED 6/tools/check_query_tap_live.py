"""Two bounded live TAP requests around NGC 4698; no Blender scene changes."""
from pathlib import Path
import json
import sys
import types

ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]
sys.modules['viewer']=package
from viewer import query_catalog

field=dict(ra=192.099625,dec=8.4874083,radius=.025,redshift_range=[.0033,.00345])
settings=dict(types=['GROUPS:GALAXIES'],redshifts_only=True,in_range=True)
report={}
for provider in ('NED','SIMBAD'):
    rows=query_catalog.fetch(provider,field,settings)
    report[provider]=dict(count=len(rows),matches=[dict(name=row['name'],object_type=row['object_type'],
        redshift=row['redshift']) for row in rows if '4698' in row['name']][:5])
    assert report[provider]['matches'],provider+' did not return NGC 4698'
out=ROOT/'work/viewer-checks/query-import/live.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
