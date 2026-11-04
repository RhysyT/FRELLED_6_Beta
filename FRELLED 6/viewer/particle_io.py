"""Particle tables, FITS image voxels and frame indexing, without Blender."""
from bisect import bisect_right
import csv
from pathlib import Path
import re

import numpy as np
from .safety_policy import check_count, preflight


def particle_count(value):
    if not re.fullmatch(r'\+?\d+', str(value).strip()) or int(value) <= 0:
        raise ValueError('Particles-per-frame metadata must be a positive integer.')
    return int(value)


def _fields(line):
    return next(csv.reader([line])) if ',' in line else line.split()


def read_table(filepath):
    """Return finite scalar columns, labels and optional particles-per-frame."""
    data, names, metadata, _ = read_source(filepath)
    return data, names, metadata


def read_image(filepath, max_count=0):
    """One point per finite voxel, using the viewer's zero-based pixel centres."""
    from .fits_data import select_cube
    cube, _ = select_cube(filepath)
    if max_count:
        count = sum(int(np.isfinite(cube[z]).sum()) for z in range(cube.shape[0]))
        check_count(count, max_count, filepath)
    indices = np.flatnonzero(np.isfinite(cube).ravel())
    if not len(indices):
        raise ValueError('The FITS cube contains no finite data.')
    _, ny, nx = cube.shape
    data = np.empty((len(indices), 4), dtype='f8')
    data[:, 0] = indices % nx
    data[:, 1] = indices // nx % ny
    data[:, 2] = indices // (nx * ny)
    data[:, 3] = cube.ravel()[indices]
    skipped = cube.size - len(indices)
    warning = f'Omitted {skipped:,} blank or non-finite voxels.' if skipped else ''
    return data, ['X', 'Y', 'Z', 'Data value'], None, dict(image=True, warning=warning)


def read_source(filepath, max_count=0):
    """Read a table, preferring it to an image when a FITS file contains both."""
    path = Path(filepath)
    preflight(path, max_count)
    metadata = None
    if path.suffix.lower() in {'.fits', '.fit', '.fts'}:
        from astropy.io import fits
        with fits.open(path, memmap=False) as hdus:
            table = next((h for h in hdus if isinstance(h, (fits.BinTableHDU, fits.TableHDU))), None)
            if table is None:
                return read_image(path, max_count)
            names = list(table.columns.names)
            try:
                data = np.column_stack([np.asarray(table.data[n], dtype='f8') for n in names])
            except (ValueError, TypeError) as exc:
                raise ValueError('Particle table columns must contain scalar numbers.') from exc
            if any(np.asarray(table.data[n]).ndim != 1 for n in names):
                raise ValueError('Particle table columns must contain scalar numbers.')
            for header in (table.header, hdus[0].header):
                for key in ('NPARTICLES', 'N_PARTICLES', 'NPART', 'NUM_PARTICLES'):
                    if key in header:
                        metadata = particle_count(header[key])
                        break
    else:
        names, rows, comments = None, [], []
        with path.open(encoding='utf-8-sig') as stream:
            for number, line in enumerate(stream, 1):
                line = line.strip()
                if not line:
                    continue
                if line.startswith(('#', '!', '//', ';')):
                    comment = line.lstrip('#!/; ').strip()
                    match = re.search(r'\b(?:N_?PARTICLES|NPART|NUM_PARTICLES)\s*(?:=|:)?\s*(\S+)', comment, re.I)
                    if match:
                        metadata = particle_count(match[1])
                    comments.append(_fields(comment))
                    continue
                fields = _fields(line.split('#', 1)[0].strip())
                try:
                    row = [float(value) for value in fields]
                except ValueError as exc:
                    # An uncommented header is allowed only before any data.
                    if not rows and names is None and len(fields) >= 3 and all(re.search('[a-zA-Z]', v) for v in fields):
                        names = fields
                        continue
                    raise ValueError(f'{path.name}, row {number}: expected numeric columns.') from exc
                if rows and len(row) != len(rows[0]):
                    raise ValueError(f'{path.name}, row {number}: inconsistent column count.')
                rows.append(row)
        if not rows:
            raise ValueError('The particle table contains no data rows.')
        data = np.asarray(rows, dtype='f8')
        if names is None:
            names = next((c for c in reversed(comments) if len(c) == data.shape[1]
                          and all(re.search('[a-zA-Z]', v) for v in c)), None)
        names = names or [f'Column {i+1}' for i in range(data.shape[1])]
    if data.ndim != 2 or data.shape[0] == 0 or data.shape[1] < 3:
        raise ValueError('At least three columns (x, y, z) and one particle are required.')
    if len(names) != data.shape[1]:
        raise ValueError('The header and data have different column counts.')
    if not np.isfinite(data).all():
        raise ValueError('Particle tables must contain finite numbers in every column.')
    if metadata is not None and metadata <= 0:
        raise ValueError('Particles-per-frame metadata must be positive.')
    return data, [str(n).strip() for n in names], metadata, dict(image=False, warning='')


