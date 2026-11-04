"""Reader safety checks shared by Blender and its external workers."""
from pathlib import Path
import re


class CountLimit(ValueError):
    def __init__(self, count, limit, path):
        self.count, self.limit, self.path = int(count), int(limit), str(path)
        super().__init__(f'{Path(path).name}: {count:,} particles/vectors exceed the {limit:,} limit.')


def check_count(count, limit, path):
    if limit and count > limit:
        raise CountLimit(count, limit, path)


def table_count(path):
    """Count text rows or read FITS table dimensions without allocating columns."""
    path = Path(path)
    if path.suffix.lower() in {'.fits', '.fit', '.fts'}:
        from astropy.io import fits
        with fits.open(path, memmap=True, do_not_scale_image_data=True) as hdus:
            table = next((h for h in hdus if isinstance(h, (fits.BinTableHDU, fits.TableHDU))), None)
            return int(table.header['NAXIS2']) if table is not None else None
    count = 0
    with path.open(encoding='utf-8-sig') as stream:
        for line in stream:
            line = line.strip()
            if not line or line.startswith(('#', '!', '//', ';')):
                continue
            # Particle text permits one uncommented column heading.
            first = re.split(r'[,\s]+', line)[0]
            try:
                float(first)
            except ValueError:
                if count == 0:
                    continue
            count += 1
    return count


def identity(path):
    path = Path(path).resolve()
    stat = path.stat()
    return [str(path), stat.st_size, stat.st_mtime_ns]


def preflight(path, limit):
    if limit:
        count = table_count(path)
        if count is not None:
            check_count(count, limit, path)
