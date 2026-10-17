"""Analysis-only header overlays and byte-preserving FITS header publication.

No Blender dependency. The UI supplies a scene-scoped provider; workers supply
an immutable snapshot. Astropy is never monkey-patched. Display readers bypass
this module. Only header bytes are held in memory, even for large image cubes.
"""
import builtins
from contextlib import contextmanager
from contextvars import ContextVar
import gzip
import io
import os
from pathlib import Path
import re
import shutil
import tempfile

from astropy.io import fits

provider = None
_snapshot = ContextVar('frelled_header_snapshot', default=None)


@contextmanager
def using(record):
    token = _snapshot.set(record)
    try: yield
    finally: _snapshot.reset(token)


def identity(path):
    path = Path(path).resolve()
    stat = path.stat()
    return [str(path), stat.st_size, stat.st_mtime_ns]


def current(path):
    resolved = str(Path(path).resolve())
    snapshot = _snapshot.get()
    record = (snapshot if snapshot['identity'][0] == resolved else None) if snapshot else (provider(resolved) if provider else None)
    if record and record['identity'] != identity(path):
        raise ValueError('The Analysis FITS file changed on disk. Use "Revert" in "Edit FITS header" before continuing.')
    return record


def token(path):
    record = current(path)
    return record['header'] if record else ''


def original(path):
    """Prefer the analysis cube, but permit repairs before cube preflight works."""
    from .fits_metadata import _cube_metadata
    before = identity(path)
    with fits.open(path, memmap=False, do_not_scale_image_data=True) as hdus:
        try:
            index = _cube_metadata(hdus)['hdu']
        except ValueError:
            index = next((i for i, hdu in enumerate(hdus)
                          if isinstance(hdu, (fits.PrimaryHDU, fits.ImageHDU, fits.CompImageHDU))
                          and hdu.header.get('NAXIS', 0)), 0)
        hdu = hdus[index]
        compressed = isinstance(hdu, fits.CompImageHDU)
        info = hdu.fileinfo()
        result = dict(identity=before, hdu=index, start=info['hdrLoc'], stop=info['datLoc'],
                      header=hdu.header.tostring())
    if compressed:
        # Edit the actual on-disk table header. ZNAXIS/ZNAXISn describe the
        # compressed image; NAXIS/NAXISn describe its binary-table container.
        with fits.open(path, memmap=False, disable_image_compression=True) as hdus:
            hdu = hdus[index]; info = hdu.fileinfo()
            result.update(header=hdu.header.tostring(), start=info['hdrLoc'], stop=info['datLoc'], compressed=True)
    if before != identity(path):
        raise ValueError('FITS file changed while reading its header. Open the editor again.')
    return result


def protected(keyword):
    return bool(re.fullmatch(r'(SIMPLE|XTENSION|BITPIX|NAXIS\d*|NAXES\d*|PCOUNT|GCOUNT|GROUPS|EXTEND|END|BSCALE|BZERO|BLANK|TFIELDS|T(FORM|BCOL)\d+|Z\w+)', keyword.upper()))


def protected_changes(before, after):
    def cards(header):
        return [(c.keyword, c.value) for c in header.cards if protected(c.keyword)]
    a, b = cards(before), cards(after)
    return sorted({k for k, v in a+b if [(x, y) for x, y in a if x == k] != [(x, y) for x, y in b if x == k]})


def value_text(card):
    value = card.value
    if isinstance(value, str):
        return value if card.keyword in ('', 'COMMENT', 'HISTORY') else "'"+value.replace("'", "''")+"'"
    if isinstance(value, bool): return 'T' if value else 'F'
    if isinstance(value, fits.card.Undefined): return ''
    if isinstance(value, complex): return f'({value.real}, {value.imag})'
    return str(value)


def make_card(keyword, value, comment):
    keyword = keyword.strip()
    if keyword.upper() == 'END':
        raise ValueError('END is the automatic header terminator, not an editable keyword.')
    if keyword.upper() in ('', 'COMMENT', 'HISTORY'):
        if comment: raise ValueError('COMMENT, HISTORY and blank cards hold text in "Value", with no separate comment.')
        return fits.Card(keyword.upper(), value)
    text = value.strip()
    if text.startswith("'"):
        if not re.fullmatch(r"'(?:[^']|'')*'", text):
            raise ValueError('Close quoted text with an apostrophe. Use two apostrophes inside a string.')
        parsed = text[1:-1].replace("''", "'")
    elif text in ('T', 'F'):
        parsed = text == 'T'
    elif not text:
        parsed = fits.card.UNDEFINED
    elif re.fullmatch(r'[+-]?\d+', text):
        parsed = int(text)
    elif re.fullmatch(r'[+-]?(?:\d+\.?\d*|\.\d+)(?:[EeDd][+-]?\d+)?', text):
        parsed = float(re.sub('[Dd]', 'E', text))
    elif text.startswith('(') and text.endswith(')'):
        real, imag = text[1:-1].split(',')
        parsed = complex(float(real), float(imag))
    else:
        parsed = value
    card = fits.Card(keyword, parsed, comment)
    card.verify('exception')
    # Force ASCII/length validation now, before the draft is accepted.
    card.image.encode('ascii')
    if fits.Card.fromstring(card.image).comment != card.comment:
        raise ValueError('The comment is too long for this FITS card. Shorten it to avoid truncation.')
    return card


