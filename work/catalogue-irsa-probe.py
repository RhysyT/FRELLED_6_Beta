from pathlib import Path
import sys,types,concurrent.futures
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6')
p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s
from urllib.parse import urlencode

def call(mode):
    values=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable',QUERY='SELECT TOP 1 ra,dec,designation,j_m FROM fp_psc WHERE CONTAINS(POINT(ra,dec),CIRCLE(23.4621,30.66,0.003))=1',MAXREC=2)
    try:
        if mode=='sync':
            t=s.fetch('IRSA',values['QUERY'],root/'work/viewer-checks/advanced-catalogues/live/IRSA-sync.vot',row_limit=1,asynchronous_query=False);print(mode,len(t),flush=True)
        else:
            data=urlencode(values).encode()
            body,url=s.uws_mutation(s.service('IRSA')['base']+'/async'+('?' + urlencode(values) if mode=='get' else ''),data=None if mode=='get' else data,timeout=35)
            print(mode,url,body[:200],flush=True)
            canonical=s.canonical_job(url,'IRSA')
            if canonical:
                print(mode,s.query_transport.request(canonical+'/phase',attempts=1,timeout=10)[0],flush=True)
                s.cleanup(canonical,'IRSA');print(mode,'deleted',flush=True)
    except Exception as exc:print(mode,str(exc),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(call,['sync','pending','get']))
