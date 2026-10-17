"""Tiny live asynchronous queries against each preset and provider."""
from pathlib import Path
import concurrent.futures,json,sys,types
ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer');package.__path__=[str(ROOT/'viewer')];sys.modules['viewer']=package
from viewer import catalogue_services as s,catalogue_results as r
OUT=ROOT/'work/viewer-checks/advanced-catalogues/live';OUT.mkdir(parents=True,exist_ok=True)
def run(item):
    key,preset=item;folder=OUT/key;folder.mkdir(exist_ok=True);job=[]
    def state(value):
        job.append(value)
        path=folder/'tap-job.json'
        if value:r.write_json(path,value)
        else:path.unlink(missing_ok=True)
    try:
        metadata=s.discover(preset['provider'],folder,table_name=preset['table'])
        mapping=s.validate_mapping(preset['mapping'],metadata['columns'])
        missing={k:v for k,v in preset['mapping'].items() if k in ('ra','dec','name','id','type','spectral','brightness','aliases') and k not in mapping}
        assert not missing,missing
        field=dict(ra=23.4621,dec=30.66,radius=.01)
        if key=='HIPASS':field=dict(ra=225.0641667,dec=1.9025,radius=.003)
        spec=dict(provider=preset['provider'],table=preset['table'],columns=metadata['columns'],
                  mapping=mapping,retrieve=[],remote_conditions=dict(logic='ALL',children=[]),local_dependencies=[])
        sql=s.builder(spec,field).replace('SELECT ','SELECT TOP 3 ',1)
        table=s.fetch(preset['provider'],sql,folder/'async-sample.vot',row_limit=3,byte_limit=1024*1024,job_state=state)
        rows=r.mapped_rows(table,mapping,preset['provider'],key)
        if key=='RC3':
            assert all(abs(row['ra']-23.4621)<.1 for row in rows),'RC3 coordinate representation'
        return key,dict(count=len(table),columns=r.columns(table),mapping=mapping,adql=sql,
                        rows=rows,jobs=job,cleanup_confirmed=not (folder/'tap-job.json').is_file())
    except Exception as exc:return key,dict(error=str(exc),jobs=job)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    answer={}
    for key,value in pool.map(run,s.PRESETS.items()):
        answer[key]=value;print(key,value.get('error') or dict(count=value['count'],cleanup=value['cleanup_confirmed']),flush=True)
r.write_json(OUT/'async-queries.json',answer)
assert all('error' not in value for value in answer.values()),'One or more live queries failed'

