from pathlib import Path
import sys,types,concurrent.futures,time
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6');p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s,catalogue_results as r
from urllib.parse import urlencode
from urllib.request import Request,urlopen
queries=["SELECT TOP 10 ra,dec,designation,j_m FROM fp_psc WHERE CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',23.4621,30.66,0.003))=1",'SELECT TOP 10 ra,dec,designation,j_m FROM fp_psc WHERE ra BETWEEN 23.458 AND 23.466 AND dec BETWEEN 30.657 AND 30.663',"SELECT TOP 10 ra,dec,designation,j_m FROM fp_psc WHERE CONTAINS(POINT(ra,dec),CIRCLE(23.4621,30.66,0.003))=1 AND (ra BETWEEN 23.458 AND 23.466 AND dec BETWEEN 30.657 AND 30.663)"]
def run(item):
    index,sql=item;start=time.monotonic()
    try:
        data=urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable',MAXREC=11,QUERY=sql)).encode()
        with urlopen(Request(s.service('IRSA')['base']+'/sync',data=data),timeout=25) as response:body=response.read(128*1024)
        path=root/'work/viewer-checks/advanced-catalogues/live'/('irsa-alt-'+str(index)+'.vot');path.write_bytes(body);table=r.load_table(path)
        print(index,len(table),round(time.monotonic()-start,2),flush=True)
    except Exception as exc:print(index,str(exc),round(time.monotonic()-start,2),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(run,enumerate(queries)))
