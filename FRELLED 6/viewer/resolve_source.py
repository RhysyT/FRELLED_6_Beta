"""Bounded external name lookup; no Blender imports or preference/cache writes."""
import json
import math
import sys
from urllib.parse import urlencode
from urllib.request import urlopen, Request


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
    raise ValueError('Source not found in SIMBAD, or no sky coordinates available.')


def resolve(name):
    if not name.strip() or any(ord(ch) < 32 for ch in name) or len(name) > 200:
        raise ValueError('Enter a source name on one line.')
    script = 'format object "FRELLED_RESULT|%15.10COO(d;A;ICRS)|%15.10COO(d;D;ICRS)|%RV(Z)"\nquery id '+name.strip()
    url = 'https://simbad.cds.unistra.fr/simbad/sim-script?'+urlencode({'script':script})
    try:
        with urlopen(Request(url, headers={'User-Agent':'FRELLED/6'}), timeout=15) as response:
            return parse_simbad(response.read(1024*1024).decode('utf-8'))
    except Exception as primary:
        # Sesame can still supply sky coordinates when SIMBAD is unavailable.
        from astropy.coordinates import SkyCoord
        from astropy.utils import data
        data.conf.remote_timeout = 10
        try:
            sky = SkyCoord.from_name(name, cache=False)
            return dict(ra=float(sky.icrs.ra.deg), dec=float(sky.icrs.dec.deg),
                        redshift=None, provider='Sesame', note='SIMBAD spectral lookup unavailable')
        except Exception:
            raise ValueError('Sky coordinates not found or service unavailable. '+str(primary)) from None


if __name__ == '__main__':
    try: result = resolve(sys.argv[1])
    except Exception as exc: result = {'error':str(exc)}
    print(json.dumps(result, allow_nan=False))
