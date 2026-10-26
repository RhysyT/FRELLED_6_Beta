"""Deterministic TAP retry, incomplete-response and async lifecycle checks."""
from regression_paths import work as check_work
from pathlib import Path
import http.client
import json
import ssl
import sys
import types
from unittest.mock import patch
from urllib.error import HTTPError, URLError

ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]
sys.modules['viewer']=package
from viewer import query_transport as transport, query_catalog
report={}
def check(name,value):
    assert value,name
    report[name]=True
class Response:
    def __init__(self,body=b'complete',url='https://ned.ipac.caltech.edu/tap/sync',length=None):
        self.body=body; self.url=url
        self.headers={} if length is None else {'Content-Length':str(length)}
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self,n): return self.body[:n]
    def geturl(self): return self.url
ssl_failure=URLError(ssl.SSLEOFError(8,'UNEXPECTED_EOF_WHILE_READING'))
messages=[]
with patch.object(transport,'urlopen',side_effect=[ssl_failure,Response()]) as opener, patch.object(transport.time,'sleep'):
    body,_=transport.request('https://ned.ipac.caltech.edu/tap/sync',status=messages.append)
check('ssl_eof_retry',body==b'complete' and opener.call_count==2 and '2/3' in messages[0])
with patch.object(transport,'urlopen',side_effect=[Response(b'partial',length=100),Response(b'complete',length=8)]) as opener, patch.object(transport.time,'sleep'):
    body,_=transport.request('https://ned.ipac.caltech.edu/tap/sync')
check('incomplete_length_retry',body==b'complete' and opener.call_count==2)
with patch.object(transport,'urlopen',side_effect=TimeoutError('read timed out')) as opener,patch.object(transport.time,'sleep'):
    try: transport.request('https://ned.ipac.caltech.edu/tap/sync')
    except ValueError as exc: exhausted='3 attempt' in str(exc) and 'timed out' in str(exc)
    else: exhausted=False
check('bounded_timeout_retry',exhausted and opener.call_count==3)
for name,error in [('certificate',ssl.SSLCertVerificationError(1,'untrusted certificate')),
                   ('http400',HTTPError('https://ned.ipac.caltech.edu/tap/sync',400,'invalid query',{},None))]:
    with patch.object(transport,'urlopen',side_effect=error) as opener,patch.object(transport.time,'sleep'):
        try: transport.request('https://ned.ipac.caltech.edu/tap/sync')
        except Exception as exc: same=exc is error
        else: same=False
    check('no_retry_'+name,same and opener.call_count==1)
with patch.object(transport,'urlopen',side_effect=[HTTPError('https://ned.ipac.caltech.edu/tap/sync',503,'busy',{},None),Response()]) as opener,patch.object(transport.time,'sleep'):
    body,_=transport.request('https://ned.ipac.caltech.edu/tap/sync')
check('http503_retry',body==b'complete' and opener.call_count==2)
job=transport.NED_ASYNC+'/42'
states=[]; messages=[]
responses=[(b'<job/>',job),(b'QUEUED',job+'/phase'),(b'EXECUTING',job+'/phase'),
           (b'COMPLETED',job+'/phase'),(b'catalogue csv',job+'/results/result'),(b'',job)]
with patch.object(transport,'request',side_effect=responses) as requester,patch.object(transport.time,'sleep'):
    body=transport.async_ned({'QUERY':'SELECT TOP 1 * FROM objdir'},messages.append,states.append)
check('async_completed_download_cleanup',body==b'catalogue csv' and states==[job,None] and
      requester.call_args_list[-1].kwargs['data']==b'ACTION=DELETE' and any('executing' in m for m in messages))
responses=[(b'<job/>',job),(b'ERROR',job+'/phase'),(b'',job)]
with patch.object(transport,'request',side_effect=responses) as requester:
    try: transport.async_ned({'QUERY':'invalid'})
    except ValueError as exc: failed='ERROR' in str(exc)
    else: failed=False
check('async_error_cleanup',failed and requester.call_args_list[-1].kwargs['data']==b'ACTION=DELETE')
with patch.object(transport,'request',side_effect=[(b'<job/>',job),(b'',job)]) as requester,patch.object(transport.time,'monotonic',side_effect=[0,1000]):
    try: transport.async_ned({'QUERY':'long'})
    except ValueError as exc: expired='time limit' in str(exc)
    else: expired=False
check('async_deadline_cleanup',expired and requester.call_args_list[-1].kwargs['data']==b'ACTION=DELETE')
check('job_url_constrained',transport.valid_job(job) and not transport.valid_job('https://example.org/tap/async/42') and not transport.valid_job(transport.NED_ASYNC))
field=dict(ra=187.2,dec=8.02,radius=5.3)
body=b'prefname,ra,dec,prefphytype,z,catalogue_id\nNGC test,187.2,8.02,G,.004,1\n'
with patch.object(transport,'async_ned',return_value=body) as asynchronous,patch.object(transport,'request') as synchronous:
    rows=query_catalog.fetch_page('NED',field,{})
check('large_ned_routes_async',len(rows)==1 and asynchronous.call_count==1 and not synchronous.called)
with patch.object(transport,'async_ned') as asynchronous,patch.object(transport,'request',return_value=(body,'')) as synchronous:
    rows=query_catalog.fetch_page('NED',dict(field,radius=.04),{})
check('small_ned_routes_sync',len(rows)==1 and synchronous.call_count==1 and not asynchronous.called)
messages=[]
pages=[[dict(query_catalog.parse('NED',body)[0],catalogue_id=1)],[dict(query_catalog.parse('NED',body)[0],catalogue_id=2)],[]]
with patch.object(query_catalog,'PAGE_SIZE',1),patch.object(query_catalog,'fetch_page',side_effect=pages):
    rows=query_catalog.fetch('NED',field,{},status=messages.append)
check('next_page_progress_explicit',len(rows)==2 and any('page 2 (1 retained)' in m for m in messages))
OUT=check_work('viewer-checks/query-network'); OUT.mkdir(parents=True,exist_ok=True)
(OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('QUERY_NETWORK_CHECKS',len(report))
