# Current handoff — 2026-10-27

## Current scope and next action

The [regression suite](REGRESSION_SUITE.md) passed 118 entries and an eight-entry
GUI-launcher recheck. Stage 22 expands the selection to 120 entries, maintaining
82 baseline scripts. All 293 baseline scripts and 380 current tools have recorded
dispositions. Stage 23's three utilities are manual validation.
[Coverage/exclusions](regression-suite/README.md) and the inventory audit guard
against omissions. Use the runner for maintained checks.

Phase 3 is accepted and backed up as `phase-3-complete`. Development remains on
`phase3-project-assets`; `main` retains Phase 2. See [LOCAL_GIT.md](LOCAL_GIT.md).
Stages 18–21 are complete per Rhys. [Stage 21 fuzzy particles](phase4-particles/stage21/README.md)
provides diffuse GPU halos sharing Stage 20's readers and appearance controls.
Rhys accepted the [static](phase4-particles/stage22/README.md) and
[animated vectors](phase4-particles/stage22/refinements/README.md).
[The final Custom size default](phase4-particles/stage23/README.md) is implemented
and checked. Rhys confirms **Stage 22 is complete**. The earlier Stage 23 label was
a conversation typo. Rhys confirms **Stage 23 is complete** after independent
[M33 FITS/particle validation](phase4-particles/stage23/integration/README.md).
Neither GPU nor native particles are occluded by FITS, even with an effectively
opaque galaxy display. Investigation is low priority. Rhys has recorded the issue
for required help and final considerations in the roadmap.
[Stage 24 real-data checks](phase4-particles/stage24/README.md) have started with
conversion of Rhys's downloaded GADGET snapshot. Four compact FITS tables in its
`FRELLED/` subfolder retain up to one million randomly selected particles per type:
gas, type-1 dark matter, separately labelled type-2 collisionless particles and all
450,921 stars. Positions/velocities and original gas smoothing lengths, densities
and masses are retained in snapshot units. All four passed reader/value/checksum
validation. Rhys reports encouraging display results with GADGET and two existing
gf datasets. Stage 24 remains in progress, with particle-viewer usability work to
be assigned. h5py 3.16.0 is now installed in the development Blender and passed an
in-memory HDF5 read/write check inside Blender. The new
[HDF5 conversion guide](../FRELLED%206/docs/guides/HDF5_PARTICLE_CONVERSION.md)
passed executable examples on GADGET and SWIFT. Rhys's independent SWIFT conversion
is the next guide UX check. Release dependency bundling has not been implemented.
The maintained template/launchers are unchanged. Cache UI is unimplemented.
[Pre-investigation handoff](CURRENT_ARCHIVE_2026-10-24_PHASE3.md).

## Particle and vector implementation

`viewer/particles.py` retains "Particle display" below "Main data controls".
`particle_io.py`, `particle_runtime.py` and `particle_render.py` provide readers,
ownership, callbacks and rendering. SPH is GPU-only, preserving the N-body method.
Switching retains the source. GPU styles share one renderer. Native builds on demand.

The [Stage 20 readers](phase4-particles/stage20/README.md) handle text/FITS tables,
constant-count Single and variable-count Sequence. Gaps warn/hold preceding frames.
Single resets Particles for metadata, allowing overrides. Static frames use `_NNN`
or 1, including frame 0. Colour schemes use current-frame ranges. New sources now
default Size to Custom for all components. Radius columns remain manually
selectable, including saved selections. Reopen/undo preserves saved time.

Pixels map to `(x,z*stretch,y)`, stretch 1 without FITS. Radii stay round. SPH size
is outer support radius, without guessed h/2h conversion. Smoothstep fades from
Base opacity to zero at the edge. Additive overlaps brighten without sorting.
Sharp GPU components draw first for depth. These are visual kernels, not density
maps. Transparent-FITS interleaving remains limited.

Sources remain external. Stage 23 checks FITS coexistence and pixel/stretch
alignment, and confirms missing FITS occlusion for both particle methods. Full particle
help is a placeholder. `tools/make_stage20_nbody_sequence.py` retains the halo recipe.

[Stage 22 vectors](phase4-particles/stage22/README.md) uses the first six columns
x, y, z, dx, dy, dz (first table HDU for FITS). Regions retain filtered static
snapshots. Anchor inclusion includes boundaries, permits arrows to extend outside,
and excludes outside anchors. Regeneration is transactional. Region/source edits
require regeneration. Appearance and stretch remain live. Tagged objects support
selection, figures, history, undo/reopen and cleanup. Empty geometry-node output
suppresses native grey anchor points while retaining saved attributes.

Each particle row's vector toggle displays arrows alongside GPU/native N-body or
SPH particles, sharing the current frame, animation and visibility. Appearance is
independent per component. Missing displacement columns warn without hiding valid
particles. Regional vectors remain static.