class Source:
    """Single source or a sequence, retaining only the current sequence source."""
    def __init__(self, filepath, sequence=False, count=0, start=0, end=0, max_count=0, approved_paths=None):
        self.path = Path(filepath).resolve()
        self.max_count = max_count
        self.approved_paths = approved_paths or []
        data, self.names, metadata, info = read_source(self.path, self.file_limit(self.path))
        self.image = info['image']
        self.files = None
        self.warning = info['warning']
        self.sequence_warning = ''
        if sequence:
            match = re.fullmatch(r'(.*?)(\d+)', self.path.stem)
            if not match:
                raise ValueError('A file sequence needs a numeric suffix, such as particles_001.txt.')
            prefix = match[1]
            pattern = re.compile(re.escape(prefix) + r'(\d+)' + re.escape(self.path.suffix), re.I)
            self.files = {}
            for path in self.path.parent.iterdir():
                found = pattern.fullmatch(path.name)
                if path.is_file() and found:
                    frame = int(found[1])
                    if frame in self.files:
                        raise ValueError(f'Two sequence files identify frame {frame}.')
                    self.files[frame] = path
            self.frames = sorted(self.files)
            self.start, self.end = self.frames[0], self.frames[-1]
            if self.end > 1048574:
                raise ValueError('Sequence frame numbers exceed Blender\'s timeline limit.')
            if len(self.frames) != self.end - self.start + 1:
                self.sequence_warning = 'Missing sequence frames hold the preceding available frame.'
                self.warning = ' '.join(filter(None, (self.sequence_warning, self.warning)))
            self.cached_frame = int(match[2])
            self.cached_data = data
        else:
            self.data = data
            # An image's spectral planes are spatial coordinates, not time frames.
            self.count = len(data) if self.image else count or metadata or len(data)
            if self.count <= 0 or len(data) % self.count:
                raise ValueError('The row count must be a whole multiple of "Particles".')
            frames = len(data) // self.count
            if frames == 1:
                suffix = re.search(r'_(\d+)$', self.path.stem)
                self.start = self.end = int(suffix[1]) if suffix else 1
            else:
                self.start = start or 1
                self.end = end or (self.start + frames - 1)
            if self.end < self.start or self.end - self.start + 1 > len(data) // self.count:
                raise ValueError('The requested frame range exceeds the frames stored in the file.')
            if self.end > 1048574:
                raise ValueError('The frame range exceeds Blender\'s timeline limit.')

    def file_limit(self, path):
        from .safety_policy import identity
        return 0 if identity(path) in self.approved_paths else self.max_count

    def frame_number(self, frame):
        """Resolve holds/endpoints without reading or rebuilding a frame."""
        frame = min(max(int(frame), self.start), self.end)
        if self.files is not None:
            frame = self.frames[max(0, bisect_right(self.frames, frame)-1)]
        return frame

    def frame(self, frame):
        frame = self.frame_number(frame)
        if self.files is None:
            offset = (frame - self.start) * self.count
            return self.data[offset:offset+self.count]
        if frame != self.cached_frame:
            data, names, _, info = read_source(self.files[frame], self.file_limit(self.files[frame]))
            if names != self.names or info['image'] != self.image:
                raise ValueError(f'{self.files[frame].name}: columns differ from the selected source.')
            self.warning = ' '.join(filter(None, (self.sequence_warning, info['warning'])))
            self.cached_data, self.cached_frame = data, frame
        return self.cached_data
