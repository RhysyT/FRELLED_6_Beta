# FITS-only custom-animation template — 21 October 2026

[`animate_display.py`](../../../FRELLED%206/examples/animate_display.py) now accepts
`SETUP_ANIMATION = None` to start directly from FITS. The
[user guide](../../../FRELLED%206/docs/guides/ANIMATION_DISPLAY_FILES.md) documents its
settings and both startup routes.

## Implementation

This is a template change. It calls the existing `prepare` interface to load
FITS, create a WholeCube region and camera, and save a standard setup package.
No viewer, renderer or interpolation code was changed. Per-frame files still
use the previously checked `prepare_display_files` interface.

FITS-only options cover the input/project, inclusive frame bounds, optional
numbered FITS sequence, 2D/3D mode and projection, map family, image dimensions,
PNG/JPEG output and initial display/map/camera settings. Empty initial camera
settings retain automatic centring and ordinary region framing. `None` custom
values retain the generated setup's values. A supplied `SETUP_ANIMATION` bypasses
all FITS-only options.

The generated setup is a sibling of the custom package, with `Setup` appended
to its folder name. A JSON marker records its configuration and original input
size/mtime. Matching runs reuse it between write/render. Changed settings/source
identity, missing package files, and unrecognised setup folders are rejected
with an instruction to choose a new custom animation name. Existing display
folders are rejected before starting preparation. Input snapshots, source checks,
output-collision protection and isolated worker configuration use the existing
pipeline. Users can also supply their own files and start at `ACTION = 'render'`.

## Checks actually run

`tools/check_stage16_fits_template.py PACKAGE` passed **27 assertions**. It ran
with Blender's ordinary Python, reusing the earlier log-interpolation check's
retained 6×10×12 FITS fixture. New output used `viewer/work_paths.py` under an
explicit temporary `FRELLED_WORK_DIR`. Blender workers used their existing
isolated preferences and process ownership. The check ran with approval outside
the sandbox because its exporter multiprocessing pipe had been blocked in the
preceding checks.

- Actual template write/render with no supplied scene: automatic WholeCube and
  camera, frame interval 5–7, initial viridis/log display settings, nonlinear
  opacity, unchanged values for `None`, automatic setup reuse and default JPEG
  destination. Three changing 320×240 JPEGs were rendered.
- Changes to startup settings and the retained source-identity marker rejected
  reuse. The original generated recipe remained byte-identical after rendering.
- Direct render of independently written JSON files without a preceding write
  action: automatic setup, 2D/XZ projection, independent slice values, a flux
  map with initial limits/colour scheme, initial camera angles retaining automatic
  centring, explicit PNG destination and supplied opacity. Two PNGs were rendered.
- Existing prepared-animation route on a separate project copy: FITS-only values
  were deliberately invalid and ignored. Three PNGs rendered successfully.
  The original fixture's recipe bytes and FITS SHA-256 were unchanged.
- Early rejection of an out-of-project destination, map options without a map
  family, unsupported output format and an unrelated/incomplete setup folder.

[results.json](results.json) records the checks and generated package paths.
[First FITS-only frame](custom_0005.jpg), [last FITS-only frame](custom_0007.jpg)
and [direct JSON/2D-map frame](direct_0001.png) were visually inspected and are
retained here. The tiny sampled fixture is for startup/pipeline checks, rather
than publication layout or scientific-parity assessment.

This change had no native GUI controls. No broad scientific/provider/performance
suite, new M33 comparison, production-length animation, displayless rendering or
other-platform test was run. The existing graphics-capable Blender requirement
continues to apply. Rhys's review of the revised template remains pending.
