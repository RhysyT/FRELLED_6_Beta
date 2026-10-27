# Converting HDF5 particles for FRELLED

Use this guide to inspect a simulation snapshot and make a compact FITS particle
table. HDF5 provides arrays and folders (called groups). The simulation's own
documentation tells you what those arrays mean. FRELLED reads the resulting table.

You need `h5py`, NumPy and Astropy. They are available in this development Blender's
Python. Neither `yt` nor `swiftsimio` is needed for these examples.

## 1. Run a Python script

Save the examples below as `.py` files using a plain-text editor. Run them with
Blender's bundled Python, which has the required modules. In PowerShell:

```powershell
$python = 'C:\path\to\blender-5.2.1-windows-x64\5.2\python\bin\python.exe'
& $python 'C:\path\to\inspect_particles.py'
```

Replace both paths. In this checkout, Blender is beside `FRELLED-dev`, rather than
inside it. You can use its Python without opening a Blender window.

## 2. Find your arrays

Save this as `inspect_particles.py` and change `SOURCE` to your snapshot:

```python
from pathlib import Path
import h5py

SOURCE = Path(r'C:\path\to\snapshot.hdf5')

with h5py.File(SOURCE, 'r') as snapshot:
    print('Top-level groups:', list(snapshot))
    print('Header:', dict(snapshot['Header'].attrs))
    group = snapshot['PartType0']  # Change this after inspecting the group list.
    for name, array in group.items():
        print(name, array.shape, array.dtype)
    print('Position metadata:', dict(group['Coordinates'].attrs))
```

`'r'` opens the source for reading. `list(snapshot)` lists its top-level names.
`snapshot['PartType0']` selects a group. An array's `.shape` gives its dimensions,
and `.attrs` contains its metadata. For example, `(100000, 3)` means 100,000 rows
with three values per row. `array[:]` reads its values into a NumPy array.

Identify positions, velocities and any scalar properties you want. Check the
group's meaning and units in the simulation documentation. Group names alone are
not a universal particle classification. Inspect other groups by changing
`'PartType0'`. Some names may be aliases for the same group, so do not combine them
as if they were different components.

## 3. Make a particle table

FRELLED expects these columns:

| Columns | Contents |
| --- | --- |
| 1–3 | x, y, z positions |
| 4–6 | Optional vector components, such as vx, vy, vz |
| Later columns | Optional scalar properties for size or colour |

Only positions are required. If you want vectors, keep their three components
immediately after positions. Each column must contain one finite number per row.
Split three-component HDF5 arrays into separate columns. All columns must describe
the same particles in the same order. Keep different particle components in
separate files.

Save this as `convert_particles.py`. Change the paths and field names at the top.
The initial settings describe the gas in our GADGET example:

```python
from pathlib import Path
import h5py
import numpy as np
from astropy.io import fits

SOURCE = Path(r'C:\path\to\snapshot_200.hdf5')
OUTPUT = SOURCE.with_name('gas.fits')
GROUP = 'PartType0'
POSITION = 'Coordinates'
VELOCITY = 'Velocities'       # Set to None if unavailable.
RADIUS = 'SmoothingLength'    # Set optional scalar fields to None to omit them.
DENSITY = 'Density'
MASS = 'Masses'
RADIUS_FACTOR = 1.0          # Convert stored smoothing length to outer radius.
LIMIT = None  # Retain all particles. Set a positive integer for a random sample.
SEED = 42

with h5py.File(SOURCE, 'r') as snapshot:
    group = snapshot[GROUP]
    total = len(group[POSITION])
    count = total if LIMIT is None else min(total, LIMIT)
    if count < 1:
        raise ValueError('No particles selected.')
    rng = np.random.default_rng(SEED)
    rows = np.sort(rng.choice(total, count, replace=False))

    # Read each array sequentially, then select the same rows from every array.
    # This simple approach suits modest snapshots that fit into memory.
    xyz = group[POSITION][:][rows]
    values = dict(zip(('X', 'Y', 'Z'), xyz.T))
    if VELOCITY is not None:
        velocity = group[VELOCITY][:][rows]
        values.update(zip(('VX', 'VY', 'VZ'), velocity.T))
    if RADIUS is not None:
        values['Radius'] = group[RADIUS][:][rows] * RADIUS_FACTOR
    if DENSITY is not None:
        values['Density'] = group[DENSITY][:][rows]
    if MASS is not None:
        values['Mass'] = group[MASS][:][rows]

columns = []
for name, array in values.items():
    array = np.asarray(array, dtype='f4')
    if array.shape != (count,) or not np.isfinite(array).all():
        raise ValueError(f'{name}: expected one finite number per particle.')
    if name in ('Radius', 'Density', 'Mass') and (array < 0).any():
        raise ValueError(f'{name}: negative values found.')
    columns.append(fits.Column(name=name, format='E', array=array))

table = fits.BinTableHDU.from_columns(columns, name='PARTICLES')
table.header['NPART'] = count
table.header['RNGSEED'] = SEED
table.header.add_history(f'Source: {SOURCE.name}, group: {GROUP}')
table.header.add_history(f'Outer radius = stored length * {RADIUS_FACTOR}')
fits.HDUList([fits.PrimaryHDU(), table]).writeto(OUTPUT, checksum=True)
with fits.open(OUTPUT, checksum=True) as saved:
    assert len(saved[1].data) == count
    assert saved[1].columns.names == list(values)
    for name in values:
        np.testing.assert_array_equal(saved[1].data[name],
                                      np.asarray(values[name], dtype='f4'))
print(f'Wrote and checked {count:,} particles: {OUTPUT}')
```

