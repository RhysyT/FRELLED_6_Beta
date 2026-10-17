from pathlib import Path
import sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6')
package=types.ModuleType('viewer');package.__path__=[str(root/'viewer')];sys.modules['viewer']=package
from viewer import query_transport
for path in (root/'work/viewer-checks/advanced-catalogues/live').glob('*/tap-job.json'):
    job=json.loads(path.read_text(encoding='utf-8'))
    try: print(path.parent.name,query_transport.request(job['url']+'/phase',timeout=10,attempts=1)[0].decode(),flush=True)
    except Exception as exc: print(path.parent.name,str(exc),flush=True)

