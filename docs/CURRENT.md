# Current handoff — 2026-10-26

## Current scope and next action

The restored [regression suite](REGRESSION_SUITE.md) passed 118 entries and an
eight-entry GUI-launcher recheck. Stage 22 adds two entries, bringing the current
selection to 120 entries. It maintains 82 baseline scripts. All 293 baseline
scripts and 377 current tools have recorded dispositions.
[Validation/exclusions](regression-suite/README.md) distinguish maintained
coverage from remaining gaps. The inventory audit prevents silent omissions.
Use the runner for migrated checks.

Phase 3 is accepted and backed up as `phase-3-complete`. Development remains on
`phase3-project-assets`; `main` retains Phase 2. See [LOCAL_GIT.md](LOCAL_GIT.md).
Stages 18–21 are complete per Rhys. [Stage 21 fuzzy particles](phase4-particles/stage21/README.md)
provides diffuse GPU halos sharing Stage 20's readers and appearance controls.
Rhys accepted the [static](phase4-particles/stage22/README.md) and
[animated vectors](phase4-particles/stage22/refinements/README.md).
[Stage 23](phase4-particles/stage23/README.md) is complete with the final Custom
size default implemented and checked. No later stage is authorised.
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

Sources remain external. FITS integration remains untested. Full particle help
is a placeholder. `tools/make_stage20_nbody_sequence.py` retains the M33 demo recipe.

[Stage 22 vectors](phase4-particles/stage22/README.md) wires the accepted Stage 19
GUI to static text/FITS table readers and instanced GPU lines. Each region owns
one filtered snapshot. Anchor inclusion includes boundaries, excludes outside
crossing arrows and allows included arrows to extend beyond the region. The
first six columns are x, y, z, dx, dy, dz. FITS uses the first table HDU.
Invalid/non-finite/null rows reject generation. Multi-region regeneration stages
all replacements before removing existing maps. Region/source edits require
regeneration. Colours, length, thickness, head size and spectral stretch are live.
Both anchors and directions use the shared `(x,z*stretch,y)` convention.

Tagged snapshot objects bridge GPU maps to selection, visibility, region figures,
history and cleanup. An empty geometry-node output now suppresses native grey tail
points, including in earlier Stage 22 projects. Original saved attributes remain.
Regional save/reopen and undo/redo retain snapshots without rereading sources.
Native/FRELLED region deletion releases maps, node groups and GPU resources.

Each particle list row now has a right-hand vector toggle. It displays arrows
**alongside particles**, sharing their source, current frame, Single/Sequence
animation and visibility. The same compact vector controls appear only when enabled.
At least six columns are required: x, y, z, dx, dy, dz. Fewer columns show a vector
warning while preserving valid particles. GPU/native N-body and SPH all support
overlays. Appearance is independent per component. Regional vectors remain static.

The expanded Stage 22 checks passed **67 background/34 viewport groups**, including
pixel readback, actual Timeline playback, native/SPH coexistence, cleanup and
trusted reopen. Particle readers/refinements, Stage 19 persistence and the existing
SPH viewport check passed. Reports retain prior checks and the corrected float
comparison failure. The complete 120-entry suite was not rerun.
Source rebasing/ownership, figure export and prepared display-animation integration
remain future work. Heads can appear edge-on. Crossing lines lack mutual depth
writes. Full vector help remains a placeholder. The Stage 23 default change passed
129 checks across three background entries. No new demos or GUI reviews were
produced. Await Rhys's next scope.

## Phase 4 isolated particle investigation

[Initial study](phase4-particles/README.md),
[switching/mixed follow-up](phase4-particles/round2/README.md) and
[vectors](phase4-particles/vectors/README.md) retain timings, demos and checks.
The ceiling is one million logical particles. Do not update inactive alternatives.
Native ghosting remains unisolated. Real SPH, other GPUs and long playback remain
untested. Responsive SPH takes priority over transparent-FITS interleaving.
Count controls await Phase 5. Subsequent scope remains in the feature report.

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

Projects own immutable `Assets/` exports. The disposable index owns no images.
`viewer/work_paths.py` defaults to `../User Stuff/Testing/`, overridden with
`FRELLED_WORK_DIR`. Close workers before clearing Testing and retain wanted projects
elsewhere. Scripted saves use `viewer.saving.save_project`. Save As copies managed
assets and preserves the original. Relative paths support relocation.
FITS/installation dependencies remain external. Unmaintained historical checks
still need path adaptation. The earlier suite restoration shortened Mbspect's
temporary hard-link name to avoid a confirmed Windows path-length failure.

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
