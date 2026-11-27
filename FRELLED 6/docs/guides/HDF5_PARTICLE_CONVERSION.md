# Converting HDF5 particles for FRELLED
**Note : AI generated but made human-readable by an actual human**

FRELLED supports particle visualisation, but does not directly support the popular HDF5 format. This guide describes how to inspect an HDF5 simulation snapshot and convert it into a FRELLED-readable FITS particle table. 

HDF5 provides arrays and folders (called groups), but unfortunately, these don't adhere to any standard format. The only way to understand what they hell they mean is to find the accompanying documentation for whatever simulation you're working with. Good luck with that !

For conversion into FITS, you'll need the Python modules `h5py`, `NumPy` and `Astropy`. Good news : if you've already installed FRELLED, then you've already got these ! They come provided with the installation into Blender's own internal Python installation.

## 1. Run a Python script

Save the examples below as `.py` files using a plain-text editor. Run them with Blender's bundled Python, which has the required modules. In PowerShell :

```powershell
$python = 'C:\path\to\blender-5.2.1-windows-x64\5.2\python\bin\python.exe'
& $python 'C:\path\to\inspect_particles.py'
```

Replace both paths depending on where you've installed Blender and FRELLED. 

Note that on Linux and Max, the Python binary may be in a different subdirectory. You can always find the Python binary using Blender itself :

1) Open Blender
2) Press Shift+F4 to open its Python console
3) Enter the following :
   
   ```import sys```
   
   ```print(sys.executable)```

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

- `'r'` opens the source for reading. 
- `list(snapshot)` lists its top-level names.
- `snapshot['PartType0']` selects a group.

An array's `.shape` gives its dimensions, and `.attrs` contains its metadata. For example, `(100000, 3)` means 100,000 rows
with three values per row. `array[:]` reads its values into a NumPy array.

Use the script's output to identify positions, velocities and any scalar properties you want. Check the group's meaning and units in the simulation documentation. Remember, group names alone are not a universal particle classification ! Inspect other groups by changing `'PartType0'`. Some names may be aliases for the same group, so don't treat them as if they were different components.

## 3. Make a particle table

FRELLED expects these columns for reading in particle data :

| Columns | Contents |
| --- | --- |
| 1–3 | x, y, z positions |
| 4–6 | Optional vector components, such as vx, vy, vz |
| Later columns | Optional scalar properties for size or colour |

Only positions are actually required, though more components provide more plotting options. If you want to display vectors, the first six columns must be x, y, z, dx, dy, dz, where the latter indicate directions or velocities. Each column must contain one finite number per row.

The following script will help you convert your simulation data into something FRELLED can interpret. Be sure to split three-component HDF5 arrays into separate columns. All columns must describe the same particles in the same order. Keep different particle components in separate files.

