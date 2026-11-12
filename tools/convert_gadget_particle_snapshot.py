"""Make FRELLED tables from GadgetDiskGalaxy, with optional random sampling.

Requires numpy, astropy and h5py. Source numbers are retained in snapshot units.
No spatial cut, centring, mass reweighting or smoothing-length adjustment is made.
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
import types

import h5py
import numpy as np
from astropy.io import fits


COMPONENTS = {0: 'gas', 1: 'dark_matter', 2: 'collisionless_type2', 4: 'stars'}


def convert(source, destination, limit=None, seed=20261026):
    if limit is not None and limit < 1:
        raise ValueError('The particle limit must be positive.')
    # Supply relative-import context without executing viewer/__init__.py, which
    # requires Blender. A private name also preserves an active Blender viewer.
    package_name = '_frelled_snapshot_reader'
    if package_name not in sys.modules:
        package = types.ModuleType(package_name)
        package.__path__ = [str(Path(__file__).resolve().parents[1] / 'FRELLED 6/viewer')]
        sys.modules[package_name] = package
    reader = importlib.import_module(package_name + '.particle_io')
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    if destination.exists():
        raise FileExistsError(f'Refusing to overwrite an existing output folder: {destination}')
    with source.open('rb') as stream:
        source_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
    report = {
        'source': str(source), 'source_bytes': source.stat().st_size,
        'source_sha256': source_hash,
        'seed': seed, 'limit_per_component': limit,
        'sampling': ('All particles retained.' if limit is None else
                     'Uniform without replacement within each particle type. SeedSequence([seed, type]).'),
        'transformations': 'None. Original numbers and particle masses retained (FITS float32).',
        'components': [],
    }
    with h5py.File(source, 'r') as snapshot:
        header = snapshot['Header'].attrs
        if int(header['NumFilesPerSnapshot']) != 1:
            raise ValueError('This converter requires a complete, single-file snapshot.')
        report['header'] = {k: v.tolist() if hasattr(v, 'tolist') else v
                            for k, v in header.items()}
        destination.mkdir(parents=True)
        for particle_type, name in COMPONENTS.items():
            key = f'PartType{particle_type}'
            if key not in snapshot:
                continue
            group = snapshot[key]
            total = len(group['Coordinates'])
            count = total if limit is None else min(total, limit)
            if not count:
                continue
            rng = np.random.default_rng(np.random.SeedSequence([seed, particle_type]))
            indices = np.sort(rng.choice(total, count, replace=False)) if count < total else np.arange(total)
            assert len(np.unique(indices)) == count
            # Sequential field reads avoid very slow million-row HDF5 fancy indexing.
            coordinates = group['Coordinates'][:][indices]
            velocities = group['Velocities'][:][indices]
            columns = {axis: coordinates[:, i] for i, axis in enumerate(('X', 'Y', 'Z'))}
            columns.update({axis: velocities[:, i] for i, axis in enumerate(('VX', 'VY', 'VZ'))})
            if particle_type == 0:
                columns['SmoothingLength'] = group['SmoothingLength'][:][indices]
                columns['Density'] = group['Density'][:][indices]
            if 'Masses' in group:
                columns['Mass'] = group['Masses'][:][indices]
            else:
                mass = float(header['MassTable'][particle_type])
                if mass <= 0:
                    raise ValueError(f'{key} has neither particle masses nor a positive constant mass.')
                columns['Mass'] = np.full(count, mass, dtype='f4')
            columns = {label: np.asarray(values, dtype='f4') for label, values in columns.items()}
            for label, values in columns.items():
                if not np.isfinite(values).all():
                    raise ValueError(f'{key}/{label} contains non-finite values.')
                if label in ('SmoothingLength', 'Density', 'Mass') and (values < 0).any():
                    raise ValueError(f'{key}/{label} contains negative values.')
            table = fits.BinTableHDU.from_columns([
                fits.Column(name=label, format='E', array=values) for label, values in columns.items()
            ], name='PARTICLES')
            table.header['NPART'] = count
            table.header['PTYPE'] = particle_type
            table.header['NSOURCE'] = total
            table.header['RNGSEED'] = seed
            table.header['AEXP'] = float(header['Time'])
            table.header['REDSHIFT'] = float(header['Redshift'])
            table.header['HUBBLE'] = float(header['HubbleParam'])
            table.header['BOXSIZE'] = float(header['BoxSize'])
            table.header['LUNITS'] = 'comoving kpc / little-h'
            table.header['MUNITS'] = '1e10 solar masses / little-h'
            table.header['VUNITS'] = 'multiply by sqrt(a) for peculiar km/s'
            table.header['DUNITS'] = 'code_mass / code_length^3 (comoving)'
            table.header.add_history('Raw GadgetDiskGalaxy values. No centring or spatial cut.')
            table.header.add_history('All particles retained.' if count == total else
                                     'Uniform sampling without replacement. Masses are not reweighted.')
            if particle_type == 0:
                table.header['HSMLCONV'] = 'GADGET kernel support radius h, not 2h'
            path = destination / f'{name}_200.fits'
            fits.HDUList([fits.PrimaryHDU(), table]).writeto(path, checksum=True)
            # Read every output value using the actual maintained FRELLED reader.
            data, names, metadata = reader.read_table(path)
            assert names == list(columns) and metadata == count
            assert data.shape == (count, len(columns))
            for i, label in enumerate(names):
                assert np.array_equal(data[:, i], columns[label]), label
            loaded = reader.Source(path)
            assert loaded.start == loaded.end == 200
            assert loaded.frame(200).shape == data.shape
            with fits.open(path, checksum=True) as reopened:
                reopened.verify('exception')
                assert all(hdu.verify_checksum() == 1 and hdu.verify_datasum() == 1
                           for hdu in reopened)
            entry = {
                'file': path.name, 'type': particle_type, 'original_count': total,
                'output_count': count, 'bytes': path.stat().st_size,
                'sample_indices_sha256': hashlib.sha256(indices.astype('<i8').tobytes()).hexdigest(),
                'ranges': {label: [float(values.min()), float(values.max())]
                           for label, values in columns.items()},
                'validation': 'FRELLED reader, exact value comparison, Source frame/count, FITS checksums passed',
            }
            report['components'].append(entry)
            print(f'{path.name}: {count:,}/{total:,} particles, {path.stat().st_size / 1e6:.2f} MB. Verified.', flush=True)
        report['omitted_types'] = [int(key[8:]) for key in snapshot
                                   if key.startswith('PartType') and int(key[8:]) not in COMPONENTS]
    (destination / 'conversion_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    sampling_note = ('All particles retained in each component.\n' if limit is None else
                     f'Sampling: up to {limit:,} particles per type, uniformly without replacement,\n'
                     f'with seed {seed}. Smaller components retain every particle.\n')
    (destination / 'README.txt').write_text(
        'FRELLED GADGET particle tables\n\n'
        'Add each FITS file as a separate Particle display component using Animation = Single.\n'
        'Each file contains one static frame (200). NPART supplies its particle count.\n'
        'Gas columns: X Y Z VX VY VZ SmoothingLength Density Mass.\n'
        'Other columns: X Y Z VX VY VZ Mass. No invented density or smoothing length.\n'
        'For gas, choose SPH, then Size column = SmoothingLength and Size multiplier = 1.\n'
        'SmoothingLength is selected automatically for the size, with multiplier 1.\n'
        'GADGET h is the outer kernel support radius. Do not multiply it by 2.\n'
        'Use N-body and Custom size for stars, dark matter and collisionless_type2.\n'
        'Vectors use VX VY VZ from columns 4-6. Choose a suitable visual vector scale.\n\n'
        + sampling_note +
        'No spatial cut, centring, smoothing-length recalculation or mass reweighting.\n'
        'These are display tables. Sampled outputs do not compensate for missing mass.\n'
        'All files share the original coordinate frame and use compact float32 columns.\n'
        'Type 1 is dark matter. Type 2 is kept separately because this snapshot does not\n'
        'describe its role (possibly lower-resolution boundary dark matter in this zoom).\n'
        'Type 4 is stars. Type 5 (black holes) is omitted.\n\n'
        'Snapshot units, using the supplied load.py and standard GADGET conventions:\n'
        'Coordinates and SmoothingLength: comoving kpc / little-h.\n'
        'Mass: 1e10 solar masses / little-h. Density: code_mass / code_length^3.\n'
        'Physical positions/radii in kpc = stored value * a / little-h.\n'
        'Physical peculiar velocities in km/s = stored velocity * sqrt(a).\n'
        'Physical density in solar masses/kpc^3 = stored density * 1e10 * little-h^2 / a^3.\n'
        f'a = {report["header"]["Time"]}, little-h = {report["header"]["HubbleParam"]}.\n'
        'FRELLED treats these numerical positions/radii as input pixels and does not\n'
        'apply cosmological conversions. Use spectral stretch = 1 without a FITS cube.\n\n'
        'Every saved column was checked against the selected original values through\n'
        'FRELLED particle_io.read_table. File checksums and static-frame loading passed.\n'
        'No Blender viewport or appearance verification was performed.\n'
        'See conversion_report.json for counts, ranges, provenance and sampling details.\n',
        encoding='utf-8',
    )
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path, help='A new output directory, never overwritten.')
    parser.add_argument('--limit', type=int, default=None,
                        help='Optional maximum per component. Omit to retain all particles.')
    parser.add_argument('--seed', type=int, default=20261026)
    args = parser.parse_args()
    convert(args.source, args.destination, args.limit, args.seed)
