# Current handoff — 2026-10-19

## Current scope and next action

Phase 2 remains accepted. Rhys confirms the Phase 3
[project-owned assets and disposable export index](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md)
are functional. Work stays local on `phase3-project-assets`. The storage tag
`phase3-project-assets-v1` remains available. `main` and
`pre-phase3-project-assets` retain `45a6782`. Main and `phase-2-complete` are backed up to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6). No Phase 3 changes
were pushed. Stages 11, 12 and 13 are complete and accepted. Rhys reports that
Stage 13 works as intended. Next action: begin Stage 14 in a user-initiated new
conversation, with scope supplied there. Later Figures panels, animations and
cache-management UI have not been implemented by this task.

## Stage 13 region/figure management

[Region/figure management](../FRELLED%206/docs/FIGURES_STAGE13.md) follows Region
annotations in FITS Figures. `viewer/region_figures.py` owns Focus on selected,
Hide this one and Reveal everything, with the verbatim legacy tooltips. A
persistent region flag is honoured by component visibility functions in both
viewport and renders. Coverage includes all maps, annotations, axes, colour bars,
flux clouds and catalogue markers/labels. Individual controls cannot bypass a
hidden owner. Reveal clears individual hide switches. Focus/Hide accept multiple
regions and do nothing without selected regions. Reveal needs no selection.

Rhys chose to retain automatic slice filtering. Opacity clipping, catalogue
suppression and normal colour-bar precedence also remain. Main axes labels update
when bars are hidden or revealed. Earlier annotation visibility is migrated, and
Hide/Focus persist on save/reopen. Help is a routed PLACEHOLDER. Validation passed
33 integration, eight GUI and 43 Stage 12 regression assertions. Panel screenshots,
rendered visibility and Undo/Redo were checked. Rhys accepted Stage 13 on 19 October 2026.

## Stage 12 region annotations

[Region annotations](../FRELLED%206/docs/FIGURES_STAGE12.md), in
`viewer/region_annotations.py`, provides all eight types. Add requires one selected
region and preserves selection. Annotations remain selectable and are removed
with their owner. Colour/Scale edits affect matching types under one selected
region. Scale 1.0 is the header beam size. Text entry affects new labels only.
Hide targets annotations, while deactivation reveals all under one region.
Delete targets selected annotations. Packed Figures fonts apply. Add uses the
standard brighter green emphasis.

Beam conversion uses BMAJ/BMIN/BPA and the local sky Jacobian, accounting for
unequal, reversed and rotated pixels. One available axis gives a circular sky
beam. Missing sizes or unusable WCS prevents creation. Beam line prefers the major axis.
Geometry is a snapshot, regenerated only by adding a new beam. Help remains a
PLACEHOLDER. The feature report retains validation and limits.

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

The launcher enables trusted startup and the session-only Blender 2.7 keymap,
with preference autosaving disabled. It accepts `FRELLED_BLENDER` or a relative
external installation. Saved launchers delegate to it.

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
editable voxel clouds, with automatic results and export. The feature report
retains numerical validation, the vertex limit and beam/spectral limitations.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) retains isolated drafts,
accepted overlays and atomic saves. Structural/scaling edits require confirmation.
Coordinates need Redraw and affected products need regeneration.
[Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md) retain timestamps,
settings and accepted headers through region renaming/deletion.

## Checks and remaining limitations

Storage validation and historical snapshot audits remain in their reports.
Figures checks use isolated configuration. Broad science/performance/provider
suites were not rerun.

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
