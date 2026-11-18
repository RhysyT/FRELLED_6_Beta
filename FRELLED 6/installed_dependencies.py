"""Private-process installed dependency check. Never imports the Blender viewer."""
import importlib
import importlib.metadata as metadata
import json
from pathlib import Path
import sys


def check(lock):
    pins=json.loads(Path(lock).read_text(encoding='utf-8'))
    if not isinstance(pins,dict) or not pins:
        raise ValueError('The installed dependency list is missing or invalid')
    for name,version in pins.items():
        try:
            actual=metadata.version(name)
        except metadata.PackageNotFoundError:
            raise ValueError('Required package is missing: '+name) from None
        if not actual:
            raise ValueError('Required package metadata is missing or invalid: '+name)
        if actual!=version:
            raise ValueError('Required package '+name+' has version '+actual+' (expected '+version+')')
    for name in ('astropy.io.fits','astropy_healpix','scipy','skimage','matplotlib','PIL'):
        importlib.import_module(name)
    return dict(passed=True,packages=len(pins))


if __name__=='__main__':
    try:
        print(json.dumps(check(sys.argv[1])))
    except Exception as exc:
        print(json.dumps(dict(passed=False,error=str(exc))))
        raise SystemExit(1)
