"""Retried TAP HTTP requests and bounded NED UWS jobs, without Blender."""
if __package__:
    from .worker_bootstrap import wait_for_start
else:
    from worker_bootstrap import wait_for_start
import http.client
import json
from pathlib import Path
import ssl
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from contextvars import ContextVar

MAX_BODY = 8*1024*1024
ATTEMPTS = 3
REQUEST_TIMEOUT = 60
EXECUTION_SECONDS = 600
JOB_SECONDS = 720
NED_ASYNC = 'https://ned.ipac.caltech.edu/tap/async'
_wait_retries = ContextVar('frelled_catalogue_wait_retries', default=10)


@contextmanager
def waiting_limit(value):
    value = int(value)
    if not 1 <= value <= 1000:
        raise ValueError('Catalogue retries must be between 1 and 1000.')
    token = _wait_retries.set(value)
    try: yield
    finally: _wait_retries.reset(token)


def wait_retries():
    return _wait_retries.get()


def transient(exc):
    if isinstance(exc,HTTPError):
        return exc.code in (408,429,500,502,503,504)
    if isinstance(exc,URLError): return transient(exc.reason)
    if isinstance(exc,ssl.SSLCertVerificationError): return False
    if isinstance(exc,ssl.SSLEOFError): return True
    if isinstance(exc,ssl.SSLError):
        return getattr(exc,'reason','') in ('UNEXPECTED_EOF_WHILE_READING','SSLV3_ALERT_INTERNAL_ERROR')
    return isinstance(exc,(TimeoutError,ConnectionError,http.client.IncompleteRead,
                          http.client.RemoteDisconnected))


def describe(exc):
    if isinstance(exc,HTTPError): return f'HTTP {exc.code}'
    if isinstance(exc,URLError): return describe(exc.reason)
    if isinstance(exc,TimeoutError): return 'connection timed out'
    if isinstance(exc,(ssl.SSLEOFError,http.client.IncompleteRead,http.client.RemoteDisconnected)):
        return 'connection ended before the response was complete'
    if isinstance(exc,ConnectionError): return 'connection interrupted'
    return str(exc)


def request(url, data=None, method=None, timeout=REQUEST_TIMEOUT, attempts=ATTEMPTS,
            status=None, max_body=MAX_BODY, read_body=True):
    for attempt in range(1,attempts+1):
        try:
            req=Request(url,data=data,method=method,headers={
                'User-Agent':'FRELLED/6','Content-Type':'application/x-www-form-urlencoded'})
            with urlopen(req,timeout=timeout) as response:
                if not read_body: return b'',response.geturl()
                body=response.read(max_body+1)
                length=response.headers.get('Content-Length')
                if length and len(body)<=max_body and int(length)!=len(body):
                    raise http.client.IncompleteRead(body)
                if len(body)>max_body: raise ValueError('TAP response exceeded its size limit.')
                return body,response.geturl()
        except Exception as exc:
            if not transient(exc): raise
            if attempt==attempts:
                raise ValueError(f'Catalogue {describe(exc)} after {attempts} attempt(s). Run the query again.') from exc
            if status: status(f'Connection interrupted ({describe(exc)}). Retrying request {attempt+1}/{attempts}...')
            time.sleep(attempt)


def valid_job(url):
    parsed=urlparse(url)
    base=urlparse(NED_ASYNC)
    return (parsed.scheme==base.scheme and parsed.netloc==base.netloc and
            parsed.path.startswith(base.path+'/') and len(parsed.path[len(base.path)+1:].strip('/'))>0
            and not parsed.query and not parsed.fragment)


def delete_job(url):
    if not valid_job(url): raise ValueError('Invalid NED TAP job URL.')
    # NED permits the UWS POST deletion form. Its gateway rejects HTTP DELETE.
    # Deletion redirects to the full job list, whose body need not be downloaded.
    request(url,data=b'ACTION=DELETE',timeout=10,attempts=1,read_body=False)


def async_ned(parameters,status=None,job_state=None):
    values=dict(parameters,PHASE='RUN',EXECUTIONDURATION=EXECUTION_SECONDS)
    job_url=None
    try:
        if status: status('Submitting NED catalogue page as an asynchronous query...')
        body,location=request(NED_ASYNC,data=urlencode(values).encode(),status=status,max_body=65536)
        location=location.rstrip('/')
        if valid_job(location): job_url=location
        else:
            root=ET.fromstring(body)
            identifier=next((node.text for node in root.iter() if node.tag.split('}')[-1]=='jobId'),None)
            if not identifier or '/' in identifier: raise ValueError('NED did not return a TAP job identifier.')
            job_url=NED_ASYNC+'/'+identifier
        if not valid_job(job_url): raise ValueError('NED returned an invalid TAP job URL.')
        if job_state: job_state(job_url)
        deadline=time.monotonic()+JOB_SECONDS
        waits=0
        while True:
            if time.monotonic()>deadline: raise ValueError('NED asynchronous catalogue page exceeded its time limit.')
            phase_body,_=request(job_url+'/phase',status=status,max_body=65536)
            phase=phase_body.decode('utf-8').strip().upper()
            if phase=='COMPLETED':
                if status: status('Downloading completed NED catalogue page...')
                return request(job_url+'/results/result',status=status)[0]
            if phase in ('ERROR','ABORT','ABORTED'):
                raise ValueError(f'NED asynchronous catalogue page ended with status {phase}. Run the query again or narrow the field.')
            if phase not in ('PENDING','QUEUED','EXECUTING','HELD','SUSPENDED'):
                raise ValueError('NED returned an unknown TAP job status.')
            waits+=1
            if status: status(f'NED catalogue page {phase.lower()}. Waiting for the service ({waits}/{wait_retries()})...')
            if waits>=wait_retries():
                raise ValueError(f'NED query did not finish after {waits} service checks. Adjust "Maximum retries" in "Survey mirrors" or try again later.')
            time.sleep(2)
    finally:
        if job_url:
            try: delete_job(job_url)
            except Exception as exc: print('FRELLED TAP cleanup:',describe(exc))
            else:
                if job_state: job_state(None)


if __name__=='__main__':
    if '--contained' in sys.argv and not wait_for_start(): sys.exit(2)
    if '--cleanup' in sys.argv:
        path=Path(sys.argv[sys.argv.index('--cleanup')+1])
        job=json.loads(path.read_text(encoding='utf-8'))
        delete_job(job['url'])
        path.unlink(missing_ok=True)
