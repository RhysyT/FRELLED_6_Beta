from pathlib import Path
p=Path('FRELLED 6/viewer/catalogue_services.py')
s=p.read_text(encoding='utf-8')
a=s.index('def valid_job(');b=s.index('def uws_mutation(',a)
s=s[:a]+'''def canonical_job(url, provider):
    base=urlparse(service(provider)['base']+'/async'); parsed=urlparse(url)
    hosts={base.hostname}
    if provider=='SIMBAD': hosts.add('simbad.u-strasbg.fr')
    try: port=parsed.port
    except ValueError: return None
    suffix=parsed.path[len(base.path)+1:] if parsed.path.startswith(base.path+'/') else ''
    if (parsed.scheme not in ('https','http') or parsed.hostname not in hosts or
            port not in (None,80 if parsed.scheme=='http' else 443) or
            parsed.username or parsed.password or parsed.query or parsed.fragment or
            not re.fullmatch(r'[A-Za-z0-9_.-]+',suffix)):
        return None
    return base._replace(path=parsed.path).geturl()


def valid_job(url, provider):
    return canonical_job(url,provider)==url


'''+s[b:]
s=s.replace("        parsed=urlparse(location); expected=urlparse(base)\n        if parsed.scheme=='http' and parsed.hostname==expected.hostname:\n            location=parsed._replace(scheme='https').geturl()\n        if valid_job(location,provider): job=location", "        canonical=canonical_job(location,provider)\n        if canonical: job=canonical")
p.write_text(s,encoding='utf-8')
