from pathlib import Path
import sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6');p=types.ModuleType('viewer');p.__path__=[str(root/'viewer')];sys.modules['viewer']=p
from viewer import catalogue_services as s
job=json.loads((root/'work/viewer-checks/advanced-catalogues/live/GAIA/tap-job.json').read_text(encoding='utf-8'))
for label,url,data,method in [('phase',job['url']+'/phase',None,None),('delete',job['url'],None,'DELETE'),('deletejobs',s.service('GAIA')['base']+'/deletejobs',('JOB_IDS='+job['url'].rsplit('/',1)[-1]).encode(),None),('phase_after',job['url']+'/phase',None,None)]:
    try: print(label,s.uws_mutation(url,data,method,timeout=10),flush=True)
    except Exception as exc:print(label,str(exc),flush=True)
