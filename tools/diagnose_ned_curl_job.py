"""Independent verified-curl NED UWS control, with bounded polling and cleanup."""
import importlib.util
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode,urljoin,urlparse
from urllib.request import urlopen,Request

REPO=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('work_paths',REPO/'FRELLED 6/viewer/work_paths.py')
paths=importlib.util.module_from_spec(spec);spec.loader.exec_module(paths)
os.environ['FRELLED_WORK_DIR']=str(REPO.parent/'Beta Release Testing/OS1')
OUT=paths.job('ned-curl')
assert len(str(OUT/'submit-headers.txt'))<240
curl=Path(os.environ['SystemRoot'])/'System32/curl.exe'
base='https://ned.ipac.caltech.edu/tap/async'
values=dict(query="SELECT TOP 1 ra,dec FROM objdir WHERE CONTAINS(POINT('J2000',ra,dec),CIRCLE('J2000',66.76957,26.10453,0.01))=1",
            LANG='ADQL',PHASE='RUN',REQUEST='doQuery',EXECUTIONDURATION=100,FORMAT='text',MAXREC=2)
report=dict(parameters=values,polls=[])
parser=argparse.ArgumentParser()
parser.add_argument('--seconds',type=int,default=90)
parser.add_argument('--explicit-run',action='store_true')
args=parser.parse_args()
assert 1<=args.seconds<=720
report.update(seconds=args.seconds,explicit_run=args.explicit_run)
job=None
try:
    result=subprocess.run([str(curl),'--max-time','20','--silent','--show-error','--dump-header',str(OUT/'submit-headers.txt'),
        '--output',str(OUT/'submit-body.txt'),'--data',urlencode(values),base],capture_output=True,text=True,timeout=25)
    report['submission']=dict(exit=result.returncode,stderr=result.stderr)
    headers=(OUT/'submit-headers.txt').read_text()
    location=next((line.split(':',1)[1].strip() for line in headers.splitlines() if line.lower().startswith('location:')),None)
    if not location:raise ValueError('No job redirect returned: '+headers)
    job=urljoin(base,location).rstrip('/')
    parsed=urlparse(job)
    assert parsed.scheme=='https' and parsed.hostname=='ned.ipac.caltech.edu' and parsed.path.startswith('/tap/async/')
    report['job']=job
    (OUT/'active-job.json').write_text(json.dumps(dict(url=job)))
    started=time.monotonic()
    targets=sorted({0,2,5,10,20,*range(30,args.seconds+1,30),args.seconds})
    for target in (value for value in targets if value<=args.seconds):
        delay=target-(time.monotonic()-started)
        if delay>0:time.sleep(delay)
        with urlopen(Request(job+'/phase',headers={'Cache-Control':'no-cache'}),timeout=10) as response:
            phase=response.read(1024).decode().strip()
            item=dict(seconds=round(time.monotonic()-started,3),phase=phase,headers=dict(response.headers.items()))
        report['polls'].append(item)
        print('CURL_CONTROL',item['seconds'],phase,flush=True)
        if target==20 and phase=='QUEUED' and args.explicit_run:
            result=subprocess.run([str(curl),'--max-time','15','--silent','--show-error',
                '--dump-header',str(OUT/'run-headers.txt'),'--output',str(OUT/'run-body.txt'),
                '--data','PHASE=RUN',job+'/phase'],capture_output=True,text=True,timeout=20)
            report['explicit_run_result']=dict(exit=result.returncode,stderr=result.stderr)
        with urlopen(Request(job,headers={'Cache-Control':'no-cache'}),timeout=10) as response:
            (OUT/('job-'+str(target)+'.xml')).write_bytes(response.read(65536))
        (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        if phase=='COMPLETED':
            with urlopen(job+'/results/result',timeout=10) as response:(OUT/'result.txt').write_bytes(response.read(1048576))
            break
        if phase in ('ERROR','ABORT','ABORTED'):break
finally:
    if job:
        result=subprocess.run([str(curl),'--max-time','15','--silent','--show-error','--dump-header',str(OUT/'delete-headers.txt'),
            '--output',str(OUT/'delete-body.txt'),'--data','ACTION=DELETE',job],capture_output=True,text=True,timeout=20)
        report['deletion']=dict(exit=result.returncode,stderr=result.stderr)
        try:
            with urlopen(job+'/phase',timeout=10) as response:report['after_delete']=response.read(1024).decode()
        except Exception as exc:
            report['after_delete']=str(exc)
            if getattr(exc,'code',None) in (404,410):(OUT/'active-job.json').unlink(missing_ok=True)
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('NED_CURL_DIAGNOSTIC',OUT,flush=True)