Stage 22 passed **67 background/34 viewport groups**, including readback, Timeline
playback, native/SPH coexistence, cleanup and trusted reopen. Readers/refinements,
Stage 19 persistence and SPH viewport checks passed. Reports retain the corrected
float-comparison failure. The complete 120-entry suite was not rerun.
Source rebasing/ownership, figure export and prepared display-animation integration
remain future work. Heads can appear edge-on. Crossing lines lack mutual depth
writes. Full vector help remains a placeholder. The final Stage 22 default change
passed 129 checks across three background entries.

Stage 23 uses zero-based z = 10, 25, 50 and 65. Dense grids have 81,000 particles,
every-third-pixel grids 9,000. The saved M33 project and source grids are under
`../User Stuff/Testing/Stage23 FITS particles/`. The linked report retains settings,
screenshots, coordinate checks and reopen results. This is validation/documentation
work. Production rendering, the maintained template and launchers are unchanged.

## Phase 4 isolated particle investigation

[Initial](phase4-particles/README.md), [mixed](phase4-particles/round2/README.md) and
[vector](phase4-particles/vectors/README.md) studies retain timings/demos. The ceiling
is one million logical particles. Do not update inactive alternatives. Native
ghosting, real SPH, other GPUs and long playback remain unisolated/untested.
Responsive SPH takes priority over FITS interleaving. Count controls await Phase 5.

## Accepted axes and figures

[Stage 17](stage17-refinements/README.md) covers Redraw/labels.
[Physical axes](physical-region-axes/README.md) use manual distances or positive
D = cz/H0 (H0 71). Spectral axes retain Analysis coordinates.
[Final Phase 3 checks](phase3-final/README.md) retain accepted help and side labels.

[Display animation](../FRELLED%206/docs/FIGURES_STAGE16.md) uses
`viewer/display_animation.py` and `frelled_animation/`. Packages rebase with saves.
Edits require preparation again. Opening never renders. Windows/graphics are required.
[Custom files](../FRELLED%206/docs/guides/ANIMATION_DISPLAY_FILES.md) and
[endpoint parameters](../FRELLED%206/docs/ANIMATION_ENDPOINT_PARAMETERS.md) describe scripting.
[Camera animation](../FRELLED%206/docs/FIGURES_STAGE15.md) retains both FOVs and
state restoration. Unlimited sampling becomes 16.

[Figure export](../FRELLED%206/docs/FIGURES_STAGE14.md) includes axes/bars in Auto
framing. Clip FITS/Hide others default on. Saves exclude transient masks.
[Region clip](../FRELLED%206/docs/REGION_CLIP.md) defaults off, needs one active
selected region, and yields to camera clipping. Split views cannot clip independently.
[Stage 13 visibility](../FRELLED%206/docs/FIGURES_STAGE13.md),
[Stage 12 annotations](../FRELLED%206/docs/FIGURES_STAGE12.md) and
[Stage 11 colours/fonts](../FRELLED%206/docs/FIGURES_STAGE11.md) remain accepted.
Grid and Selectable default off. Region mapping Select temporarily unlocks axes.

## Project storage

Projects own immutable `Assets/`. The disposable index owns no images.
`viewer/work_paths.py` defaults to `../User Stuff/Testing/` (`FRELLED_WORK_DIR`
overrides). Close workers before clearing it. Retain wanted projects elsewhere.
Use `viewer.saving.save_project`. Save As copies assets, preserving the original.
Relative paths support relocation. FITS/installation dependencies remain external.
Historical checks need path adaptation. The suite shortened Mbspect's temporary
hard-link name to avoid a confirmed Windows path-length failure.

## Help, project folders and analysis

Help reviews remain accepted ([evidence](EVIDENCE_INDEX.md)). Move the bounding-box
sentence from Mask FITS to Make FITS. Unfinished help retains PLACEHOLDER entries.
[Project folders](../FRELLED%206/docs/PROJECT_FOLDER.md) route analysis into
`Regions/` and `Mbspect/`, resuming first writes after folder selection.
[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) supports primitive/arbitrary regions
and editable voxel clouds. [Header edits](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md)
use isolated drafts and atomic saves. Coordinates need Redraw and product
regeneration. [Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md) retain
settings/headers through region renaming/deletion.

## Checks and remaining limitations

Coordinates/Navigation use the right TOOLS region (N), other panels the left UI
region (T). Navigation Auto starts off and slice locking takes precedence. First
axes redraw after changing Analysis FITS preserves XY. Selection outlines remain
enabled.
Scientific operations remain synchronous after busy controls paint. Split views
cannot clip independently. The 15-field region format remains. Baseline masks do
not exclude FITS voxels. Pre-Hanning records earlier smoothing without resampling.
Existing WCS/beam/library and position-fit uncertainty limits remain documented.
Regional Sum flux Alt+B still lacks separate GUI verification. Project copying
uses ordinary files and can duplicate storage. Arbitrary user-added Blender
resources are not automatically gathered. Completed-source installations and
FITS inputs are not bundled into saved projects.
