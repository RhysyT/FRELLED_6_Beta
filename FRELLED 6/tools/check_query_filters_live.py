"""Small live TAP polygons, survey-name predicates and keyset continuation."""
from pathlib import Path
import json
import sys
import types
import numpy as np
from astropy.wcs import WCS

ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]
sys.modules['viewer']=package
from viewer import query_catalog, query_footprint, query_links

w=WCS(naxis=2); w.wcs.ctype=['RA---TAN','DEC--TAN']
w.wcs.crval=[192.099625,8.4874083]; w.wcs.crpix=[50.5,10.5]; w.wcs.cdelt=[-.0008,.0008]
bounds=[[0,0,0],[100,20,3]]
field=query_footprint.prepare(w,bounds,query_links.footprint(w,bounds),True)
report={}
for provider in ('NED','SIMBAD'):
    rows=query_catalog.fetch(provider,field,{},w)
    filtered=query_catalog.fetch(provider,field,dict(exclude_sdss=True,exclude_wise=True),w)
    prefixes=('sdss','wise','allwise','catwise','unwise')
    assert {r['catalogue_id'] for r in filtered}=={r['catalogue_id'] for r in rows if not r['name'].casefold().startswith(prefixes)}
    assert any('4698' in r['name'] for r in filtered)
    assert query_footprint.filter_rows(filtered,field,w)==filtered
    # Two one-row service pages exercise catalogue ID typing and continuation
    # without requesting a dense field or re-fetching every row in tiny pages.
    query_catalog.PAGE_SIZE=1
    try:
        first=query_catalog.fetch_page(provider,field,{})
        second=query_catalog.fetch_page(provider,field,{},first[-1]['catalogue_id']) if first else []
        assert first and (not second or second[0]['catalogue_id']>first[-1]['catalogue_id'])
    finally:
        query_catalog.PAGE_SIZE=1000
    report[provider]=dict(retrieved=len(rows),retained=len(filtered),excluded=[r['name'] for r in rows if r['name'].casefold().startswith(prefixes)],
        names=[r['name'] for r in filtered],first_id=first[0]['catalogue_id'],next_id=second[0]['catalogue_id'] if second else None)
out=ROOT/'work/viewer-checks/query-filters/live.json'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
