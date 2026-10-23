# Current handoff — 2026-10-23

## Current scope and next action

Phase 2 and Phase 3 [project-owned assets](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md)
are accepted. Work remains local on `phase3-project-assets`, with no Phase 3 push.
`phase3-project-assets-v1` retains the storage baseline. Stages 11-14 and Region
clip are accepted. Backup details remain in [LOCAL_GIT.md](LOCAL_GIT.md).
Stages 15 and 16 are accepted. Rhys declared Stage 16 complete after reviewing
the scripted animation workflows and revising the guide and template comments.
The guide now lives in `FRELLED 6/docs/guides/`. The template uses `MAP_TYPE`
for its FITS-only map selection. Rhys plans a new conversation for Stage 17.
Cache UI remains unimplemented.
Do not begin another roadmap stage without an assignment.

## Stage 16 display animation

[Display animation and scripting](../FRELLED%206/docs/FIGURES_STAGE16.md) uses
`viewer/display_animation.py`, its setup/frame/worker modules and `frelled_animation/`.
GUI endpoints, Prepare/Run and Cancel retain independent animation/slice time.

Packages in project `Animations/` share assets and copy/rebase with saves.
Endpoint/option changes require preparation again. Run uses the current camera
path (MP4 becomes PNG). Cancel retains images. Compatible PNGs are reused.
Transient exports are removed between frames. Opening never renders.

Display/export bounds, stretch, heightfield scale, background, camera and one
region/map family interpolate. Other settings use end values. Scientific changes
regenerate maps, clearing empty levels. FITS sequences require matching grids,
calibration and sampling. Linked Analysis follows with header overlays. Windows
and a graphics-capable Blender session are required.

Show FITS retains GPU textures. Frames/s defaults to 25.
New version 2 packages use equal ratios for log-selected display/map limits and
Multiply contour/surface levels and factors. Rhys selected linear paths at zero
or sign changes. Version 1 retains linear curves. Prepare again to upgrade.
Prepare writes `Animations/RunStandaloneAnimation_UID_YYYY-MM-DD.txt`, containing
date/time, endpoints and a PowerShell command. It travels with Save Copy but its
recorded paths need editing after relocation. Item is left alone at Rhys's request.

[Custom display files](../FRELLED%206/docs/guides/ANIMATION_DISPLAY_FILES.md) add readable
text/JSON inputs through existing overrides/sequences. All frames are required.
Missing values retain prepared curves. Fixed choices come from the setup.
Explicit camera poses replace turns. Without camera assignments, fixed matrices
are retained. File edits require preparation again. Input snapshots are retained.
Templates under `FRELLED 6/examples/` are `animate_display.py` and the retained
`animate_display_endpoints.py`.
[Endpoint parameters](../FRELLED%206/docs/ANIMATION_ENDPOINT_PARAMETERS.md) lists
controls/precedence. `SETUP_ANIMATION = None` creates WholeCube/camera from FITS,
with initial display/map/camera and output settings. A sibling `...Setup` package
persists between write/render. Changed startup settings/source identity require
a new name. Direct render of independent files and prepared-GUI startup both work.

## Stage 15 advanced cameras and animation

[Camera controls and turntables](../FRELLED%206/docs/FIGURES_STAGE15.md) covers
camera controls, recording and encoding.
Region cameras retain both FOVs. N Frames/turn gives a turn from 1 to N+1.
The padded Timeline holds final slices. Start/End are inclusive. PNG/JPEG and
cancellable MP4 restore state. Padded clipping includes labels. Unlimited
sampling becomes 16 for animation. Long recordings remain unbenchmarked.

## Stage 14 figures and region clipping

[Figure cameras/export](../FRELLED%206/docs/FIGURES_STAGE14.md) covers cameras,
capture, preview and legend typography.
Region cameras retain framing and output settings. Auto includes axes/bars.
PNG/JPEG/raster EPS use antialiased capture. Clip FITS and Hide others default on.
Capture restores the view. Saves exclude transient masks. Typography details remain
in the report.

Display controls has Show FITS and [Region clip](../FRELLED%206/docs/REGION_CLIP.md).
Region clip defaults off, requires one selected active region and saves normally.
Camera clipping takes precedence. Masks stay cached across projections. Transforms
avoid graph recompilation. Split views cannot clip independently. Rhys will update help.

## Accepted figure foundations

[Stage 13](../FRELLED%206/docs/FIGURES_STAGE13.md) manages component visibility.
[Stage 12](../FRELLED%206/docs/FIGURES_STAGE12.md) provides eight annotation types.
Scale 1.0 is the header beam size. Both help pages remain placeholders.
[Stage 11](../FRELLED%206/docs/FIGURES_STAGE11.md), `figures.py`, provides
Screen/Print/Custom colours and packed fonts. Region axes have independent colours.
Grid and Selectable default off. Region mapping Select temporarily unlocks axes.

## Project storage

Projects own immutable `Assets/` exports. Compatible exports copy between projects.
The disposable index owns no images. Local assets remain discoverable without it.
`viewer/work_paths.py` defaults jobs/index/automatic projects to
`../User Stuff/Testing/`, overridden with `FRELLED_WORK_DIR`. Retain wanted projects
elsewhere and close workers before clearing Testing. Scripted saves must use
`viewer.saving.save_project`. Save As copies managed outputs/assets and preserves
the original. Relative references support relocation. Launchers retain trusted
startup and the session 2.7 keymap. FITS/installation dependencies remain external.
Historical checks need path adaptation. Retained evidence is in Git.

## Accepted viewing and UI behaviour

Earlier stages and [Phase 2 UX refinements](../FRELLED%206/docs/PHASE2_UX_REFINEMENTS.md)
remain accepted. The template starts in Full data. New isosurfaces default to Transparent.

## Help, project folders and analysis

Help reviews remain accepted ([evidence](EVIDENCE_INDEX.md)). Move the bounding-box
sentence from Mask FITS to Make FITS. Native help keeps boxed `##`, unboxed `###`
and default-closed `####`. Unfinished sections retain PLACEHOLDER text.

Phase 3 [project folders](../FRELLED%206/docs/PROJECT_FOLDER.md) retain analysis in
`Regions/` and `Mbspect/`. First-write analysis resumes after folder selection.
Folder changes adopt assets. Save As copies managed products.

[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) supports Cubes, Arbitrary geometry and
editable voxel clouds, with automatic results and export. Limits remain in the report.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) retains isolated drafts
and atomic saves. Structural/scaling edits require confirmation. Coordinates need
Redraw and products need regeneration. [Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md)
retain settings, timestamps and accepted headers through region renaming/deletion.

## Checks and remaining limitations

M33 refinements passed 18 assertions. Stage 14/15 integration/GPU regressions
passed 18/21 and 30/17. Interpolation/instructions passed 52 assertions and three
frames from pasted PowerShell. Eight native Prepare/panel/copy checks passed.
Custom files passed 45 assertions and rendered three changing FITS/surface frames
plus one copied-package frame. FITS-only startup passed 27 assertions and rendered
eight JPEG/PNG frames across write/render, direct JSON/2D-map and prepared-GUI
routes. Both used a retained 6×10×12 fixture. Configurations
were isolated. Selected images/panels were inspected. Reports retain detail.
Projection orbiting is user-confirmed. No numerical orbit speedup is claimed.
Broad science/performance/provider suites were not rerun.
The final guide/template review checked descriptions against the implementation.
Python syntax and executable comparisons against the template backup confirmed
the reviewed functions, after repairing an accidentally split return statement.
No new Blender rendering checks were run for these documentation edits.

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
