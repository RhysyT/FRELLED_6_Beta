from pathlib import Path
p=Path('FRELLED 6/viewer/catalogue_services.py');s=p.read_text(encoding='utf-8')
a=s.index('def cleanup(');b=s.index('def asynchronous(',a)
s=s[:a]+'''def cleanup(url, provider):
    if not valid_job(url,provider): raise ValueError('Invalid TAP job URL.')
    try:
        if provider in ('NED','IRSA'):
            uws_mutation(url,data=b'ACTION=DELETE',timeout=10)
        else:
            try: uws_mutation(url,method='DELETE',timeout=10)
            except Exception:
                if provider=='GAIA':
                    key=urlparse(url).path.rsplit('/',1)[-1]
                    body,_=uws_mutation(service(provider)['base']+'/deletejobs',
                        data=urlencode(dict(JOB_IDS=key)).encode(),timeout=10)
                else: body,_=uws_mutation(url,data=b'ACTION=DELETE',timeout=10)
                if b'QUERY_STATUS' in body and b'ERROR' in body:
                    raise ValueError('Service refused TAP job deletion.')
    except Exception:
        # Some gateways delete a job but return an error while generating their
        # redirect response. Confirm its absence before clearing cleanup state.
        try: query_transport.request(url+'/phase',attempts=1,timeout=10,max_body=65536)
        except HTTPError as exc:
            if exc.code in (404,410): return
        raise


'''+s[b:]
s=s.replace("        body,location=uws_mutation(base+'/async',\n            data=urlencode(dict(parameters,PHASE='RUN',EXECUTIONDURATION=600)).encode(),", "        values=parameters if provider=='IRSA' else dict(parameters,PHASE='RUN',EXECUTIONDURATION=600)\n        body,location=uws_mutation(base+'/async',\n            data=urlencode(values).encode(),")
p.write_text(s,encoding='utf-8')
