# Current handoff — 2026-11-03

## Current scope and next action

The [regression suite](REGRESSION_SUITE.md) has 139 entries (82 baseline scripts).
[Coverage/inventory](regression-suite/README.md) accounts for 293 baseline/401
current tools. Use the maintained runner.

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
Accepted Stage 24 refinements include [tracking](phase4-particles/stage24/tracking/README.md),
[adaptive clipping](phase4-particles/stage24/clipping/README.md),
[column opacity/log colour](phase4-particles/stage24/appearance/README.md),
[image particles/size defaults](phase4-particles/stage24/images/README.md) and
[particle display controls](phase4-particles/stage24/display-controls/README.md).
Counts are unrestricted, with GPU draws split at texture limits. Larger image
cubes were impractical. Future help should recommend particle voxels exceptionally,
with the practical particle limit awaiting the Millennium stress tests below.

[Stage 25 initial cleanup](phase4-particles/stage25/README.md) provides worker
reads, disabled loading controls, status/cancellation, tooltip/path hints and
Fly/Walk clipping protection. Rhys confirmed the disabled controls, tooltips and
flight-mode fix. [Minor refinements](phase4-particles/stage25/refinements/README.md),
now accepted by Rhys,
remove cancelled components, restore standard numeric fields after rejecting the
custom controls, move two Figure help icons into panel bodies, clear the active
object on A-key deselection, and default "Particle display" to collapsed.
[Particle animation](phase4-particles/stage25/animation/README.md) is under Rhys's
review. Opacity, RGB and size animate through GUI endpoints/display files. Fixed
choices use the end display. Particle time is independent of FITS slice time.
Particle-only preparation is supported. The GPU capture pass lacks native-scene
depth. The updated example is described below. Rhys's particle/vector help is
committed. The longer animation guide awaits his documentation pass.
[Camera/particle performance](phase4-particles/stage25/performance/README.md)
corrects repeated stationary-camera transform tags and reuses unchanged static/held
particle buffers while retaining per-frame source/appearance checks. In Rhys's
million-particle GADGET file, frame changes with redraw fell from about 260 ms to
40–60 ms. Rhys traced the GUI lag to oversized, overlapping particles. Reducing
their sizes restores responsiveness in both test files. No further GUI fix is requested.
The older "Render camera animation" now shares GPU/SPH capture with "Run animation"
(an additional bug fix explicitly authorised by Rhys). Focused regression and
actual render checks are recorded in the report. Rhys tried the
[float-buffer preview](phase4-particles/stage25/precision-preview/README.md) and
requested ["High precision"](phase4-particles/stage25/high-precision/README.md).
Rhys confirmed the toggle functions and responsive header alignment. The saved, scene-wide toggle
defaults off on the particle count row. Its header now expands with the available
width, keeping the help icon above "+" and the toggle aligned to the list edge.
It uses the requested tooltip and enables RGBA16F GPU particle
accumulation. No particle data repack occurs on switching. Export and normal FITS
rendering retain their preceding paths. Separate particle depth remains a mixed
native-scene limitation. Focused checks and UI screenshots are in the report.
[Particle recovery and Millennium tests](phase4-particles/stage25/millennium/README.md)
retain valid source data after appearance errors. Switching to Custom now
rebuilds without rereading and frames a newly chosen particle-only source on
recovery. Both smaller TOPCAT exports (2,763,275 rows) passed immediate recovery
checks. Five focused suite entries passed, including actual worker/GPU recovery
and existing appearance, image and cleanup checks. Rhys reports approximately
four-second FITS loading and smooth display of 9,925,229 particles. Requested
translated 2x/4x FITS tables (19,850,458/39,700,916 rows) were created beside his
source and verified value by value. Rhys confirms feasible loading of tens of
millions: even 40 million loaded in a few seconds, with reduced but usable FPS.
These are his manual observations, not automated benchmarks. The earlier
ten-million guidance is not an established rendering ceiling. Loading-speed
optimisation remains deferred.
[Particle data levels](phase4-particles/stage25/data-levels/README.md) now write
current-frame percentiles into Export data range, using the active component's
opacity column, then colour, then column 4 as fallbacks, per Rhys's choice.
This works independently of Enable display controls and retains its existing
cuts. With a loaded FITS volume, hiding all particle components restores the FITS
levels path. Four focused suite entries passed, including real FITS worker and
viewport checks. Rhys confirms this works nicely. He wrote/revised Particle
display help and the region-mapping vector entry, accepted the remaining wording,
and requested their commit. The redundant vector-anchor panel text was removed.
[Optional particle template setup](phase4-particles/stage25/template/README.md)
now adds `PARTICLE_FILE` (None by default) and one-time `PARTICLE_SETTINGS` for
one component. Direct setup accepts one FITS volume, one particle component or
both. Particle-only startup creates a wireframe framing region/camera and skips
the default FITS-opacity formula. Per-frame opacity/Custom RGB/size remain None
by default, following Rhys's edit. Fixed choices/readers/ranges, setup reuse,
GPU/Native/SPH renders and unchanged FITS-only startup passed the new standalone
check (20 assertions), alongside the existing particle-animation check.
Next: Rhys reviews the template extension, then completes animation documentation
and Stage 25/Phase 4 acceptance. Phase 4 remains open.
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

[Stage 17](stage17-refinements/README.md), [physical axes](physical-region-axes/README.md)
and [final Phase 3 checks](phase3-final/README.md) retain accepted axes/help behaviour.
Physical distances use manual values or positive D = cz/H0 (H0 71).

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
