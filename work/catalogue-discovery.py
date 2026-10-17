from pathlib import Path
import sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6')
package=types.ModuleType('viewer');package.__path__=[str(root/'viewer')];sys.modules['viewer']=package
from viewer import catalogue_services as s
for provider,search in [('NED','objdir'),('VIZIER','rc3'),('VIZIER','hicat')]:
    out=root/'work/viewer-checks/advanced-catalogues/live'/('search-'+provider+'-'+search);out.mkdir(exist_ok=True)
    try:
        answer=s.discover(provider,out,search=search)
        print(provider,search,json.dumps(answer),flush=True)
    except Exception as exc: print(provider,search,str(exc),flush=True)

