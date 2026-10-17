# Current handoff — 2026-10-17

## Current scope and next action

Stages 10, 10a, 10b and 10c and regional Sum flux remain accepted. Project folders
have focused API/GUI validation. The requested [phase 2 UX refinements](../FRELLED%206/docs/PHASE2_UX_REFINEMENTS.md)
and the object-type grid, Timeline framing and stronger wire-region selection
are accepted. Rhys confirmed that the wire highlighting improves clarity and
will start a new conversation for final phase 2 completion. Await that scope;
do not infer further implementation or release work. Broader cleanup and Git/GitHub
work remain separate scope. Neither roadmap was edited. External source is authoritative.

The empty viewer starts in "Full data". Coordinate configuration, Query external
databases, FITS operations and Spectral analysis default closed. The template
stores these defaults; its previous version is preserved in the phase 2 evidence.
Saved viewers retain their panel/shading choices. Isosurfaces default to Transparent,
including native reset-to-default; explicit saved Opaque settings remain valid.

The maintained launcher selects the bundled Blender 2.7 keymap for the session
with preference autosaving disabled. Generated reopen launchers delegate to it.
Spectral analysis has "Manual" beside help, linking the ATNF MIRIAD User Guide.
The initial "Select regions..." status is omitted, while real job statuses remain.
The object-type picker shows all 31 NED/20 SIMBAD types in three/two columns
without scrolling, replacing the "more matches" instruction. Basic categories
use one column. Search narrows classifications by name/code. Six checks and
inspected screenshots are in `FRELLED 6/work/object-type-grid/`.
Descending multiplicative flux contours now allow positive
Minimum > Maximum with 0 < Factor < 1. Actual/Normalised values, colours and
legends were checked. Linear and isosurface level rules remain unchanged.

XY/XZ/ZY now frame the 2D Timeline from −0.1N to 1.1N for the available slice
count, including sparse data and the actual plane retained by heightfield locking.
Playback bounds stay 1 to N. Remembered slices, Ortho and 3D behaviour are retained.
The 27 checks and inspected screenshots are in `FRELLED 6/work/timeline-views/`.

`viewer/region_selection.py` highlights all edges of selected wire regions in
orange (2 UI pixels), with the active region brighter and thicker (3 UI pixels).
It preserves region colours and meshes, follows visibility and Alt+B clipping,
and defers to native selection in Edit mode and Solid region display. The new
draw handler is registered with the viewer. Twenty-five GUI assertions and
inspection of all six primitive shapes passed, including native selection,
undo/redo and save/reopen. Evidence: `FRELLED 6/work/wire-selection/`.

Initial evidence: `FRELLED 6/work/phase2-ux/`. GUI checks used isolated configurations.
The [pre-UX handoff](CURRENT_ARCHIVE_2026-10-17_PRE_UX.md) and feature report retain
earlier details. No broad scientific suites were rerun for these UI changes.

## Help and accepted wording

All Display help and the Files/Region Setup, Mapping, Coordinate configuration,
Navigation, Basic Queries, FITS operations and Spectral analysis reviews remain
accepted. Feature review reports are linked in [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md).
Earlier findings are historical, not open acceptance checklists. Rhys accepts
concise Posfit tolerance, retained query HTML/shared-settings wording and deliberate
coordinate/navigation omissions. The remaining help correction is to move the
bounding-box sentence from Mask FITS to Make FITS. Masking tests region shape
membership. The UX refinement did not edit help content.

[Native help headings](../FRELLED%206/docs/HELP_HEADINGS.md) retain boxed `##`,
always-visible unboxed `###` and default-closed `####`. Existing Markdown requires
no conversion. Its 22 background and 27 GUI assertions remain recorded. Detailed
opacity combinations remain deferred to phase 6. Single-file 2D "Different"
switches colour ranges without independent transparency. Mapping's peak-noise
wording means display clipping. Concise renzogram wording and "AWAITING PHASE 3"
remain accepted. Unfinished help sections retain PLACEHOLDER text.

## Project folders and retained outputs

[Project folders](../FRELLED%206/docs/PROJECT_FOLDER.md) use `viewer/project_folder.py`.
Analysis → Files now places "Project folder" beside "Define folder". Its setup
dialog offers browsing/creation and the Analysis FITS parent (Display fallback).
A defined path is shown as wrapped text. The unset message and disabled directory
widget/buttons were removed. Viewing FITS and creating ordinary regions need no
project. The first project-writing operation prompts if needed. Cancellation
stops it, while choosing either route resumes the original operation/view/selection.

Region histories/default exports and flux reports use project `Regions/`.
Mbspect retains per-region Results/Diagnostics under `Mbspect/`, with standalone
plots in the root. Explicit export locations remain available. Changing project
routes future outputs without moving old files. Changing FITS retains the project.
Internal caches are unchanged. README.txt preserves user text, records versions,
UTC creation, directories and FITS paths, and appends additional sources once.

Saved viewers retain the folder. Relative links and a README project ID support
copying/moving the viewer/project, including first Save As while the original
exists. Preserve the ID. Old product-path records are not migrated. The original
25 background and 11 GUI checks, including a real Quick Mbspect job, resumption,
cancellation, README preservation and relocation, remain in the feature report.

## Sum flux, headers and histories

[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) uses `flux_sum.py` and
`flux_sum_science.py`, dispatched by Mapping. "Cubes" samples axis-aligned bounds.
"Arbitrary" uses evaluated geometry and the legacy three-axis majority rule,
reporting ambiguous geometry and producing editable vertex-only voxel maps.
"Recalculate" samples current cloud positions, deduplicates voxels and reports
excluded positions. Stretch and saved ownership/results remain supported. The
1,000,000-vertex limit and preserved selection apply. Alt+B lacks separate GUI
verification. Flux results open automatically and export the displayed snapshot
as ASCII. Previous independent M33/NGC2903 numerical and GUI checks remain recorded.

Beam normalisation uses positive BMAJ/BMIN and projection-plane pixel area.
Spectral widths use selected-convention channel boundaries. Jy/beam, mJy and
Jy-per-pixel avoid double correction. K/unknown units retain meaning. Missing or
invalid beams and BEAMS tables yield notes/unavailable corrections. Per-channel
beam integration remains unimplemented. Header edits affect new results only.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) isolates drafts until
Accept, persists source-specific overlays and supports exact atomic header-byte
saving without changing payload. Structural/scaling edits require confirmation.
Coordinates need Redraw and affected maps/spectra need regeneration.
[Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md) append timestamps,
settings and accepted headers to per-region map/query files. Renaming/deleting
regions retains history. Corrupt history is retained with a warning. Live
appearance edits/previews do not log.

## Architecture and limitations

External Python under `FRELLED 6/viewer/` is authoritative. Trusted launchers enable
project startup. Coordinates/Navigation use the right TOOLS region (N), other
panels the left UI region (T). The template stores 400/509-pixel regions. Older
viewers may need widening. Selection outlines remain enabled. Navigation Auto
starts off and slice locking takes precedence. The first axes redraw after
changing Analysis FITS preserves an existing XY layout.

Scientific operations remain synchronous after busy controls paint. Split views
cannot clip independently. The 15-field region format remains. Baseline masks do
not exclude FITS voxels. Pre-Hanning records prior smoothing without resampling.
Existing WCS/beam/library and position-fit uncertainty limits remain documented.
Supplied FITS, reference exports, legacy installations, earlier viewers and normal
saved preferences were preserved.
