from pathlib import Path
import concurrent.futures,sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6')
package=types.ModuleType('viewer');package.__path__=[str(root/'viewer')];sys.modules['viewer']=package
from viewer import query_transport as t
def run(path):
    job=json.loads(path.read_text(encoding='utf-8'))
    try:
        body=t.request(job['url']+'/error',timeout=8,attempts=1,max_body=32768)[0].decode(errors='replace')
        return path.parent.name,body[:3500]
    except Exception as exc:return path.parent.name,str(exc)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for name,error in pool.map(run,(root/'work/viewer-checks/advanced-catalogues/live').glob('*/tap-job.json')):
        print(name,error,flush=True)

