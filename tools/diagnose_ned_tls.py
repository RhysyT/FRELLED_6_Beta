"""Compare verified NED HTTPS clients without changing trust stores or preferences."""
import importlib.util
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.request import HTTPSHandler, ProxyHandler, build_opener, getproxies

REPO=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('work_paths',REPO/'FRELLED 6/viewer/work_paths.py')
paths=importlib.util.module_from_spec(spec);spec.loader.exec_module(paths)
os.environ['FRELLED_WORK_DIR']=str(REPO.parent/'Beta Release Testing/OS1')
OUT=paths.job('ned-tls')
assert len(str(OUT/'openssl-chain.txt'))<240
URL='https://ned.ipac.caltech.edu/tap/availability'
report=dict(python=sys.version,openssl=ssl.OPENSSL_VERSION,paths=ssl.get_default_verify_paths()._asdict(),
            proxies={key:urlsplit(value).hostname for key,value in getproxies().items()},checks={})
context=ssl.create_default_context()
report['default_trust']=dict(stats=context.cert_store_stats(),sslcom=[c['subject'] for c in context.get_ca_certs()
                                                                  if 'SSL.com' in str(c['subject'])])


def record(name,action):
    started=time.monotonic()
    try: value=dict(ok=True,**action())
    except Exception as exc:
        reason=getattr(exc,'reason',exc)
        value=dict(ok=False,error=str(exc),type=type(reason).__name__,
                   verify_code=getattr(reason,'verify_code',None),verify_message=getattr(reason,'verify_message',None))
    value['seconds']=round(time.monotonic()-started,3)
    report['checks'][name]=value
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(name,json.dumps(value),flush=True)


def urllib(context=None,direct=False):
    handlers=[HTTPSHandler(context=context)]
    if direct:handlers.append(ProxyHandler({}))
    opener=build_opener(*handlers)
    with opener.open(URL,timeout=15) as response:
        return dict(status=response.status,url=response.geturl(),body=response.read(1024).decode(errors='replace'))


record('urllib-default',lambda:urllib())
record('urllib-direct',lambda:urllib(direct=True))
try:
    import certifi
    report['certifi']=dict(path=certifi.where(),version=certifi.__version__)
    record('urllib-certifi',lambda:urllib(ssl.create_default_context(cafile=certifi.where())))
except ImportError:pass
try:
    import requests
    def request():
        response=requests.get(URL,timeout=15)
        return dict(status=response.status_code,url=response.url,body=response.text[:1024])
    record('requests',request)
except ImportError:pass
curl=Path(os.environ['SystemRoot'])/'System32/curl.exe'
if curl.is_file():
    result=subprocess.run([str(curl),'--version'],capture_output=True,text=True)
    report['curl_version']=result.stdout.splitlines()[0]
    def native():
        result=subprocess.run([str(curl),'--max-time','20','--verbose',URL],capture_output=True,text=True,timeout=25)
        (OUT/'curl.txt').write_text(result.stdout+'\n'+result.stderr)
        if result.returncode:raise RuntimeError('Native curl failed. See '+str(OUT/'curl.txt'))
        return dict(exit_code=result.returncode,body=result.stdout[:1024],details='curl.txt')
    record('native-curl',native)
openssl=Path('C:/Program Files/Git/usr/bin/openssl.exe')
if openssl.is_file():
    result=subprocess.run([str(openssl),'s_client','-connect','ned.ipac.caltech.edu:443',
        '-servername','ned.ipac.caltech.edu','-showcerts','-verify_return_error'],input='',capture_output=True,text=True,timeout=25)
    (OUT/'openssl-chain.txt').write_text(result.stdout+'\n'+result.stderr)
    report['openssl_chain_exit']=result.returncode
(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print('NED_TLS_DIAGNOSTIC',OUT,flush=True)
