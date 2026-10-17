from pathlib import Path
import sys,types,time,concurrent.futures
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6');p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s,catalogue_results as r
from urllib.parse import urlencode
from urllib.request import Request,urlopen
queries=["SELECT TOP 1 source_id,designation,ra,dec FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',23.4621,30.66,0.01))","SELECT TOP 1 source_id,designation,ra,dec FROM gaiadr3.gaia_source WHERE CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',23.4621,30.66,0.01))=1"]
def run(item):
    index,sql=item;start=time.monotonic()
    try:
        data=urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable_plain',MAXREC=2,QUERY=sql)).encode()
        with urlopen(Request(s.service('GAIA')['base']+'/sync',data=data),timeout=25) as response:body=response.read(128*1024)
        path=root/'work/viewer-checks/advanced-catalogues/live'/('gaia-index-'+str(index)+'.vot');path.write_bytes(body);table=r.load_table(path)
        print(index,len(table),round(time.monotonic()-start,2),flush=True)
    except Exception as exc:print(index,str(exc),round(time.monotonic()-start,2),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,enumerate(queries)))
