# FITS image particles and automatic size columns — 27 October 2026

## Behaviour

Particle sources now accept 3D FITS images through the existing source picker.
Each finite voxel becomes a point at its zero-based x, y, z pixel centre, using
the same `(x, z * spectral_stretch, y)` mapping as table particles. No spatial
sampling, threshold, centring or WCS transformation is applied. Zero and negative
values remain. Blank/non-finite voxels are omitted, with their count shown in the
component status.

Image columns are **X, Y, Z, Data value**. New image sources default to Custom
size 1 and "Data value" for both opacity and colour. These mappings retain the
independent log options, opacity multiplier, colour schemes and "Custom" choices.
Size remains adjustable. Reloading an unchanged schema and saving/reopening retain
edited choices. A single image is one static frame, irrespective of a previous
table's "Particles" count or frame range. Spectral planes are spatial positions.

FITS files containing a table retain table priority. Image-only files use the
existing FITS image selection rules: primary 3D image preferred, otherwise one
unambiguous 3D image extension, with singleton extra axes handled as in the volume
reader. Existing image-sequence indexing is shared with tables, but this change
was validated on a single M33 cube rather than an astronomical image sequence.

New **table** sources select the first column whose header matches
"SmoothingKernel", "SmoothingLength" or "KernelSize", ignoring case. If none
matches and there are exactly four columns, the fourth supplies size. The
multiplier starts at 1. Other tables retain Custom size. As before, negative
values cannot be radii. For a four-column table whose fourth column is another
quantity, choose "Custom" size and reload if the initial radius check fails.

The active reader already had no one-million limit. That number was the earlier
investigation bound and the GADGET conversion utility's sampling default. The
utility and guide now default to all rows, retaining an explicit optional limit.
The GPU renderer splits draws at the hardware texture-height limit, preserving
every particle and its order. Resource availability still determines practical
working limits. Native display uses Blender's point cloud as before.

## Validation

[Background checks](background-checks.json): **28 passed**, using M33 as the only
astronomical image input. All **5,633,920 finite voxels** from the 6,480,000-voxel
cube loaded, with 846,080 blanks omitted. Every coordinate and data value was
compared numerically. Checks also covered appearance defaults, Custom values,
stretch, saved mappings, reopen, Native counts and SPH data. Tiny table fixtures
checked header precedence/case and four-column defaults. A seven-row synthetic
HDF5 fixture checked unrestricted conversion and optional three-row sampling.
The recorded M33 import took about 2.2 seconds in this run, excluding viewport
texture upload. This is not a responsiveness benchmark.

[Viewport checks](viewport-checks.json): **13 passed**. Full M33 displayed through
GPU N-body, SPH and Native. Forcing three smaller GPU batches produced **zero
pixel difference** from a single-batch draw. Inspected screenshots show the
[initial defaults](defaults.png) and [Native small points](native-small.png).
The full cube is visually dense at size 1. Front-on views with subpixel points can
show grid aliasing. These are display checks, not an assessment of scientific
usefulness or larger-cube limits.

[Focused regressions](regression-results.json) retain seven passing entries,
including the generated table-sequence prerequisite, previous appearance and size
checks, SPH, the table reader and both new checks. The SPH assertion expecting
Custom size for a four-column source was updated for the requested new default.
An initial GUI run passed assertions but its screenshots contained a startup
splash. The final GUI run used the maintained template and explicit session-only
splash suppression. No production template or launcher was changed.

Disposable runs remain under `../User Stuff/Testing/Runs/ba4477052973/`,
`2e4e4445afc7/`, `d9f78be5316e/` and `cf3687c3ae6f/`. The inventory audit passes
at 389 tools/125 selected entries. Full-suite and larger-cube tests were not run.
The particle help remains a placeholder. Rhys's larger-cube/performance review is
next. No fixes outside the requested particle/count refinements were made.
