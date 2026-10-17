# Native FITS exports — stage 10, M1

Implemented 7 October 2026. Automated and visible checks are recorded below.
Rhys confirmed on 7 October 2026 that masking and FITS cubelets work exactly as
intended. M0 and M1 are complete and accepted, including the roadmap.
[Miriad Roadmap](../../docs/MIRIAD_ROADMAP.md).

## User workflow

Reopen the normal development launcher. Under **FITS Analysis → FITS operations**,
select one or more regions and use **Mask FITS** or **Make FITS**. Both use the
Analysis file, without changing it or the Display file choice.

Mask FITS opens a native save browser in the Analysis file's directory, suggesting
`<source>_masked.fits`. It masks the union of actual region interiors to NaN.
Cuboids, WholeCube, spheres/ellipsoids, cylinders and cones use analytic tests,
including their full transforms. Applied mesh edits use a closed triangle mesh
and solid-angle membership. Open, non-manifold, inconsistently oriented,
degenerate or crossing meshes are rejected. The default Monkey has open edges
and is rejected for masking. Make FITS can still use its enclosing bounds.
Unapplied modifiers must be applied before either export.

Make FITS opens a directory browser and writes
`<source>_<region-name-and-number>.fits` for each selected region. Cubelets contain
the rectangular enclosing bounds, clipped to the cube. Voxel inclusion matches
maps: spatial centres at `(x+.5,y+.5)`, channel centres at integer channel indices.
Masking uses the same centre convention. A sphere's analytic surface is used
rather than the faceted viewport approximation.

Input overwrite is rejected even through an existing hard link. Existing outputs
require a separate confirmation listing their names and folder. Native browser
cancellation and confirmation cancellation write nothing. Names/collisions and
cubelet geometry are preflighted before any output is committed. Later per-file
write failures are reported alongside completed files. A scene result record and
console entry retain full paths/errors in addition to the compact panel status.

## Scientific and file behaviour

Numerical implementation: `viewer/fits_operations.py`. Blender adapter/operators:
`viewer/fits_export.py`, registered by the existing external viewer package.
No change to the master blend is required and no spectral controls are implemented.

Inputs are opened read-only. Output files are staged in the chosen folder,
checksummed, then committed. Existing files are replaced only after explicit
confirmation. New-file commits use an atomic hard link to avoid silently
replacing a file created after preflight. Temporary files are removed on failure.

Masks preserve decoded physical values outside the selected interiors and preserve
existing invalid pixels. Integer images are promoted to float64. Int64 values that
cannot be represented exactly are rejected rather than silently rounded. Scaled
integer headers are handled as physical values, with obsolete scaling/BLANK cards
removed and unsigned output scaling regenerated where applicable. Stale extrema
are removed. HISTORY documents source, regions and counts (overlaps may contribute
to multiple per-region counts).

Cubelets preserve selected-HDU placement, original axis ordering and supported
singleton axes. Other HDUs are retained. Reference pixels are translated for the
cropped original FITS axes, including alternate WCS versions. CD/PC transforms,
spectral algorithms, rest frequencies, beam and brightness metadata remain.
HISTORY records original zero-based bounds with exclusive upper limits.

Selected compressed images are written as ordinary image HDUs. This avoids
requantizing values outside a mask and preserves decoded source values exactly.
Other HDUs remain present. This changes storage/compression, not measured values.

## Checks actually run

All outputs are under [the isolated check directory](../work/viewer-checks/fits-operations/).

- `tools/check_fits_operations.py`: **54 checks passed**. Independent primitive
  expectations, rotated ellipsoid, overlap/edge clipping, closed mesh and boundary,
  open/crossing mesh rejection, singular geometry, source/hard-link protection,
  naming/collisions, floating/integer/scaled/unsigned data, alternate WCS with
  rotation and nonlinear FELO, HDU/singleton preservation, compressed/quantized
  data, checksums, atomic-failure preservation and partial-batch reporting.
- `tools/check_fits_export_blender.py`: **19 checks passed**. Transforms and
  spectral-stretch adapter, applied and edited geometry, Monkey/modifier errors,
  both operators, batch results, confirmed replacement, source hash, unchanged
  inputs/selection/cursor, disabled empty selection, save/reopen and registration.
- `tools/check_fits_export_real.py`: **5 checks passed**. Original M33 and Virgo
  cubelet values and WCS round trips, exact M33 sphere masking with unchanged
  outside values, and unchanged SHA-256 hashes for both supplied FITS inputs.
- `tools/check_fits_export_gui.py`: native file browsers and overwrite dialogue
  exercised in Blender 5.2.1 using isolated preferences. Checked masked filename,
  both directories, no write before confirmation, cancel preservation and unchanged
  Analysis choice. Inspected panel, mask browser, cubelet browser and replacement
  screenshots. The replacement was reached through the native file browser.
  A file-browser lifecycle issue was found and corrected: replacement confirmation
  is deferred into the surviving main window after the browser closes. The final
  check asserts that the prompt opens and receives cancellation, and its screenshot
  was inspected after redraw.

## Limits and next action

Exports currently run synchronously, with a busy cursor. Large cubes or complex
meshes can pause the interface, and M1 has no mid-export cancel button. Input image
data is loaded in memory, while mask coordinate arrays are bounded in row chunks.
This is not a large-volume performance benchmark. M6's separate-process spectral
job architecture remains future work.

Arbitrary 4D/HDU selection is still governed by the established cube selector.
Tabular `-TAB` and distortion-table WCS cropping are explicitly rejected. Compressed
output, pathological near-degenerate geometry and non-NTFS/network destinations
have not been broadly validated. The destination filesystem must support atomic
hard links for new outputs. No external preferences, supplied FITS, legacy source
or earlier prototype blend was altered.

Next: Rhys will begin a new conversation for M2, standalone spectral extraction
and baseline fitting. No mbspect implementation or parity claim is included in
M0/M1. The documented technical limits remain despite acceptance.
