# Stage 20 — N-body loading and animation

25 October 2026. Rhys declared Stage 20 complete. The
[appearance/GUI refinement pass](refinements/README.md) adds shared colour schemes,
size multipliers and compact controls. A [Single-mode follow-up](single-ux/README.md)
adds metadata reset, static frame inference and tooltip punctuation.
This report retains Stage 20's scope and checks. SPH is now covered by
[Stage 21](../stage21/README.md). Vectors remain placeholders.
The maintained template was not rewritten.

## Controls and source format

"Particle display" retains the accepted Stage 19 layout. Choosing a source now
loads the selected N-body component. Editing its path also loads it. The refresh
button rereads the source, which is useful after editing files externally.
The browser retains the component that opened it if list selection changes.
Visibility, removal, colour, radius, opacity and GPU/Native switching are wired.
Choosing SPH records the path and displays its Stage 21 placeholder without
reading/rendering SPH data.

Text files support whitespace, tabs and comma-separated columns, with optional
commented or uncommented header labels. `#`, `!`, `//` and `;` start comment lines.
Inline `#` comments are supported. The first three numeric columns are x, y, z.
FITS input uses the first binary/ASCII table HDU. All table columns must contain
finite scalar numbers. FITS image cubes, empty tables, ragged rows, non-numeric
values and non-finite values produce an error in the panel. Rows are not silently
discarded because that could change animation indexing.

The fourth column defaults to size, as agreed in Stage 19. For N-bodies, size
means **radius in input pixels**, using either the fixed control or a column
multiplied by "Size". Zero column radii are allowed, negative radii are rejected.
Colour defaults to "Custom". A colour column maps its current-frame minimum/maximum
through the selected colour scheme. Constant columns use the midpoint. This
per-frame range can change between frames. Base opacity affects either renderer.

## Frames and coordinates

For "Single", commented NPARTICLES, N_PARTICLES, NPART and NUM_PARTICLES
metadata supply the number of rows per frame. "Particles" overrides
metadata when positive. Without either, the table is one static frame. The row
count must divide exactly by the stride. Selecting "Single" resets "Particles"
to zero to recheck metadata. Later manual count edits remain available.
For multiple stored frames, "Start" identifies the **first stored frame**, with
no skipped input rows. Zero bounds are inferred. An explicit end may shorten
playback but cannot exceed stored frames. For one stored frame, both bounds are
set from an underscore/numeric filename suffix (including `_000`), or to 1
without one, replacing stale bounds.

For "Sequence", the selected basename must end in digits. Matching prefix
and extension files in the same folder supply their numeric frame numbers.
Their first/last numbers populate the disabled bounds and timeline. Duplicate
numbers are rejected. Gaps hold the preceding available frame and show a warning.
Outside a component's range, endpoints are held. Each newly read frame must have
the selected source's column labels/count, but its particle count may vary.
Only the current sequence table is retained. Single-file sources retain their
full table. Reads are synchronous, with no sequence preloading or cache UI.

Valid source/range edits update playback, enabled preview bounds and timeline
padding. The most recently edited range owns the scene timeline. Reopening and
undo/redo restore the saved timeline/current frame rather than applying every
component's range again.

Input uses zero-based FITS pixel positions. The shared transform is
`(x, y, z) -> (x, z * spectral_stretch, y)`. Particle-only scenes default to
stretch 1. "Advanced display controls" enables "Spectral stretch" for loaded
particles. Stretch moves centres along the spectral axis. Display radii remain
round, measured in the unstretched pixel scale.

## Implementation and lifecycle

- [particles.py](../../../FRELLED%206/viewer/particles.py): accepted GUI and operators.
- [particle_io.py](../../../FRELLED%206/viewer/particle_io.py): tables and frame indexing.
- [particle_runtime.py](../../../FRELLED%206/viewer/particle_runtime.py): component state,
  frame/property callbacks, load/undo/redo and teardown.
- [particle_render.py](../../../FRELLED%206/viewer/particle_render.py): texture-backed
  instanced rectangles adapted from Stage 18's `QuadRenderer`, plus native point clouds.

Only the selected renderer exists. Native uses one current-frame point cloud,
rather than geometry per animation frame. Hidden components retain their source
but release their renderer. GPU resources are created in the viewport context.
Callbacks and buffers are removed on unregister/load. Saved native buffers are
discarded and rebuilt from source on reopen. Settings and loaded intent survive
the maintained `saving.save_project` path. Missing sources report errors and
clear stale particles. Sources remain external absolute paths and are not copied
into project Assets. Existing storage/saving code is unchanged.

## Practical fixture

[Generator](../../../tools/make_stage20_nbody_sequence.py) creates **10,000 particles
in each of 100 files**, `halo_001.txt` to `halo_100.txt`. It reads the real M33
header: **300 × 270 × 80** pixels. Every generated centre stays within
x=0..299, y=0..269, z=0..79. Seed 20261025 produces a centrally concentrated,
rotating spheroidal halo with persistent row identities, radii and scalar values.
This is illustrative motion, not a physical simulation.

Current disposable delivery is under
`%TEMP%/FRELLED-stage20/Stage20 N-body/`: `M33 halo sequence/` contains the input
files and instructions, and `Demo/Open_M33 N-body demo.cmd` opens a saved viewer
at frame 1. Press Space to play. To load manually, select "Sequence" and
choose any `halo_###.txt`. The generator uses `viewer/work_paths.py`, with this
test run's `FRELLED_WORK_DIR` set to `%TEMP%/FRELLED-stage20`.

## Validation and limits

Blender 5.2.1, isolated config and preference autosaving disabled.

- [57 focused checks](checks.json) via
  [check_stage20_nbody.py](../../../tools/check_stage20_nbody.py): every delivered
  frame's bounds/count, parser errors, metadata/stride/range corrections, FITS
  tables, sequence gaps/schema errors, coordinates/stretch, appearance snapshots,
  native buffer reuse, browser ownership, independent components, save/reopen,
  timeline preservation, SPH exclusion, removal, hidden reload and registration.
- [Ten GUI checks](gui-checks.json) via
  [review_stage20_nbody.py](../../../tools/review_stage20_nbody.py): GPU/native,
  column colour, zero/quarter opacity in both renderers, spectral stretch, real
  timeline playback and actual Blender undo/redo. Screenshots visually inspected.
  [Normal trusted-project reopen](reopen-check.json) also checked the saved demo's
  GPU display, 10,000 count and frame 1 within range 1–100.
- Selected views: [GPU](gpu-frame100-colour.png), [native](native-frame100.png),
  [GPU opacity](gpu-opacity-quarter.png), [native opacity](native-opacity-quarter.png),
  [stretch](gpu-stretch3.png), [reopened demo](demo-reopened.png).
  [Background log](check.log), [GUI log](gui.log), [reopen log](reopen.log).

An initial GUI harness retained a stale Scene reference after undo. It was
corrected to reacquire the current scene. The final checks completed normally.
No production change was needed for that harness error.

GPU opacity uses ordinary alpha blending without particle-depth sorting. It does
not interleave with transparent FITS slices. Native/GPU colour management and
appearance need not match exactly. Actual FITS coexistence, 2D slice behaviour,
region/figure clipping, camera export/recording integration, real simulation
formats, long playback and other graphics backends remain later-stage checks.
No settled feasibility benchmark was rerun. Stage 21 is SPH only when requested.
