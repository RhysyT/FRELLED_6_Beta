# Current handoff — 2026-10-20

## Current scope and next action

Phase 2 and the Phase 3
[project-owned assets](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md) are accepted.
Work remains local on `phase3-project-assets`, with no Phase 3 push.
`phase3-project-assets-v1` retains the storage baseline. Main and
`phase-2-complete` are backed up to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6).
Stages 11-14, ordinary Region clip and its projection-cache refinement are
accepted, including live clipping parameter updates during transforms.
Stage 15 advanced cameras/turntables is accepted following Rhys's normal-viewer
review on 20 October 2026, confirming improved rendering times and resolved
clipping. Final tooltip wording is applied. Next is Stage 16 in a new conversation,
with scope to be supplied by Rhys. Cache-management UI remains unimplemented.

## Stage 15 advanced cameras and animation

[Camera controls and turntables](../FRELLED%206/docs/FIGURES_STAGE15.md) uses
`viewer/camera_animation.py`, `animation_recording.py`, `animation_encode.py`
and the shared figure capture path. **Figure setup**
replaces the Save image panel name. Its region-owned cameras support altitude,
azimuth, target coordinates, distance and orthographic/perspective modes.
Perspective starts at 50 degrees. Both modes retain their FOV and support Auto.

Frames/turn defaults to zero. Positive N gives a turn from frame 1 to N+1.
Azimuth follows the frame. Position controls are locked except Distance.
Timeline view has 10% padding. In 2D the available interval covers the longer of
rotation and maximum projection coverage, retaining the last slice when needed.
Disabling rotation restores ordinary ranges. Start/End are inclusive recording limits.
PNG/JPEG capture runs between UI events. MP4 stages temporary PNGs then encodes
through a hidden Blender worker with Perceptually Lossless/Slowest settings.
Cancel stops capture/encoding and restores state. An existing movie is retained
until successful replacement. Movie location shows its default Movies path.

Clipping includes padded region/whole-cube bounds according to Clip FITS, plus
visible axes/labels and camera distance. Extreme ranges still cause errors.
Animation uses 16 samples when the viewport is unlimited. Stills retain at least
64. Full M33 1000×800 tests measured about 0.2 s/frame after setup. Console timings
separate preparation, drawing, writing and encoding. Long recordings remain
unbenchmarked. Help is a PLACEHOLDER.

## Stage 14 figures and region clipping

[Figure cameras and export](../FRELLED%206/docs/FIGURES_STAGE14.md) uses
`figure_export.py`, `figure_capture.py`, `figure_preview.py` and
`legend_typography.py` under `viewer/`. Each region owns a camera
retaining FOV, dimensions and format. Auto fits visible axes/bars, ignoring
annotations. Cameras can show in yellow for expert editing.

Title size/gap affect region axes and all three colour-bar families. Region
mapping > Axes > Text size works with bars even without region axes.
PNG, JPEG and raster EPS use antialiased viewport capture in Figures.
Clip FITS and Hide others default on. Clip FITS applies the 3D region box in
camera view/export. Hide others is export-only. Capture restores the live view.
Saves exclude transient masks.

Display controls has Show FITS and [Region clip](../FRELLED%206/docs/REGION_CLIP.md).
Region clip defaults off, requires one selected active region and saves with the
project. Camera clipping takes precedence. Visited projection masks remain cached.
Transforms update a tiny float image without recompiling graphs. Shared materials
prevent independent split-view clipping. Rhys will update help.

## Accepted figure foundations

[Stage 13](../FRELLED%206/docs/FIGURES_STAGE13.md), `region_figures.py`, provides
visibility management across region components.
[Stage 12](../FRELLED%206/docs/FIGURES_STAGE12.md), `region_annotations.py`,
provides eight region-owned annotation types. Scale 1.0 is the header beam size.
Both help pages remain placeholders.
[Stage 11](../FRELLED%206/docs/FIGURES_STAGE11.md), `figures.py`, provides
Screen/Print/Custom colours and packed fonts. Region axes have independent colours.
Grid and Selectable default off. Region mapping Select temporarily unlocks axes.

## Project storage

Each project owns `Assets/`, including cube PNGs, catalogue tables and survey
maps. Compatible exports are copied between projects without re-export.
Completed exports are immutable. The shared index contains only locations.
Deleting it cannot delete images. Local assets remain discoverable.

`viewer/work_paths.py` defaults disposable work to `../User Stuff/Testing/`,
optionally overridden with `FRELLED_WORK_DIR`. This holds jobs, the index and
automatic projects. Retain wanted projects elsewhere. Close Blender/workers before clearing Testing.
Original FITS and the external Python installation remain dependencies.

FRELLED Save/Save As keeps assets and managed analysis outputs with the project.
Save As copies project structure, preserving the original. Relative asset paths
support moving the whole folder. Launchers retain trusted startup and the session
2.7 keymap. Scripted saves must use `viewer.saving.save_project` to gather assets.

External FITS, Blender, notes and ignored work remain outside Git. Adapt
historical check paths before reuse. Retained development evidence is in Git.

## Accepted viewing and UI behaviour

Earlier stages and [Phase 2 UX refinements](../FRELLED%206/docs/PHASE2_UX_REFINEMENTS.md)
remain accepted. The empty template starts in Full data. Isosurfaces default to
Transparent, retaining saved Opaque settings.

## Help, project folders and analysis

Display and Analysis help reviews remain accepted, with reports in
[EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). One correction remains: move the
bounding-box sentence from Mask FITS to Make FITS. Native help keeps boxed `##`,
unboxed `###` and default-closed `####` headings. Unfinished sections retain
PLACEHOLDER text. Detailed opacity combinations remain deferred to phase 6.

Phase 3 extends [project-folder behaviour](../FRELLED%206/docs/PROJECT_FOLDER.md).
First-write analysis resumes after folder selection and cancels when dismissed.
`Regions/` and `Mbspect/` retain analysis products. Folder changes adopt assets
and route outputs. Save As copies managed products.

[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) supports Cubes, Arbitrary geometry and
editable voxel clouds, with automatic results and export. Limits remain in the report.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) retains isolated drafts
and atomic saves. Structural/scaling edits require confirmation. Coordinates need
Redraw and products need regeneration. [Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md)
retain settings, timestamps and accepted headers through region renaming/deletion.

## Checks and remaining limitations

Stage 15 refinements passed 18 integration, 27 GPU/cancellation and nine Timeline
UI assertions. Earlier Stage 15/14 regressions passed 30/17 and 18/21 assertions.
Configurations were isolated and
screenshots inspected. Earlier clipping/figure evidence remains in feature reports.
Projection orbiting is user-confirmed. The earlier timing fixture failed its
visible-data check, so no numerical speedup is claimed. Broad science/performance/
provider suites were not rerun.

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
