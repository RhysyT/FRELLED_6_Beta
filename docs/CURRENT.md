# Current handoff — 2026-10-19

## Current scope and next action

Phase 2 remains accepted. Rhys confirms the Phase 3
[project-owned assets and disposable export index](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md)
are functional. Work stays local on `phase3-project-assets`. The storage tag
`phase3-project-assets-v1` remains available. `main` and
`pre-phase3-project-assets` retain `45a6782`. Main and `phase-2-complete` are backed up to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6). No Phase 3 changes
were pushed. Rhys accepted Stage 11 subject to two final cosmetic corrections,
now applied and visually checked. Stage 11 is complete. Await the next requested
scope.
Later Figures panels, animations and cache-management UI remain outside scope.

## Stage 11 figure display options

[Main display options](../FRELLED%206/docs/FIGURES_STAGE11.md) is implemented
under **FITS Figures**, below **FITS Analysis** on the left. `viewer/figures.py`
owns scene settings and operators. Save, Load and file selection share one row.
Selectable is beside the Axes dropdown in Region mapping. Main axes colour is
beside Hide in Coordinate configuration. The font browser's right edge aligns
with the background colour picker, followed by the current font label. The
preset tooltip shows its header and selected option only. Screen/Print choose black/white backgrounds
and white/black main axes. Custom restores the last user colours. Colour edits
and loading settings select Custom. Region axes retain their independent colour.
Background shaders preserve the previous illumination on non-camera rays.

Save/Load stores five legacy-compatible text fields: three colours, grid
visibility and regional axes selectability. Old annotation fields are ignored.
Loading validates all fields before applying changes. Relative filenames use
the project folder. The font entry/browser applies a packed font to existing and new
text, including regenerated main and region axes. The blend retains all settings
and the custom snapshot. Fonts are outside the display settings text format.

Grid and Selectable default off. Blender's selection lock also blocks scripted
selection, so **Select** in **Region mapping** temporarily unlocks chosen axes.
Deselecting them restores the mouse lock through runtime polling. The native
grid is a viewport guide, and its theme colour is shared by simultaneous Blender
windows. Original checks passed 33 integration and 10 GUI assertions. The layout
revision passed six focused checks, with four GUI checks and inspected panels
and tooltip. Font entry migration and packed-font Save As/reopen are included.
The final font alignment and selected-option tooltip were visually checked.
Details and limits are in the feature report.

## Project storage

Each project owns `Assets/`, including its cube PNGs, catalogue tables and survey
maps. Compatible exports found elsewhere are copied into the receiving project
without re-export. Completed exports are immutable. The shared index contains
only locations. Deleting it cannot delete project images. Local assets remain
discoverable and rebuild index entries when used.

`viewer/work_paths.py` defaults disposable work to `../User Stuff/Testing/`,
optionally overridden with `FRELLED_WORK_DIR`. This holds job files, the index
and automatically created ordinary projects when display data is loaded without
a selected folder. Retain wanted projects elsewhere, for example
`../User Stuff/Projects/M33/`. Close Blender/workers before clearing Testing.
Installation paths are rejected for project and scratch output. Original FITS
and the shared external Python installation remain dependencies.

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
with preference autosaving disabled. It accepts `FRELLED_BLENDER` or finds the
external installation by relative path. Saved launchers delegate to it.

## Help, project folders and analysis

All Display and Analysis help reviews remain accepted. Feature reports are
linked in [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). Earlier pending-review statements
are historical. One help correction remains recorded: move the bounding-box
sentence from Mask FITS to Make FITS.
Native help keeps boxed `##`, unboxed `###` and default-closed `####` headings.
Unfinished sections retain PLACEHOLDER text. Detailed opacity combinations remain
deferred to phase 6.

The earlier [project-folder behaviour](../FRELLED%206/docs/PROJECT_FOLDER.md) is
extended by Phase 3. Display imports can create disposable projects. First-write
analysis setup resumes after folder selection and cancels when dismissed without
one. `Regions/` and `Mbspect/` retain their analysis products. Folder changes
adopt assets and route future outputs. Save As copies managed earlier products.

[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) supports Cubes, Arbitrary geometry and
editable voxel clouds, with automatic results and export. The feature report
retains numerical validation, the vertex limit and beam/spectral limitations.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) retains isolated drafts,
accepted overlays and atomic saves. Structural/scaling edits require confirmation.
Coordinates need Redraw and affected products need regeneration.
[Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md) retain timestamps,
settings and accepted headers through region renaming/deletion.

## Checks and remaining limitations

The storage report retains 34 integration, 10 storage-edge and 5 GUI assertions,
all passed, with screenshots. It covers actual workers, PNG values, reuse,
save/copy/movement, scratch deletion, Mbspect copying and real Save As browser
operations. Stage 11 validation is recorded above. Checks use isolated
configuration. Broad science/performance/provider suites were not rerun.
Repository snapshot audits remain historical setup evidence.

Coordinates/Navigation use the right TOOLS region (N), other panels the left UI
region (T). Older viewers may need wider regions. Navigation Auto starts off,
slice locking takes precedence, and the first axes redraw after changing
Analysis FITS preserves an existing XY layout. Selection outlines remain enabled.
Scientific operations remain synchronous after busy controls paint. Split views
cannot clip independently. The 15-field region format remains. Baseline masks do
not exclude FITS voxels. Pre-Hanning records earlier smoothing without resampling.
Existing WCS/beam/library and position-fit uncertainty limits remain documented.
Regional Sum flux Alt+B still lacks separate GUI verification. Project copying
uses ordinary files and can duplicate storage. Arbitrary user-added Blender
resources are not automatically gathered. Completed-source installations and
FITS inputs are not bundled into saved projects.
