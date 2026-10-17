from pathlib import Path
import sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6')
package=types.ModuleType('viewer');package.__path__=[str(root/'viewer')];sys.modules['viewer']=package
from viewer import catalogue_services as s,catalogue_results as r
for provider in ('NED','SIMBAD'):
    folder=root/'work/viewer-checks/advanced-catalogues/live'/provider
    preset=s.PRESETS[provider];m=s.discover(provider,folder,table_name=preset['table'])
    spec=dict(provider=provider,table=preset['table'],columns=m['columns'],mapping=preset['mapping'],retrieve=[],remote_conditions=dict(logic='ALL',children=[]))
    sql=s.builder(spec,dict(ra=23.4621,dec=30.66,radius=.003)).replace('SELECT ','SELECT TOP 1 ',1)
    jobs=[]
    try:
        table=s.fetch(provider,sql,folder/'verified.vot',row_limit=1,job_state=lambda job:jobs.append(job))
        print(provider,len(table),'rows',jobs,flush=True)
    except Exception as exc:print(provider,str(exc),flush=True)

