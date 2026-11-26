"""Bounded live NED sync/async comparisons, retaining job documents and cleanup."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import types

REPO=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer');package.__path__=[str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer']=package
from viewer import catalogue_services as services,query_transport as transport,work_paths

parser=argparse.ArgumentParser()
parser.add_argument('--radius',type=float,nargs='+',default=[.001,1.5])
args=parser.parse_args()
os.environ['FRELLED_WORK_DIR']=str(REPO.parent/'Beta Release Testing/OS1')
OUT=work_paths.job('ned-async')
assert len(str(OUT/'1.5/active-job.json'))<240
report=dict(cases=[])
for radius in args.radius:
    case=dict(radius=radius,events=[],jobs=[])
    report['cases'].append(case)
    folder=OUT/str(radius);folder.mkdir()
    sql="SELECT TOP 3 objid,ra,dec FROM objdir WHERE CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',23.4621,30.6599,"+str(radius)+'))=1'
    case['adql']=sql
    active={}
    def state(job):
        if job:
            active.update(job)
            case['jobs'].append(dict(job))
            (folder/'active-job.json').write_text(json.dumps(job))
        else:
            case['cleaned']=True
            (folder/'active-job.json').unlink(missing_ok=True)
    def status(message):
        case['events'].append(dict(seconds=round(time.monotonic()-started,3),status=message))
        print(radius,message,flush=True)
        if active and 'Waiting' in message and sum('Waiting' in e['status'] for e in case['events']) in (1,10):
            try:
                body,_=transport.request(active['url'],attempts=1,timeout=10,max_body=65536)
                (folder/('job-'+str(len(case['events']))+'.xml')).write_bytes(body)
            except Exception as exc:case['document_error']=str(exc)
        (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    for asynchronous in (False,True):
        key='async' if asynchronous else 'sync'
        started=time.monotonic()
        try:
            table=services.fetch('NED',sql,folder/(key+'.vot'),row_limit=5,byte_limit=1048576,
                                 status=status,job_state=state,asynchronous_query=asynchronous)
            case[key]=dict(rows=len(table),seconds=round(time.monotonic()-started,3))
        except Exception as exc:
            case[key]=dict(error=str(exc),type=type(exc).__name__,seconds=round(time.monotonic()-started,3))
        print(radius,key,case[key],flush=True)
        (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print('NED_ASYNC_DIAGNOSTIC',OUT,flush=True)