Run it with `& $python 'C:\path\to\convert_particles.py'`. It refuses to overwrite
an existing output. Choose a new filename for another conversion. The FITS file
uses four-byte numbers to keep it small. For higher precision, use `dtype='f8'`
and FITS `format='D'` consistently instead.

For stars or dark matter, set `RADIUS` and `DENSITY` to `None`, select their group,
and choose another output filename. If masses are absent, omit `MASS` too or obtain
the constant mass from the documented header. Do not invent an SPH radius for a
collisionless component. Our GADGET type-1 mass is available as
`snapshot['Header'].attrs['MassTable'][1]`.

An optional limit gives a reproducible random sample without duplicate particles.
It does not recompute smoothing lengths or compensate masses for missing particles.
FRELLED imposes no particle-count ceiling. Small display sizes reduce overlap and
can substantially improve viewport performance.

## 4. Check the length convention and load the result

FRELLED uses the numerical coordinates as input pixels. Positions and outer radii
must use the same length unit. The example retains source units, except for the
explicit `RADIUS_FACTOR`. FRELLED does not apply FITS column units or cosmological
conversions automatically. If you rescale positions, rescale radii by the same
factor. Apply the same position transformation to every component.

"SPH" uses the **outer support radius**, where the kernel reaches zero. GADGET's
stored h already uses that convention. Other simulations may require 2h or a
different factor. Confirm this before setting `RADIUS_FACTOR`.

In "Particle display", add the file with "Animation" set to "Single". `NPART`
supplies its particle count. Choose "SPH", explicitly select "Radius" as
"Size column", and use size multiplier 1. Headers "SmoothingKernel",
"SmoothingLength" and "KernelSize" (case insensitive) select the first matching
column automatically, with multiplier 1. Four-column tables use their fourth
column if no header matches. Other tables default to "Custom" size.
For collisionless particles choose "N-body" and "Custom" size. Use spectral
stretch 1 without a FITS cube. "Vectors" can use columns 4–6 with a suitable visual
scale. This displays velocity directions, rather than evolving particle positions.

## Try the SWIFT example

The [public SWIFT snapshot](https://virgodb.cosma.dur.ac.uk/swift-webstorage/IOExamples/cosmo_volume_example.hdf5)
is about 76 MB. It is a useful small exercise. The copy inspected on 27 October
2026 contains 261,992 gas particles, 262,144 dark-matter particles and 150 black
holes, with no stars. It is at redshift zero. With `LIMIT = None` the conversion
retains all particles in the selected component.

Start with the inspection script, then adapt the conversion example. Gas is
`PartType0` and dark matter is `PartType1`. Positions and velocities have the same
names as in the example, but gas uses `SmoothingLengths` and `Densities` (plural).
Masses are in `Masses` for both components.

There are two useful details to discover in the metadata:

- **Radius:** SWIFT's stored smoothing length differs from its support radius.
  For this file, `snapshot['HydroScheme'].attrs['Kernel gamma']` contains one
  value, approximately **1.936492**. Set `RADIUS_FACTOR` to that value, rather
  than assuming 1 or 2. You can read it with
  `float(np.asarray(snapshot['HydroScheme'].attrs['Kernel gamma']).item())`.
- **Units:** `Units` describes the file's units, and each particle array has
  conversion attributes. Here positions and smoothing lengths use Mpc, velocities
  use km/s, and the scale factor is 1. Keep the raw positions and convert only the
  smoothing length to its support radius for the first display test. To express
  positions and radii in kpc, multiply both by 1000. For other snapshots, inspect
  the physical-CGS conversion attributes rather than applying GADGET's factors.

Group aliases such as `GasParticles` and `DMParticles` refer to the same data as
their `PartType` names. The extra groups are metadata, not additional particles.
This is a cosmological volume with coarse structures. Successful conversion need
not produce a detailed disc galaxy. No halo catalogue is needed for this exercise.

Further reading: [h5py basics](https://docs.h5py.org/en/stable/quick.html),
[SWIFT snapshot conventions](https://swift.strw.leidenuniv.nl/docs/Snapshots/index.html),
[SWIFT example data](https://swiftsimio.readthedocs.io/en/stable/loading_data/index.html).
