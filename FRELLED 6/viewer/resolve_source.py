"""Bounded external name lookup; no Blender imports or preference/cache writes."""
import json
import math
import sys
from urllib.parse import urlencode
from urllib.request import urlopen, Request
try:
    from . import simbad_service
except ImportError:
    import simbad_service


class NotFound(ValueError):
    pass


def parse_simbad(text):
    for line in text.splitlines():
        if not line.startswith('FRELLED_RESULT|'): continue
        fields = line.split('|')
        try:
            ra, dec = float(fields[1]), float(fields[2])
            if not (math.isfinite(ra) and math.isfinite(dec) and abs(dec) <= 90): continue
        except (ValueError, IndexError): continue
        try:
            z = float(fields[3])
            if not math.isfinite(z) or z <= -1: z = None
        except (ValueError, IndexError): z = None
        return dict(ra=ra%360, dec=dec, redshift=z, provider='SIMBAD')
    if 'Identifier not found' in text or 'No astronomical object found' in text:
        raise NotFound('Name not found, or no sky coordinates available.')
    raise ValueError('Response has no usable SIMBAD coordinates.')


def resolve(name):
    if not name.strip() or any(ord(ch) < 32 for ch in name) or len(name) > 200:
        raise ValueError('Enter a source name on one line.')
    script = 'format object "FRELLED_RESULT|%15.10COO(d;A;ICRS)|%15.10COO(d;D;ICRS)|%RV(Z)"\nquery id '+name.strip()
    def query(root, timeout):
        url = root+'/simbad/sim-script?'+urlencode({'script':script})
        with urlopen(Request(url, headers={'User-Agent':'FRELLED/6'}), timeout=timeout) as response:
            body = response.read(1024*1024+1)
        if len(body) > 1024*1024: raise ValueError('SIMBAD response exceeded its size limit.')
        return parse_simbad(body.decode('utf-8'))
    try:
        answer, root = simbad_service.race(query)
        answer['provider'] = 'SIMBAD '+simbad_service.label(root)
        return answer
    except simbad_service.Unavailable as primary:
        not_found=all(isinstance(error, NotFound) for _, error in primary.failures)
        # Keep the last-resort sky-only fallback bounded too. Do not claim that
        # a catalogue lacks a spectral value which this path does not extract.
        import re
        from urllib.parse import quote
        sesame = ('https://cds.unistra.fr/cgi-bin/nph-sesame/',
                  'https://vizier.cfa.harvard.edu/viz-bin/nph-sesame/')
        def sky(root, timeout):
            url = sesame[simbad_service.ROOTS.index(root)]+'SNV?'+quote(name.strip())
            with urlopen(Request(url, headers={'User-Agent':'FRELLED/6'}), timeout=timeout) as response:
                body = response.read(1024*1024+1)
            if len(body)>1024*1024: raise ValueError('Sesame response exceeded its size limit.')
            match = re.search(r'^%J\s+([\d.+-]+)\s+([\d.+-]+)', body.decode('utf-8'), re.M)
            if not match: raise NotFound('No position returned.')
            answer = parse_simbad('FRELLED_RESULT|'+match[1]+'|'+match[2]+'|~')
            answer.update(provider='Sesame '+simbad_service.label(root),
                note='SIMBAD name lookup failed ('+str(primary)+'). '
                     'Sesame supplied sky coordinates only. This fallback does not read velocity or redshift.')
            return answer
        try:
            return simbad_service.race(sky)[0]
        except simbad_service.Unavailable as fallback:
            if not_found and all(isinstance(error, NotFound) for _, error in fallback.failures):
                raise ValueError('Name not found in SIMBAD or Sesame, or no sky coordinates available.') from None
            raise ValueError('Name lookup failed. SIMBAD: '+str(primary)+'. Sesame: '+str(fallback)+'.') from None


if __name__ == '__main__':
    try: result = resolve(sys.argv[1])
    except Exception as exc: result = {'error':str(exc)}
    print(json.dumps(result, allow_nan=False))
