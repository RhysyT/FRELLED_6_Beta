# Stage 24 — real simulation inputs

## GADGET conversion — 26 October 2026

Rhys downloaded yt's [GadgetDiskGalaxy snapshot](https://yt-project.org/data/GadgetDiskGalaxy.tar.gz)
to `../User Stuff/ParticleTests/GADGET Simulation/GadgetDiskGalaxy/`.
The [yt tutorial](https://yt-project.org/doc/cookbook/yt_gadget_analysis.html)
describes its fields and galaxy cutout. The source `snapshot_200.hdf5` is
714,796,232 bytes and remains unchanged.

[Conversion utility](../../../tools/convert_gadget_particle_snapshot.py) writes a
new `FRELLED/` subfolder beside that snapshot. It refuses an existing destination.
NumPy and Astropy came from the existing Blender Python. HDF5 support was installed
only in `%TEMP%/FRELLED-gadget-conversion-deps`, using h5py 3.16.0 with no dependency
installation or changes to Blender's packages. Set `PYTHONPATH` to that directory
when rerunning the utility with source and a new destination as arguments.

| File | Source particles | Output particles | Size (decimal MB) |
| --- | ---: | ---: | ---: |
| `gas_200.fits` | 4,334,546 | 1,000,000 | 36.01 |
| `dark_matter_200.fits` | 4,786,616 | 1,000,000 | 28.01 |
| `collisionless_type2_200.fits` | 2,333,848 | 1,000,000 | 28.01 |
| `stars_200.fits` | 450,921 | 450,921 | 12.63 |

Sampling is uniform without replacement independently within each particle type,
using seed 20261026 and `SeedSequence([seed, type])`. Rows retain source order.
Every star is retained. No spatial cut, centring, unit conversion, smoothing-length
recalculation or mass reweighting was applied. Tables store float32 scalar columns.
Type 1's constant mass comes from the header and is rounded to float32. Other
requested fields retain their source float32 values exactly.

Gas columns are `X Y Z VX VY VZ SmoothingLength Density Mass`. Other components
have `X Y Z VX VY VZ Mass`. No gas properties are invented for collisionless
particles. Type 2 is left separately labelled because the file lacks a description
of its role. Its larger, variable masses are consistent with coarse boundary dark
matter, but that interpretation is unconfirmed. The 1,149 type-5 black holes are
omitted from this requested gas/star/dark-matter conversion.

The supplied `load.py` gives the base units. Standard GADGET conventions imply
comoving kpc/little-h for positions/radii, 1e10 solar masses/little-h for mass, and
code mass/code length cubed for comoving density. Physical positions/radii multiply
by a/h, and peculiar velocities multiply by sqrt(a) for km/s.
Here a = 0.3448279989668472, h = 0.7, z = 1.8999965286929705.
These unit interpretations are recorded separately from the unchanged numbers.
The [GADGET-2 paper](https://wwwmpa.mpa-garching.mpg.de/gadget/gadget2-paper.pdf)
defines h as the kernel's outer support radius, so no factor of two was applied.

## Loading and validation

Add files as separate particle components with "Animation" set to "Single".
`NPART` supplies each count, and the suffix identifies static frame 200.
For gas choose "SPH" and explicitly select "SmoothingLength" as "Size column"
with multiplier 1 (new sources default to "Custom"). For stars and collisionless
particles use "N-body" and "Custom" size. Velocity columns occupy the six-column
layout expected by "Vectors". Use spectral stretch 1 without a FITS cube.

Every exported value was read back through the maintained `particle_io.read_table`
and compared exactly with its selected source value (or the rounded constant mass).
All four tables passed finite-value and nonnegative gas-property/mass checks,
unique sample-index checks, `Source` static-frame/count checks, FITS structural
verification, and FITS checksum/data-checksum verification. The output folder
contains `README.txt` and `conversion_report.json` with source SHA256, sampling
index digests, header metadata, counts and column ranges. Sampled gas h ranges
from 0.6398348212 to 200 input length units.

This verifies conversion and reader compatibility. No Blender viewport or visual
appearance check has been performed. Stage 24 remains in progress pending Rhys's
real-data display tests. Sampling retains the original particle masses and kernel
sizes, so it is a display sample rather than a mass-conserving replacement snapshot.
