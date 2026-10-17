from pathlib import Path
p=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer\catalogue_services.py')
t=p.read_text(encoding='utf-8')
t=t.replace("from urllib.parse import urlencode, urlparse","from urllib.parse import urlencode, urlparse, urljoin\nfrom urllib.error import HTTPError\nfrom urllib.request import Request, HTTPRedirectHandler, build_opener")
start=t.index('def cleanup(url, provider):')
end=t.index('\n\ndef asynchronous(',start)
t=t[:start]+'''def uws_mutation(url,data=None,method=None,timeout=60):
    """Return the UWS redirect itself. Never resubmit after a redirect failure."""
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl): return None
    request=Request(url,data=data,method=method,headers={
        'User-Agent':'FRELLED/6','Content-Type':'application/x-www-form-urlencoded'})
    try:
        with build_opener(NoRedirect()).open(request,timeout=timeout) as response:
            body=response.read(65537)
            if len(body)>65536: raise ValueError('TAP job response exceeded its size allowance.')
            return body,response.geturl()
    except HTTPError as exc:
        if exc.code in (301,302,303) and exc.headers.get('Location'):
            return b'',urljoin(url,exc.headers['Location'])
        raise


def cleanup(url, provider):
    if not valid_job(url,provider): raise ValueError('Invalid TAP job URL.')
    if provider=='NED': return query_transport.delete_job(url)
    try: uws_mutation(url,method='DELETE',timeout=10)
    except Exception:
        if provider=='GAIA':
            identifier=urlparse(url).path.rsplit('/',1)[-1]
            body,_=uws_mutation(service(provider)['base']+'/deletejobs',
                               data=urlencode(dict(JOB_IDS=identifier)).encode(),timeout=10)
        else:
            body,_=uws_mutation(url,data=b'ACTION=DELETE',timeout=10)
        if b'QUERY_STATUS' in body and b'ERROR' in body:
            raise ValueError('Service refused TAP job deletion.')
''' + t[end:]
t=t.replace("body,location=query_transport.request(base+'/async',","body,location=uws_mutation(base+'/async',")
t=t.replace("            status=status,max_body=65536)\n        location=location.rstrip('/')","            timeout=query_transport.REQUEST_TIMEOUT)\n        location=location.rstrip('/')")
t=t.replace("query_transport.request(job+'/phase',data=b'PHASE=RUN',status=status,max_body=65536)","uws_mutation(job+'/phase',data=b'PHASE=RUN')")
p.write_text(t,encoding='utf-8')
print('UWS redirect lifecycle corrected.')

