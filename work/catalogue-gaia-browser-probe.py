from pathlib import Path
import sys,types,concurrent.futures
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6');p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s
from urllib.parse import urlencode
from urllib.error import HTTPError

def run(sql):
    try:
        body,_=s.query_transport.request(s.service('GAIA')['base']+'/sync',data=urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable',MAXREC=10,QUERY=sql)).encode(),attempts=1,timeout=20)
        print(sql,body[:120],flush=True)
    except HTTPError as exc:print(sql,exc.code,exc.read(3000).decode(errors='replace'),flush=True)
    except Exception as exc:print(sql,str(exc),flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(run,['SELECT TOP 2 table_name,description FROM TAP_SCHEMA.tables',"SELECT TOP 2 table_name,description FROM TAP_SCHEMA.tables WHERE table_name LIKE '%gaiadr3.gaia_source%'","SELECT TOP 2 table_name,description FROM TAP_SCHEMA.tables WHERE table_name LIKE '%gaiadr3.gaia_source%' OR description LIKE '%gaiadr3.gaia_source%'"]))
