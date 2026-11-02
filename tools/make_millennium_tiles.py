"""Build translated, density-preserving 2x/4x copies of a scalar Millennium table.

Uses bounded chunks and memory-mapped output. Never overwrites existing files.
The copies repeat the same structures and are intended for display stress tests.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from astropy.io import fits


CHUNK = 250_000
SHIFTS = ((0, 0, 0), (500, 0, 0), (0, 500, 0), (500, 500, 0))


def build(source_path):
    outputs = [source_path.with_name(f'{source_path.stem}_tiled_{factor}x.fits')
               for factor in (2, 4)]
    if any(path.exists() for path in outputs):
        raise FileExistsError('A tiled output already exists. No files were changed.')
    results = []
    with fits.open(source_path, memmap=True) as original:
        table = next(h for h in original if isinstance(h, fits.BinTableHDU))
        assert table.columns.names == ['x', 'y', 'z', 'MagB']
        assert all(column.format == 'D' and column.bscale is None and column.bzero is None
                   for column in table.columns)
        assert table.header['PCOUNT'] == 0 and len(table.data) > 0
        rows = table.data
        count = len(rows)
        low, high = np.full(4, np.inf), np.full(4, -np.inf)
        for start in range(0, count, CHUNK):
            block = np.column_stack([rows[name][start:start + CHUNK] for name in table.columns.names])
            assert np.isfinite(block).all()
            low, high = np.minimum(low, block.min(axis=0)), np.maximum(high, block.max(axis=0))
        assert (low[:3] >= 0).all() and (high[:3] <= 500).all(), (low, high)

        for factor, output in zip((2, 4), outputs):
            header = table.header.copy()
            for key in ('CHECKSUM', 'DATASUM'):
                header.remove(key, ignore_missing=True)
            header['NAXIS2'] = count * factor
            header['EXTNAME'] = 'PARTICLES'
            header.add_history(f'Translated {factor}x copy of {source_path.name} for display tests.')
            header.add_history('Same structures repeat. Magnitudes unchanged. Shifts in input units:')
            for shift in SHIFTS[:factor]:
                header.add_history(str(shift))
            # Write FITS-aligned headers and reserve the complete row area, then
            # fill it directly instead of allocating a second full table in RAM.
            with output.open('xb') as stream:
                stream.write(fits.PrimaryHDU().header.tostring().encode('ascii'))
                stream.write(header.tostring().encode('ascii'))
                offset = stream.tell()
                size = count * factor * rows.dtype.itemsize
                stream.truncate(offset + ((size + 2879) // 2880) * 2880)
            destination = np.memmap(output, mode='r+', dtype=rows.dtype,
                                    offset=offset, shape=(count * factor,))
            for tile, shift in enumerate(SHIFTS[:factor]):
                for start in range(0, count, CHUNK):
                    stop = min(start + CHUNK, count)
                    block = destination[tile * count + start:tile * count + stop]
                    block[:] = rows[start:stop]
                    for name, delta in zip(('x', 'y', 'z'), shift):
                        if delta:
                            block[name] += delta
                print(f'{output.name}: filled tile {tile + 1}/{factor}', flush=True)
            destination.flush()
            del block, destination
            with fits.open(output, memmap=True) as check:
                check.verify('exception')
                assert len(check) == 2 and len(check[1].data) == count * factor
                assert check[1].columns.names == table.columns.names
                for tile, shift in enumerate(SHIFTS[:factor]):
                    for start in range(0, count, CHUNK):
                        stop = min(start + CHUNK, count)
                        block = check[1].data[tile * count + start:tile * count + stop]
                        for name, delta in zip(table.columns.names, (*shift, 0)):
                            assert np.array_equal(block[name], rows[name][start:stop] + delta)
                del block
            result = dict(file=str(output), particles=count * factor, bytes=output.stat().st_size,
                          tile_shifts=SHIFTS[:factor], source_minimum=low.tolist(),
                          source_maximum=high.tolist(), all_rows_verified=True)
            results.append(result)
            print(json.dumps(result), flush=True)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    results = build(args.source.resolve())
    args.report.write_text(json.dumps(results, indent=2), encoding='utf-8')
