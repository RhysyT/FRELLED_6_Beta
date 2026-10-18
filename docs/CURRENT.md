# Current handoff — 2026-10-18

## Current scope and next action

Rhys confirmed that Phase 2 is feature complete. Its core viewing and analysis
capabilities are accepted as the foundation for useful science and further work.
The maintained development directory is now `FRELLED-dev/`, with a local Git
repository on `main` and a `phase-2-complete` baseline tag. Continue changes in
this checkout. The baseline branch and tag were uploaded to the private
[GitHub repository](https://github.com/RhysyT/FRELLED--6) on 18 October 2026.
`origin` points there and `main` tracks `origin/main`. Next discuss a configurable
external scratch directory and separation of retained fixtures/evidence from
disposable outputs. That change and later-phase features are not implemented or
authorised by this backup task. No roadmap was changed.

The [local Git report](LOCAL_GIT.md) describes the copy, exclusions, retained
layout and validation. [README.md](../README.md) gives launch and Git instructions.
Rhys completed the parent-folder cleanup, retaining this checkout, the Blender
installation and `User Stuff/` (notes, FITS inputs, legacy reference and backups).
Blender and FITS remain external. GitHub backs up committed repository files,
not the external installation/data or ignored work products. Future commits and
milestone tags need pushing to update the remote backup.

External Python under `FRELLED 6/viewer/` remains authoritative. Both documentation
trees, runtime help, developer tools, legacy reference/source exports and retained
non-cache evidence are included. Historical report links to omitted FITS, caches
and earlier viewer blends may not resolve. The inventory records exclusions and
10 old test directories that were unreadable during the copy. Rhys inspected
those, confirmed disposable Mbspect test outputs and accepted their removal.
Evidence from 10 other initially inaccessible directories was recovered.
MiriadReference remains useful and retained. Synthetic FITS inputs and their
associated material were moved to `User Stuff/`. Historical tools may need their
external input paths adjusted before reuse. The [pre-Git handoff](CURRENT_ARCHIVE_2026-10-17_PRE_GIT.md)
retains the preceding detailed state. Do not infer additional release or feature
work from this milestone.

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

The object-type picker displays all 31 NED/20 SIMBAD types without scrolling.
Descending multiplicative flux contours allow positive Minimum > Maximum with
0 < Factor < 1. XY/XZ/ZY frame the Timeline from −0.1N to 1.1N while playback
remains 1 to N. Heightfield locking, remembered slices, Ortho and 3D behaviour
remain accepted. Wire-region selection uses orange edges, with a brighter,
thicker active region. It follows visibility and Alt+B and defers to native
selection in Edit mode and Solid region display. Numerical/GUI evidence and
inspected screenshots remain in the feature report and retained work folders.

## Help, project folders and analysis

All Display and Analysis help reviews remain accepted. Feature reports are
linked in [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). Earlier pending-review statements
are historical. One help correction remains recorded: move the bounding-box
sentence from Mask FITS to Make FITS. This repository task did not edit help.
Native help keeps boxed `##`, unboxed `###` and default-closed `####` headings.
Unfinished sections retain PLACEHOLDER text. Detailed opacity combinations remain
deferred to phase 6.

[Project folders](../FRELLED%206/docs/PROJECT_FOLDER.md) are optional for viewing
and ordinary regions. First-write setup resumes the requested operation after
selection and cancels it when dismissed. Region histories/default exports and
flux reports use `Regions/`. Mbspect retains Results/Diagnostics under `Mbspect/`,
with standalone plots in the root. Changing project routes future products
without moving earlier files. Relative links and the README project ID support
save/copy/move behaviour. Preserve the ID. Old product-path records are not migrated.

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

The repository relocation check opens the copied template in background Blender
with isolated preferences, runs its embedded startup, verifies relocated source
and help paths, imports scientific dependencies and checks copied file hashes.
See [REPOSITORY_CHECK.json](REPOSITORY_CHECK.json) for actual results. The final
copy/Git audit is recorded in [LOCAL_GIT.md](LOCAL_GIT.md). The initial GitHub push
was accepted for `main` and `phase-2-complete`. Historical snapshot audits record
the initial copy and are not ongoing regression tests for intentional changes
or the newly configured remote. This task does not
establish new GUI, numerical-parity or performance results.

Coordinates/Navigation use the right TOOLS region (N), with other panels in the
left UI region (T). Older viewers may need wider regions. Navigation Auto starts
off and slice locking takes precedence. The first axes redraw after changing
Analysis FITS preserves an existing XY layout. Selection outlines remain enabled.
Scientific operations remain synchronous after busy controls paint. Split views
cannot clip independently. The 15-field region format remains. Baseline masks do
not exclude FITS voxels. Pre-Hanning records earlier smoothing without resampling.
Existing WCS/beam/library and position-fit uncertainty limits remain documented.
Regional Sum flux Alt+B still lacks separate GUI verification.
