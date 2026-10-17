from pathlib import Path
import sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6');p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s,catalogue_results as r
folder=root/'work/viewer-checks/advanced-catalogues/live/GAIA';preset=s.PRESETS['GAIA'];metadata=s.discover('GAIA',folder,table_name=preset['table'])
spec=dict(provider='GAIA',table=preset['table'],columns=metadata['columns'],mapping=preset['mapping'],retrieve=[],remote_conditions=dict(logic='ALL',children=[]))
sql=s.builder(spec,dict(ra=23.4621,dec=30.66,radius=.003)).replace('SELECT ','SELECT TOP 1 ',1);jobs=[]
def state(job):
    jobs.append(job)
    path=folder/'tap-job.json'
    if job:r.write_json(path,job)
    else:path.unlink(missing_ok=True)
table=s.fetch('GAIA',sql,folder/'verified.vot',row_limit=1,job_state=state)
result=dict(count=len(table),adql=sql,mapping=preset['mapping'],jobs=jobs,cleanup_confirmed=jobs[-1] is None,rows=r.mapped_rows(table,preset['mapping'],'GAIA','GAIA'))
r.write_json(folder/'verified.json',result);print('GAIA_FINAL',len(table),'rows','cleanup',result['cleanup_confirmed'],flush=True)