def edited_record(base, header):
    header = header.copy()
    original_header = fits.Header.fromstring(base['header'])
    # A retained checksum would falsely certify the changed header. The data
    # checksum remains valid because publication copies the payload verbatim.
    if header.tostring() != original_header.tostring():
        header.remove('CHECKSUM', ignore_missing=True, remove_all=True)
        header.remove('ZHECKSUM', ignore_missing=True, remove_all=True)
    return dict(base, header=header.tostring())


class HeaderStream(io.RawIOBase):
    """Seekable virtual file replacing one header, retaining every other byte."""
    def __init__(self, path, record):
        super().__init__()
        with builtins.open(path, 'rb') as probe:
            compressed = probe.read(2) == b'\x1f\x8b'
        self.source = gzip.open(path, 'rb') if compressed else builtins.open(path, 'rb')
        self.start, self.stop = record['start'], record['stop']
        self.header = record['header'].encode('ascii')
        self.delta = len(self.header)-(self.stop-self.start)
        self.position = 0
        self.source.seek(0, 2)
        self.size = self.source.tell()+self.delta

    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.position

    def seek(self, offset, whence=0):
        position = offset if whence == 0 else self.position+offset if whence == 1 else self.size+offset
        if position < 0: raise ValueError('Negative seek position.')
        self.position = position
        return position

    def read(self, size=-1):
        end = self.size if size is None or size < 0 else min(self.size, self.position+size)
        parts = []
        while self.position < end:
            p = self.position
            if p < self.start:
                count = min(end, self.start)-p
                self.source.seek(p)
                data = self.source.read(count)
            elif p < self.start+len(self.header):
                count = min(end, self.start+len(self.header))-p
                data = self.header[p-self.start:p-self.start+count]
            else:
                self.source.seek(p-self.delta)
                data = self.source.read(end-p)
            if not data: break
            parts.append(data)
            self.position += len(data)
        return b''.join(parts)

    def readinto(self, buffer):
        data = self.read(len(buffer))
        buffer[:len(data)] = data
        return len(data)

    def close(self):
        self.source.close()
        super().close()


@contextmanager
def open_analysis(path, **kwargs):
    record = current(path)
    if not record:
        with fits.open(path, **kwargs) as hdus: yield hdus
        return
    if kwargs.get('mode', 'readonly') != 'readonly':
        raise ValueError('Analysis header overlays are read-only.')
    kwargs['memmap'] = False
    with HeaderStream(path, record) as stream:
        with fits.open(stream, **kwargs) as hdus: yield hdus


def save(path, destination, record, *, overwrite=False):
    """Atomic publication. No HDU writer can repair intentional structural edits."""
    path, destination = Path(path).resolve(), Path(destination).resolve()
    if record['identity'] != identity(path):
        raise ValueError('The source FITS file changed. Reopen or revert the header first.')
    if destination.exists() and not overwrite:
        raise FileExistsError('The destination exists. Confirm replacement first.')
    if destination.suffix.lower() not in ('.fits', '.fit', '.fts', '.fz', '.gz'):
        raise ValueError('Choose a FITS filename, optionally ending in .gz.')
    fd, temporary = tempfile.mkstemp(prefix='.frelled-header-', dir=destination.parent)
    try:
        with os.fdopen(fd, 'wb') as output:
            with HeaderStream(path, record) as source:
                if destination.suffix.lower() == '.gz':
                    with gzip.GzipFile(fileobj=output, mode='wb', filename='') as compressed:
                        shutil.copyfileobj(source, compressed, 1024*1024)
                else:
                    shutil.copyfileobj(source, output, 1024*1024)
            output.flush()
            os.fsync(output.fileno())
        if record['identity'] != identity(path):
            raise ValueError('The source changed during saving. No output was published.')
        if overwrite:
            os.replace(temporary, destination)
        else:
            os.link(temporary, destination)  # Exclusive even if a file appeared during copying.
    finally:
        Path(temporary).unlink(missing_ok=True)
    return str(destination)
