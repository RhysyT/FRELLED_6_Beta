# Current handoff — 2026-10-19

## Current scope and next action

Phase 2 remains accepted. Rhys confirms the Phase 3
[project-owned assets and disposable export index](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md)
are functional. Work stays local on `phase3-project-assets`. The storage tag
`phase3-project-assets-v1` remains available. `main` and
`pre-phase3-project-assets` retain `45a6782`. Main and `phase-2-complete` are backed up to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6). No Phase 3 changes
were pushed. Stages 11, 12 and 13 are complete and accepted. Rhys reports that
Stage 13 works as intended. Stage 14 figure cameras/image export is implemented
and awaiting Rhys's visual acceptance. Next action: review its controls and
sample outputs, then supply the next bounded scope. Animations and
cache-management UI remain unimplemented.

## Stage 14 figure cameras and export

[Figure cameras and image export](../FRELLED%206/docs/FIGURES_STAGE14.md) lives in
`viewer/figure_export.py`. Save image follows Region/figure management. Image edit
is the brighter green first button. Each region owns one orthographic camera
with retained FOV, dimensions and format. Re-entering preserves camera settings.
FOV zero fits region bounds. Auto recentres and fits visible region axes and
colour bars with padding, ignoring annotations. Axes title size, title gap and
bottom/left numbering apply to all region axes. Numerical sizes remain separate.

PNG, JPEG and raster EPS/PostScript use viewport capture at exact pixel
dimensions, with automatic antialiasing and clean overlays. The native file
browser defaults to the project's Figures folder. Capture uses current scene
visibility, so use Focus on selected to isolate a region. Hidden cameras can be
revealed as yellow objects for expert editing. Clipping is automatic. Project
save/reopen and camera deletion Undo/Redo have been checked. Help remains a
PLACEHOLDER. The report links validation and visual evidence. No animation,
large-image performance or external PostScript-viewer checks were run.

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
Add preserves region selection. Colour/Scale affect matching types under one
region. Text entry affects new labels. Hide targets annotations, while
deactivation reveals all under one region. Delete targets selected annotations.
Packed fonts apply. Scale 1.0 is the header beam size. Beam geometry uses the
local sky Jacobian and is regenerated only by adding a new beam. The report
retains WCS/beam limits and validation. Help remains a PLACEHOLDER.

## Stage 11 figure display options

[Main display options](../FRELLED%206/docs/FIGURES_STAGE11.md), in
`viewer/figures.py`, provides Screen/Print/Custom colours and packed fonts for all
text. Region axes have independent colours. Save/Load retains five legacy fields
and ignores annotation rows. Relative filenames use the project folder. Grid and
Selectable default off. Region mapping Select temporarily unlocks axes until
deselection. The viewport grid theme is shared across windows. The feature report
retains validation and layout details.

## Project storage

Each project owns `Assets/`, including cube PNGs, catalogue tables and survey
maps. Compatible exports are copied between projects without re-export.
Completed exports are immutable. The shared index contains only locations.
Deleting it cannot delete images. Local assets remain discoverable.

`viewer/work_paths.py` defaults disposable work to `../User Stuff/Testing/`,
optionally overridden with `FRELLED_WORK_DIR`. This holds jobs, the index and
automatic projects. Retain wanted projects elsewhere. Close Blender/workers
before clearing Testing. Installation paths are rejected for output. Original
FITS and the external Python installation remain dependencies.

FRELLED Save/Save As keeps assets and managed analysis outputs with the project.
Save As outside the current project copies its structure and preserves the
original. Save Copy restores the live source project. Incremental naming remains
native. Saved asset references are relative and resolve on reopening or moving
the whole folder. Generated launchers retain trusted startup and the session
2.7 keymap. Scripted project saves must use `viewer.saving.save_project`; raw
Blender save operators do not gather companion files.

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

Stage 14 passed 18 integration and 21 GUI assertions, plus 109 Stage 11–13
regression assertions. Figures checks use isolated configuration. Detailed storage
checks remain in their reports. Broad science/performance/provider suites were not rerun.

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
