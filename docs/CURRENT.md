# Current handoff — 2026-10-18

## Current scope and next action

Phase 2 remains accepted. The first bounded Phase 3 change implements
[project-owned assets and the disposable export index](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md).
The active local branch is `phase3-project-assets`, with the implementation
milestone `phase3-project-assets-v1`. The preceding version remains on `main`
and `pre-phase3-project-assets` (`45a6782`). The earlier `phase-2-complete` tag
(`56d07b7`) and main are backed up to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6). This Phase 3 change is
local only. No broader Phase 3 features, cache-management UI or roadmap edits
were inferred. Next action is Rhys's review of this project workflow and an
explicit next scope.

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

The parent workspace retains this checkout, Blender and `User Stuff/` (notes,
FITS inputs, reference and backups). Rhys reviewed the previously unreadable
Mbspect test directories as disposable. Retained work/source evidence remains
in Git. Adapt historical checks' original path assumptions before reuse.
External FITS, notes and ignored work are outside the GitHub backup.

## Accepted viewing and UI behaviour

Stages 10, 10a, 10b and 10c, project folders and regional Sum flux remain accepted.
The [Phase 2 UX refinements](../FRELLED%206/docs/PHASE2_UX_REFINEMENTS.md) include
complete object-type grids, Timeline framing and stronger wire-region selection.
The empty template starts in Full data. Coordinate configuration, Query external
databases, FITS operations and Spectral analysis default closed. Saved viewers
retain their choices. Isosurfaces default to Transparent, while explicitly saved
Opaque settings remain valid.

The launcher enables trusted project startup and selects the bundled Blender 2.7
keymap for the session with preference autosaving disabled. The relocated launcher
accepts `FRELLED_BLENDER` or finds the external installation by relative path.
Saved-viewer launchers continue to delegate to the maintained launcher.

Complete object-type grids, descending multiplicative flux contours, expanded
2D Timeline framing and stronger wire-region selection remain accepted. Their
numerical/GUI evidence and inspected screenshots are retained in the Phase 2
feature report and historical work folders.

## Help, project folders and analysis

All Display and Analysis help reviews remain accepted. Feature reports are
linked in [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). Earlier pending-review statements
are historical. One help correction remains recorded: move the bounding-box
sentence from Mask FITS to Make FITS. This repository task did not edit help.
Native help keeps boxed `##`, unboxed `###` and default-closed `####` headings.
Unfinished sections retain PLACEHOLDER text. Detailed opacity combinations remain
deferred to phase 6.

The earlier [project-folder behaviour](../FRELLED%206/docs/PROJECT_FOLDER.md) is
extended by Phase 3. Loading display data can now create a disposable project
without prompting. First-write analysis setup still resumes after selection
and cancels when dismissed if no folder exists. Region histories/default exports
and flux reports use `Regions/`. Mbspect retains Results/Diagnostics under
`Mbspect/`, with standalone plots retained on project copy. Changing the defined
folder adopts loaded assets and routes future outputs. Earlier analysis products
stay put until a project Save As copies the managed structure.

[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) supports axis-aligned Cubes, evaluated
Arbitrary geometry using the legacy three-axis majority rule, and recalculation
from editable voxel clouds. Selection is preserved and the 1,000,000-vertex limit
remains. Flux results open automatically and export the displayed snapshot.
Beam normalisation uses positive BMAJ/BMIN and projection-plane pixel area.
Spectral widths use selected-convention channel boundaries. Missing/invalid beams
and BEAMS tables yield notes or unavailable corrections. Per-channel beams remain
unimplemented. Existing M33/NGC2903 numerical and GUI evidence is retained.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) isolates drafts until
Accept, persists source-specific overlays and saves headers atomically without
changing payload. Structural/scaling edits require confirmation. Coordinates
need Redraw and affected products need regeneration. [Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md)
retain timestamps, settings and accepted headers. Renaming/deleting regions keeps
history. Corrupt histories are retained with a warning.

## Checks and remaining limitations

The Phase 3 report links 34 integration, 10 storage-edge and 5 GUI assertions
(all passed), plus inspected screenshots. Checks include actual export workers and PNG pixel values,
cross-project reuse, deletion of source projects and the entire scratch root,
retained multi-volume reopen and texture decoding, Save Copy, project movement,
real Quick Mbspect output copying, conflict protection, native incremental saves,
partial/stale export discovery and supplied M33 sparse loading. GUI checks open
the kept viewer, cancel Save As and execute an independent project save through
the actual file browser. Isolated configuration/temp paths preserve normal user
preferences. No broad science-parity, performance or live-provider suite was
rerun. One-time repository snapshot audits remain historical setup evidence.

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
