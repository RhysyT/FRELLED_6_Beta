# Optional particle setup in the animation template — 3 November 2026

Rhys requested one-time source/display settings for one particle component in
`examples/animate_display.py`, alongside its existing single-FITS setup. The
default example keeps particles disabled. GUI-prepared packages retain their
existing multiple-volume/component behaviour.

## Interface

Set `SETUP_ANIMATION=None` to use direct source setup. `PARTICLE_FILE=None`
disables the optional component. A particle filename enables it, with fixed
choices in `PARTICLE_SETTINGS`. `FITS_FILE=None` permits particle-only startup.
At least one source is required. Particle-only startup uses 3D with `MAP_TYPE=None`
and `ANIMATE_FITS=False`. When `SETUP_ANIMATION` names a prepared package, these
source settings are ignored as before.

The dictionary exposes name/visibility, N-body/SPH, GPU/Native, column/Custom
choices, initial opacity/RGB/size, colour scheme, both log flags, Single/Sequence
reading, particle count and reader frame bounds. It also exposes display-controls
enabling/linking and optional opacity/colour ranges. Column numbers include the
first three position columns. Initial opacity and size are fixed values for
Custom, otherwise column multipliers. Initial RGB is the Custom colour. SPH uses
the GPU renderer. Ranges require enabled display controls. Linked colours follow
the existing shared opacity range/log behaviour. The source file remains external.

The existing `PARTICLE_OPACITY`, `PARTICLE_RGB` and `PARTICLE_SIZE` formulas in
`custom_values()` remain `None` by default, following Rhys's edit. They can animate
the active particle's opacity, Custom RGB and radius/multiplier. Source and other
fixed choices do not vary per frame. The default FITS-opacity formula is skipped
for particle-only packages using the new optional `has_fits` function argument,
which the template supplies from the prepared display-file fields.

`viewer/particle_setup.py` validates and creates the optional component inside
the isolated animation worker. It discovers source columns before assigning
explicit choices, so a four-column magnitude table can use Custom size despite
the reader's initial automatic-radius error. `display_animation_worker.py` calls
this before snapshot/preparation. Particle-only direct setup creates a wireframe
region around the initial frame's support bounds, with a small margin and a
normally fitted camera. Subsequent camera changes remain available through the
existing initial camera settings and per-frame parameters. New regions are
numbered normally and are excluded from renders.

Generated setups retain the existing folder/reuse rules. Particle settings and
the selected input's size/mtime are added to the setup signature. Changing these
requires a new setup folder. Prepared source identity checks continue to cover
all sequence members. Existing packages, images and unrelated setup folders are
not overwritten. No project storage, GUI multi-component behaviour or maintained
empty viewer blend was changed. The longer animation guide remains for Rhys's
documentation pass.

## Validation

The maintained runner passed `particle_template` and the existing background
`particle_animation` entry: **two passed, zero failed**.
[Aggregate](regressions.json), [20 template assertions](checks.json).

The new standalone test executes the actual example's write workflow and the
same preparation/render API used by its render workflow. Small generated tables
and a 60-voxel cube check:

- FITS-only startup, particles disabled, and the unchanged nonlinear opacity formula.
- Particle-only GPU sequences with changing counts, explicit raw-data cuts/log,
  and per-frame opacity, RGB and size formulas. Actual images differ across frames.
- Native particle-only rendering from a FITS table with explicit particles per
  frame and a column-radius multiplier.
- Combined FITS/SPH rendering with a column colour scheme, log and cuts.
- Setup reuse, changed-settings refusal and missing-source errors.

Inspected outputs: GPU [first](gpu-first.png)/[last](gpu-last.png),
[Native](native.png), and [FITS/SPH](mixed.png). Render checks require visible
coloured pixels rather than counting successful worker exits alone.

Initial checks caught an invalid unnumbered region name, then Native output
obscured by the initially solid framing region. Both new-implementation issues
were corrected before the final passing run. The test's display-file API import
was also corrected. Failed records remain in disposable runs `0752850539a9` and
`f7c8fb4f12a9`. Final run: `5c825a98ce64` under the session's explicit
`FRELLED_WORK_DIR` in the permitted visualization directory. Workers used isolated
preferences/configurations. No large user particle files were loaded or altered.

The feature awaits Rhys's review. No unrelated runtime bug fixes were made.
