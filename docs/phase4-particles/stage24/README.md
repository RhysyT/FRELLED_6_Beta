# Stage 24 — real simulation inputs

## Accepted completion — 27 October 2026

Rhys accepted Stage 24 as complete after testing the particle refinements and
[Display controls integration](display-controls/README.md). Careful settings gave
a usable M33 display. Larger cubes were impractical, although the AGES VC1 subset
(~130 million voxels) could display at the edge of usability.

For future help: FITS volumes can be displayed as particle voxels, but this is
not normally recommended. Roughly 10 million particles is a useful practical
guideline, dependent on the system and display settings, rather than a hard limit.
Stage 25 is the next scope and will conclude Phase 4. No new commit was requested
for this acceptance/handoff update.

## GADGET conversion — 26 October 2026

Rhys downloaded yt's [GadgetDiskGalaxy snapshot](https://yt-project.org/data/GadgetDiskGalaxy.tar.gz)
to `../User Stuff/ParticleTests/GADGET Simulation/GadgetDiskGalaxy/`.
The [yt tutorial](https://yt-project.org/doc/cookbook/yt_gadget_analysis.html)
describes its fields and galaxy cutout. The source `snapshot_200.hdf5` is
714,796,232 bytes and remains unchanged.

[Conversion utility](../../../tools/convert_gadget_particle_snapshot.py) writes a
new `FRELLED/` subfolder beside that snapshot. It refuses an existing destination.
NumPy and Astropy came from the existing Blender Python. The original conversion
used h5py 3.16.0 isolated in `%TEMP%/FRELLED-gadget-conversion-deps`. On 27 October,
Rhys requested its installation into the development Blender, as recorded below.
The utility now runs without that temporary `PYTHONPATH`. Supply the source and
a new destination as arguments.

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

This verifies conversion and reader compatibility. Rhys subsequently reported
encouraging viewing results with GADGET and two existing gf datasets. No automated
viewport check was performed for the conversion. Stage 24 remains in progress,
with usability refinements to be assigned. Sampling retains the original particle
masses and kernel sizes, so it is a display sample rather than a mass-conserving
replacement snapshot.

## HDF5 dependency and conversion guide — 27 October 2026

Rhys requested h5py installation and a short, user-facing
[conversion guide](../../../FRELLED%206/docs/guides/HDF5_PARTICLE_CONVERSION.md).
The guide follows `docs/TechGuide.md` and contains runnable inspection/conversion
examples, the particle-table layout, sampling, radius conventions and SWIFT notes.
FRELLED retains text/FITS readers. No general HDF5 importer or release wheel bundle
was added. Conversion remains the user's responsibility.

Installed h5py 3.16.0 into the existing Blender 5.2 Python with
`pip install --no-deps --only-binary=:all: h5py==3.16.0`. NumPy 2.3.4 and
Astropy 8.0.1 were retained. Both standalone Python and background Blender imported
the installed package. Blender created/read an in-memory HDF5 dataset successfully
(h5py's bundled HDF5 is 2.0.0). No preferences or viewer source were changed.

The SWIFT example was downloaded to
`../User Stuff/Testing/Stage24 HDF5 guide/cosmo_volume_example.hdf5` (76,419,140 bytes).
Actual fields and metadata show 261,992 gas particles, 262,144 dark-matter particles,
150 black holes and no stars, at z=0. Gas uses plural `SmoothingLengths`/`Densities`.
`HydroScheme/Kernel gamma` is approximately 1.936492, the required multiplier from
stored smoothing length to support radius. Positions/radii use Mpc. Particle-array
conversion metadata and the scale factor confirm this interpretation for this file.
The guide does not assume that other SWIFT snapshots have identical metadata.

[Executable-guide validation](HDF5_GUIDE_CHECKS.json) passed the Markdown's actual
two Python examples with only documented settings changed: 1,024 GADGET gas rows,
all SWIFT gas rows and all SWIFT dark-matter rows. Checks cover FRELLED reader and
static frame/count handling, source position/velocity/radius agreement, saved
columns, FITS checksums and refusal to overwrite existing output. Disposable
products and inspection logs are under Testing/Jobs/stage24-hdf5-guide/
`d4f726368bba4267b1d49eff46cb66fc`. No new viewport check was run for that task.
Rhys subsequently converted SWIFT gas with no real difficulties, confirming the
basic guide workflow. Minor readability changes are deferred to Stage 25.

## Particle usability development

[View and camera tracking](tracking/README.md) follows a component's current-frame
median, with compact source-row controls, initial 90% framing and camera-target
offset preservation. The linked report records implementation and validation.
Rhys accepted tracking with both particles and a single moving coordinate.
[Adaptive viewport clipping](clipping/README.md) addresses the subsequent
GADGET-scale wide-view disappearance. Rhys accepted this with gas/type-2 particles
and M33 FITS, reporting no artifacts or performance loss.
[Column opacity and independent log appearance](appearance/README.md) add current-
frame scaling and compact opacity/colour/size rows. Developer checks passed, with
Rhys's appearance UX check pending.
