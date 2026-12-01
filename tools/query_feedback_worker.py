"""Contained offline catalogue worker for the native partial-service check."""
import json
import os
from pathlib import Path
import sys
import types

package=types.ModuleType('viewer')
package.__path__=[str(Path(__file__).resolve().parents[1]/'FRELLED 6/viewer')]
sys.modules['viewer']=package
sys.modules['viewer.worker_bootstrap']=sys.modules['worker_bootstrap']
from viewer import query_catalog, query_worker


def fetch(provider,field,settings,*args,**kwargs):
    if provider=='NED': raise ValueError('NED fixture HTTP 503 after retries')
    return [dict(json.loads(Path(os.environ['FRELLED_QUERY_ROW']).read_text()),provider=provider)]


query_catalog.fetch=fetch
query_worker.main(sys.argv[1])