Save the following as `convert_particles.py`. Change the paths and field names at the top.
The initial settings describe the gas in a [GADGET example](https://yt-project.org/doc/cookbook/yt_gadget_analysis.html). This is a nice one to test out : the files aren't large, and it looks great ! The link has some documentation and a direct link to the file, which you can also [get here](https://yt-project.org/data/GadgetDiskGalaxy.tar.gz).

```python
from pathlib import Path
import h5py
import numpy as np
from astropy.io import fits

# Change the path to your download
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

Run this with `& $python 'C:\path\to\convert_particles.py'`. Don't worry, it won't overwrite an existing output (give it a new output filename for another conversion). The FITS file uses four-byte numbers to keep it small. For higher precision, use `dtype='f8'` (right at the end of the script) and FITS `format='D'` (see the `columns.append` line) consistently instead.

For stars or dark matter, set `RADIUS` and `DENSITY` to `None`, select their group, and choose another output filename. If masses are absent, omit `MASS` too or obtain the constant mass from the documented header. I suppose you could in principle invent a radius for particles which don't have anything assigned in the simulation, but how you do this is up to you.

Our GADGET type-1 mass is available as `snapshot['Header'].attrs['MassTable'][1]`.

Note the optional `LIMIT' parameter if you want to restrict the number of output particles. This gives a reproducible random sample while avoiding duplicates. FRELLED itself imposes no particle-count upper limit; tests have found that reading in 40 million particles takes about 4 seconds, with a high FPS, on an RTX 2060. Smaller particle numbers are always safer, however : note that setting a high particle size when rendering SPH particles can lead to a dramatic performance decline.

## 4. Check the length convention and load the result

FRELLED uses the numerical coordinates as input pixels. Positions and  radii should use the same length unit. The above example uses the units from the source file, except for the explicit `RADIUS_FACTOR`. If you rescale positions, it's a good idea to rescale radii by the same factor, and also remember to apply the same position transformation to every component.

In the example, "SPH" uses the **outer support radius**, where the kernel reaches zero. Other simulations may require a different factor, so you should check the individual documentation before setting `RADIUS_FACTOR`.

We're now ready to load this into FRELLED ! 

In the "Particle display" tab, add the file with "Choose source file"  with the Single/Sequence toggle set to "Single" (this says we only load in a single file rather than a sequence). FRELLED will automatically determine the particle count from the `NPART` metadata provided.
 
 Choose "SPH". FRELLED then uses the headers "SmoothingKernel", "SmoothingLength" and "KernelSize" (case insensitive) to select the first matching column automatically : in this case it should have set the "Size" column dropdwon to "SmoothingKernel". You can keep the size multiplier at the default value of 1.0. 
 
 FRELLED uses the headers "SmoothingKernel", "SmoothingLength" and "KernelSize" (case insensitive) to select the first matching column automatically, with multiplier 1. If none of these column labels are found, four-column tables use their fourth column for the size. Other tables default to use "Custom" size.

For collisionless particles choose "N-body" and "Custom" size, or select a column to have size be proportional to (e.g.) mass. If you're using particles in combination with a FITS file, note that their positions will be adjusted according to the "Spectral stretch" factor in the "Advanced display controls" panel.

## A second example : SWIFT

This [public SWIFT snapshot](https://virgodb.cosma.dur.ac.uk/swift-webstorage/IOExamples/cosmo_volume_example.hdf5)
is about 76 MB and contains a more modest 261,992 gas particles, 262,144 dark-matter particles and 150 black
holes, with no stars. 

Start with the inspection script, then adapt the conversion example. Gas is `PartType0` and dark matter is `PartType1`. Positions and velocities have the same names as in the GADGET example, but gas uses `SmoothingLengths` and `Densities` (plural). Masses are in `Masses` for both components.

There are two useful details to discover in the metadata:

- **Radius :** SWIFT's stored smoothing length differs from its support radius. For this file, `snapshot['HydroScheme'].attrs['Kernel gamma']` contains one value, approximately **1.936492**. Set `RADIUS_FACTOR` to that value, rather than assuming 1 or 2 (AUTHOR'S NOTE : I'm sorry, this is ChatGPT/Codex being *unbeliveably* anal. It's absolutely fine to use exactly 2; for visualisation differences this makes no fucking difference whatsoever, and in what world "1.936492" can be described as "approximate, I don't know). You can read it with `float(np.asarray(snapshot['HydroScheme'].attrs['Kernel gamma']).item())`.
- **Units :** `Units` describes the file's units, and each particle array has conversion attributes. Here positions and smoothing lengths use Mpc, velocities use km/s, and the scale factor is 1. Keep the raw positions and convert only the smoothing length to its support radius for the first display test. To express positions and radii in kpc, multiply both by 1000. For other snapshots, inspect the physical-CGS conversion attributes rather than applying GADGET's factors.

Group aliases such as `GasParticles` and `DMParticles` refer to the same data as their `PartType` names. The extra groups are metadata, not additional particles. This is a cosmological volume, so don't expect to see a nice happy disc galaxy looking all pretty.

#### Useful references : 

[h5py basics](https://docs.h5py.org/en/stable/quick.html)

[SWIFT snapshot conventions](https://swift.strw.leidenuniv.nl/docs/Snapshots/index.html)

[SWIFT example data](https://swiftsimio.readthedocs.io/en/stable/loading_data/index.html)
