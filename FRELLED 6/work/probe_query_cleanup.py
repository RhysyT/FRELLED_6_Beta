from pathlib import Path
import sys,types,json
from urllib.parse import urlencode
ROOT=Path('FRELLED 6').resolve()
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]; sys.modules['viewer']=package
from viewer import query_transport as transport
path=ROOT/'work/viewer-checks/query-network/tap-job.json'
job=json.loads(path.read_text())['url']
try:
    body,location=transport.request(job,data=urlencode({'ACTION':'DELETE'}).encode(),timeout=15,attempts=1,max_body=65536)
    print('POST_DELETE_OK',len(body),location)
    path.unlink()
except Exception as exc:
    print(type(exc).__name__,str(exc))
    if hasattr(exc,'read'): print(exc.read(1000).decode(errors='replace'))
    raise
