# Current handoff — 2026-11-02

## Current scope and next action

The [regression suite](REGRESSION_SUITE.md) retains its 118-entry run/eight-entry
GUI recheck. The selection has 129 entries (82 baseline scripts).
[Coverage/inventory](regression-suite/README.md) records all 293 baseline/392
current tools, manual utilities and exclusions. Use the maintained runner.

Phase 3 is accepted and backed up as `phase-3-complete`. Development remains on
`phase3-project-assets`; `main` retains Phase 2. See [LOCAL_GIT.md](LOCAL_GIT.md).
Stages 18–21 are complete per Rhys. [Stage 21 fuzzy particles](phase4-particles/stage21/README.md)
provides diffuse GPU halos sharing Stage 20's readers and appearance controls.
Rhys accepted [Stage 22 vectors](phase4-particles/stage22/refinements/README.md),
the [Custom size default](phase4-particles/stage23/README.md) and
[Stage 23 M33 integration](phase4-particles/stage23/integration/README.md).
FITS occlusion for both particle methods remains a low-priority limitation recorded
by Rhys.
[Stage 24](phase4-particles/stage24/README.md) is accepted as complete by Rhys.
It provides GADGET FITS conversion and real-data particle refinements.
Rhys reports encouraging GADGET/gf results and adapted the guide to SWIFT gas.
h5py 3.16.0 is installed in development Blender. The
[HDF5 conversion guide](../FRELLED%206/docs/guides/HDF5_PARTICLE_CONVERSION.md)
passed executable examples on GADGET and SWIFT. Release dependency bundling awaits.
[Particle tracking](phase4-particles/stage24/tracking/README.md) supplies median
targets, initial 90% framing and optional region-camera targeting.
[Adaptive clipping](phase4-particles/stage24/clipping/README.md) is accepted with
GADGET/M33. Bounds set far clipping, and zoom scales near clipping.
[Column opacity/log colour](phase4-particles/stage24/appearance/README.md) provides
independent per-frame 0–1 mappings, multipliers and FITS-style logs.
[Image particles and size defaults](phase4-particles/stage24/images/README.md)
provide finite voxel centres and smoothing-header/four-column size defaults.
Counts are unrestricted, with GPU draws split at texture limits. Rhys obtained
a usable M33 display with careful settings. Larger cubes were impractical.
[Particle display controls](phase4-particles/stage24/display-controls/README.md)
target the active enabled component's saved transfers. FITS-only controls are
disabled there. Custom values remain available. Future help should recommend FITS particle voxels only
exceptionally, with roughly 10 million particles as a system-dependent practical
limit, not an enforced ceiling.

[Stage 25 initial cleanup](phase4-particles/stage25/README.md) provides worker
reads, disabled loading controls, status/cancellation, tooltip/path hints and
Fly/Walk clipping protection. Rhys confirmed the disabled controls, tooltips and
flight-mode fix. [Minor refinements](phase4-particles/stage25/refinements/README.md)
remove cancelled components, restore standard numeric fields after rejecting the
custom controls, move two Figure help icons into panel bodies, clear the active
object on A-key deselection, and default "Particle display" to collapsed.
Three focused entries passed, including 20 background/20 viewport assertions and
34 existing display-control checks. Actual native-field typing and A-key events
were checked. Only M33 was used as a FITS input. Next: review these refinements.
Rhys will assign the remaining significant feature and documentation separately.
Phase 4 is not yet marked complete.
The maintained template/launchers are unchanged. Cache UI is unimplemented.
[Pre-investigation handoff](CURRENT_ARCHIVE_2026-10-24_PHASE3.md).

## Particle and vector implementation

`viewer/particles.py` supplies the panel. `particle_io.py`, `particle_runtime.py`
and `particle_render.py` own readers and rendering. `particle_tracking.py` owns
tracking empties. Sources remain external. GPU styles share a renderer. Native
N-body builds on demand and retains selectable objects.

[Stage 20](phase4-particles/stage20/README.md) reads text/FITS scalar tables.
Single tables have constant counts, Sequence permits changing counts. Gaps hold the
preceding frame with a warning. Static numeric suffixes include frame 0. New
sources use the size defaults above. Saved column choices and time survive reopening.
Coordinates map `(x,z*stretch,y)`, with stretch 1 without FITS. Radii remain round.

[SPH](phase4-particles/stage21/README.md) uses outer support radii, smoothstep
fading and additive overlaps. Sharp GPU particles draw first for depth. These
visual kernels are not density maps. Both particle methods lack FITS occlusion.

[Vectors](phase4-particles/stage22/README.md) use x,y,z,dx,dy,dz in columns 1–6.
Regional vectors retain filtered static snapshots. Anchors include boundaries,
but outside anchors are excluded. Region/source edits require regeneration.
[Component vectors](phase4-particles/stage22/refinements/README.md) share current
frames, visibility and animation, with independent appearance. Missing vector
columns leave valid particles visible. Undo/reopen and region histories persist.

Stage 22's report retains 67 background/34 viewport groups and limitations.
Source rebasing/ownership, figure export and prepared display-animation integration
remain future work. Arrowheads can appear edge-on. Crossing lines lack mutual
depth writes. Particle/vector help remains a placeholder.

[Stage 23](phase4-particles/stage23/integration/README.md) retains M33 grids,
coordinate/stretch checks and reopen evidence. Its saved fixtures remain under
`../User Stuff/Testing/Stage23 FITS particles/`. Templates/launchers are unchanged.

## Phase 4 isolated particle investigation

[Initial](phase4-particles/README.md), [mixed](phase4-particles/round2/README.md) and
[vector](phase4-particles/vectors/README.md) retain historical studies.
Do not update inactive alternatives. Native ghosting, real SPH, other GPUs and
long playback remain unisolated/untested.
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
Analysis operations remain synchronous after busy controls paint. Particle reads
use a worker. Split views
cannot clip independently. The 15-field region format remains. Baseline masks do
not exclude FITS voxels. Pre-Hanning records earlier smoothing without resampling.
Existing WCS/beam/library and position-fit uncertainty limits remain documented.
Regional Sum flux Alt+B still lacks separate GUI verification. Project copying
uses ordinary files and can duplicate storage. Arbitrary user-added Blender
resources are not automatically gathered. Completed-source installations and
FITS inputs are not bundled into saved projects.
