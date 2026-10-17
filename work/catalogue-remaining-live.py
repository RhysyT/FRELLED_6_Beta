from pathlib import Path
import sys,types,json,concurrent.futures
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6');p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s,catalogue_results as r
out=root/'work/viewer-checks/advanced-catalogues/live'
def run(key):
    preset=s.PRESETS[key];folder=out/key;state=[]
    metadata=s.discover(preset['provider'],folder,table_name=preset['table']);mapping=s.validate_mapping(preset['mapping'],metadata['columns'])
    spec=dict(provider=preset['provider'],table=preset['table'],columns=metadata['columns'],mapping=mapping,retrieve=[],remote_conditions=dict(logic='ALL',children=[]))
    sql=s.builder(spec,dict(ra=23.4621,dec=30.66,radius=.003)).replace('SELECT ','SELECT TOP 1 ',1)
    try:
        table=s.fetch(preset['provider'],sql,folder/'verified.vot',row_limit=1,job_state=lambda job:state.append(job))
        result=dict(count=len(table),adql=sql,mapping=mapping,jobs=state,cleanup_confirmed=bool(state and state[-1] is None),rows=r.mapped_rows(table,mapping,preset['provider'],key))
    except Exception as exc:result=dict(error=str(exc),jobs=state)
    r.write_json(folder/'verified.json',result);print(key,result,flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,['2MASS_PSC','2MASS_XSC','ALLWISE']))
for key in ('NED','SIMBAD'):
    run(key)
