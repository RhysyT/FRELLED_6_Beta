from pathlib import Path
import concurrent.futures,sys,types,json
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6')
package=types.ModuleType('viewer');package.__path__=[str(root/'viewer')];sys.modules['viewer']=package
from viewer import query_transport as t
path=root/'work/viewer-checks/advanced-catalogues/live/GAIA/tap-job.json'
if path.exists():
    url=json.loads(path.read_text(encoding='utf-8'))['url']
    def get(suffix):
        try:return suffix,t.request(url+suffix,timeout=8,attempts=1,max_body=65536)[0].decode()[:2000]
        except Exception as exc:return suffix,str(exc)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for item in pool.map(get,('','/phase')):print(item,flush=True)

