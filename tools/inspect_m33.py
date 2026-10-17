"""Read the public M33 baseline without modifying it or importing legacy code."""
import hashlib
import json
from pathlib import Path
import numpy as np
from astropy.io import fits

root = Path(__file__).resolve().parent.parent
path = root / 'FRELLED_v5.0.2_reference' / 'M33.fits'
with fits.open(str(path), mode='readonly', memmap=True) as hdus:
    reports = []
    for hdu in hdus:
        entry = dict(name=hdu.name, header=str(hdu.header))
        if hdu.data is not None:
            data = hdu.data
            values = data[np.isfinite(data)]
            entry.update(shape=list(data.shape), dtype=str(data.dtype),
                         finite=int(values.size), nonfinite=int(data.size-values.size),
                         minimum=float(values.min()), maximum=float(values.max()),
                         percentiles={str(p):float(np.percentile(values, p)) for p in [1, 50, 95, 99, 99.9]},
                         negative=int(np.sum(values < 0)), zeros=int(np.sum(values == 0)))
        reports.append(entry)
report = dict(file=str(path.relative_to(root)), bytes=path.stat().st_size,
              sha256=hashlib.sha256(path.read_bytes()).hexdigest(), hdus=reports,
              role='Public sanity-check dataset identified by Rhys; not a large-cube benchmark.')
(root / 'inventory' / 'M33.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps({k:v for k,v in reports[0].items() if k != 'header'}, indent=2))
