"""Static vector tables. The first six columns are x, y, z, dx, dy, dz."""
import csv
from pathlib import Path

import numpy as np


def read_table(filepath, max_count=0):
    from .safety_policy import preflight
    preflight(filepath, max_count)
    path = Path(filepath)
    if path.suffix.lower() in {'.fits', '.fit', '.fts'}:
        from astropy.io import fits
        with fits.open(path, memmap=False) as hdus:
            table = next((h for h in hdus if isinstance(h, (fits.BinTableHDU, fits.TableHDU))), None)
            if table is None:
                raise ValueError('A vector FITS source must contain a table, rather than an image cube.')
            names = list(table.columns.names)
            if len(names) < 6:
                raise ValueError('Vectors need six columns: x, y, z, dx, dy, dz.')
            columns = [np.asarray(table.data[n]) for n in names[:6]]
            if any(c.ndim != 1 or c.dtype.kind not in 'iuf' for c in columns):
                raise ValueError('The first six vector columns must contain scalar numbers.')
            for name, column in zip(names[:6], columns):
                null = table.columns[name].null
                if null is not None and column.dtype.kind in 'iu' and np.any(column == int(null)):
                    raise ValueError('Vector columns must not contain FITS null values.')
            data = np.column_stack(columns).astype('f8')
    else:
        rows = []
        with path.open(encoding='utf-8-sig') as stream:
            for number, line in enumerate(stream, 1):
                line = line.strip()
                if not line or line.startswith(('#', '!', '//', ';')):
                    continue
                line = line.split('#', 1)[0].strip()
                fields = next(csv.reader([line])) if ',' in line else line.split()
                try:
                    if len(fields) < 6:
                        raise ValueError('too few columns')
                    rows.append([float(v) for v in fields[:6]])
                except ValueError as exc:
                    raise ValueError(f'{path.name}, row {number}: expected x, y, z, dx, dy, dz. Comment headers with #.') from exc
        data = np.asarray(rows, dtype='f8')
    if data.ndim != 2 or data.shape[0] == 0 or data.shape[1] != 6:
        raise ValueError('The vector table contains no data rows.')
    if not np.isfinite(data).all():
        raise ValueError('Vector positions and directions must all be finite numbers.')
    if np.max(np.abs(data)) > np.finfo('f4').max:
        raise ValueError('Vector positions or directions exceed the supported numeric range.')
    return data
