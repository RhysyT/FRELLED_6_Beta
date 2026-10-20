# Current handoff — 2026-10-20

## Current scope and next action

Phase 2 and the Phase 3
[project-owned assets](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md) are accepted.
Work remains local on `phase3-project-assets`, with no Phase 3 push.
`phase3-project-assets-v1` retains the storage baseline. Main and
`phase-2-complete` are backed up to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6).
Stages 11-14, ordinary Region clip and its projection-cache refinement are
accepted. Live clipping parameter updates await review. Next action: check region
movement, resizing and rotation with clipping, then supply the next bounded scope.
Animations and cache-management UI remain unimplemented.

## Stage 14 figures and region clipping

[Figure cameras and export](../FRELLED%206/docs/FIGURES_STAGE14.md) uses
`figure_export.py`, `figure_capture.py`, `figure_preview.py` and
`legend_typography.py` under `viewer/`. Each region owns an orthographic camera
retaining FOV, dimensions and format. Auto fits visible axes/bars, ignoring
annotations. Cameras can show in yellow for expert editing.

Title size/gap affect region axes and all three colour-bar families. Region
mapping > Axes > Text size works with bars even without region axes.
PNG, JPEG and raster EPS use viewport capture with automatic antialiasing.
The browser defaults to the project's Figures folder. Per-camera Clip FITS and
Hide others default on. Clip FITS applies the full 3D region box in camera view
and export. Hide others is export-only. Capture restores the live view after
success/failure. Saves exclude transient masks and their parameter image.

Display controls has Show FITS and [Region clip](../FRELLED%206/docs/REGION_CLIP.md).
Region clip defaults off and clips ordinary views to the single selected, active
region's 3D box. Invalid/multiple selection releases clipping. Camera Clip FITS
takes precedence in camera view. The checkbox saves with the project. Visited
projection masks remain attached, preserving their cache. Transforms now update
a 4-by-1 float image instead of shader constants, keeping clipping live without
recompiling graphs. Large-cube transform responsiveness awaits review.
Shared materials prevent independent split-view clipping. Rhys will update help.

## Stage 13 region/figure management

[Region/figure management](../FRELLED%206/docs/FIGURES_STAGE13.md), in
`viewer/region_figures.py`, provides Focus on selected, Hide this one and Reveal
everything for all region components. Owner visibility gates cover all components.
Reveal clears individual hide switches. Automatic slice filtering, opacity
clipping and colour-bar precedence remain.
Save/reopen and Undo/Redo passed. Help is a PLACEHOLDER. Accepted 19 October 2026.

## Stage 12 region annotations

[Region annotations](../FRELLED%206/docs/FIGURES_STAGE12.md), in
`viewer/region_annotations.py`, provides eight selectable, region-owned types.
Add preserves selection. Colour/Scale target matching types under one region.
Scale 1.0 is the header beam size. The report retains control semantics,
WCS/beam limits and validation. Help remains a PLACEHOLDER.

## Stage 11 figure display options

[Main display options](../FRELLED%206/docs/FIGURES_STAGE11.md), in
`viewer/figures.py`, provides Screen/Print/Custom colours and packed fonts for all
text. Region axes have independent colours. Grid and Selectable default off.
Region mapping Select temporarily unlocks axes until deselection. The report
retains settings-file semantics, shared-theme limits and validation.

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

Stages 10, 10a, 10b and 10c, project folders and regional Sum flux remain accepted.
The [Phase 2 UX refinements](../FRELLED%206/docs/PHASE2_UX_REFINEMENTS.md) include
complete object-type grids, Timeline framing and stronger wire-region selection.
The empty template starts in Full data. Coordinate configuration, Query external
databases, FITS operations and Spectral analysis default closed. Saved viewers
retain their choices. Isosurfaces default to Transparent, while explicitly saved
Opaque settings remain valid.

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

The live clipping refinement passed six transform and four projection-cache
assertions. Camera/ordinary integration checks passed 16 and 15 assertions.
Nine transform image comparisons, 12 camera-preview checks and six ordinary-view
GPU checks passed. Earlier Stage 14/figure validation remains in feature reports.
Checks use isolated configuration, with screenshots inspected. The earlier timing
fixture failed its visible-data check, so no numerical speedup is claimed.
Projection orbiting is now user-confirmed. Large-cube transform responsiveness
awaits review. Broad science/performance/provider suites were not rerun.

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
