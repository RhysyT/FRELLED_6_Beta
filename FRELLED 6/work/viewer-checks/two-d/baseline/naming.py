"""Readable, Windows-safe names shared by cache jobs and saved viewers."""
from pathlib import Path
import re


def source_name(source):
    name = Path(source).name
    for suffix in ('.gz', '.fits', '.fit', '.fts'):
        if name.lower().endswith(suffix):
            name = name[:-len(suffix)]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).strip(' .')[:70]
    if not name:
        name = 'cube'
    if name.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL', *('COM%d' % n for n in range(1, 10)), *('LPT%d' % n for n in range(1, 10))}:
        name = '_' + name
    return name


def cache_name(source, operation, token):
    return f'{source_name(source)}__{operation}__{token}'


def blend_name(source):
    return f'FRELLED_v6.0.0_{source_name(source)}.blend'
