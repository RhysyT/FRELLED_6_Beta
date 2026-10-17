# Current handoff — 2026-10-17

## Current scope and next action

Stages 10, 10a, 10b and 10c and [regional Sum flux](../FRELLED%206/docs/SUM_FLUX.md)
remain accepted, including the final results-dialog refinements. The second
additional feature, [project folders](../FRELLED%206/docs/PROJECT_FOLDER.md), is
implemented with focused checks. Normal-viewer confirmation is pending.
All Display help is accepted. The [Display](../FRELLED%206/docs/DISPLAY_HELP_REVIEW.md),
[multi-volume](../FRELLED%206/docs/MULTI_VOLUME_HELP_REVIEW.md),
[Files/Region Setup](../FRELLED%206/docs/ANALYSIS_FILES_REGIONS_HELP_REVIEW.md) and
[Mapping](../FRELLED%206/docs/REGION_MAPPING_HELP_REVIEW.md) reviews preserve
accepted wording decisions. Earlier findings are historical, not open acceptance
checklists. Detailed opacity combinations remain deferred to phase 6. Single-file
2D "Different" switches colour ranges without adding independent transparency.
Launcher keymap enforcement and a project-folder button change remain deferred.
Mapping's peak-noise wording means display clipping, not improved signal-to-noise.
Its concise renzogram wording and "AWAITING PHASE 3" note are accepted.

[Native help heading support](../FRELLED%206/docs/HELP_HEADINGS.md) is implemented.
The existing Markdown needs no conversion: `##` stays boxed, `###` is unboxed
and always visible, and `####` creates a default-closed Blender foldout. Focused
checks passed (22 background and 27 native GUI assertions). Relevant screenshots
were inspected. Help text and backups were preserved. Reopen Blender for a
normal-viewer check. Coordinate configuration and Navigation help have been
revised and accepted, with the [re-check](../FRELLED%206/docs/COORDINATES_NAVIGATION_HELP_REVIEW.md)
recording deliberate omissions: nearest-slice and Peak cursor clarification,
zero-based pixel indexing and an explicit spectral-field/configuration link.
These are not open acceptance requirements. Basic Queries, FITS operations and
Spectral analysis have been revised and [rechecked](../FRELLED%206/docs/QUERIES_FITS_SPECTRA_HELP_REVIEW.md).
Rhys accepts the concise Posfit tolerance and omits the MIRIAD input-path
instruction, and accepts the retained query HTML/shared-settings wording.
The remaining FITS correction is to move the bounding-box sentence from Mask
FITS to Make FITS. Masking tests region shape membership. The reviews did not
edit help text or application code or run Blender. Remaining help content precedes broader cleanup and
Git/GitHub work. Neither roadmap was edited. The
[pre-project handoff](CURRENT_ARCHIVE_2026-10-14_PRE_PROJECT_FOLDER.md) preserves
displaced detail. External source remains authoritative. Reopen Blender to import it.

## Project folders

`viewer/project_folder.py` adds a saved per-scene folder in Analysis → Files.
"Choose / create folder" uses Blender's directory browser. "Use FITS file location"
chooses the Analysis FITS parent (Display fallback). Viewing files and creating
ordinary regions require no setup. The first project-writing operation prompts
once if the folder is unset/unavailable. Cancelling stops the operation. Choosing
either route resumes it in the original view with its original region selection.

Region histories/default exports and flux reports go into project `Regions/`.
Mbspect retains its per-region Results/Diagnostics under project `Mbspect/`, with
standalone plots in the root. Explicit export locations remain available.
Changing project routes future outputs without moving earlier files. Changing
FITS retains the project. Internal caches retain their existing locations.

README.txt records versions, UTC creation time, directory purposes and FITS paths.
New Analysis/Display/additional Display files are appended without rewriting
existing user text or duplicating paths. Loaded overlays are included during
setup/updates. Saved viewers retain the folder. Relative links plus a README
project ID support copying/moving a viewer with its project, including the first
Save As while the original project still exists. Preserve the ID for relocation.
Old saved product-path records are not migrated.

Validation: 25 focused background checks and 11 native GUI checks passed, covering
routing, a real Quick Mbspect job, README preservation/source updates, first-write
cancellation, one-click setup, automatic resumption, save/reopen, relocation and
cleanup. The Files panel/setup/browser screenshots were inspected. Evidence is
under `work/project-folder/`, with `latest-run.txt` identifying the final API run
and `gui/checks.json` recording UI checks. Details are in the feature report.

## Sum flux and editable voxel maps

Implementation is `FRELLED 6/viewer/flux_sum.py` and `flux_sum_science.py`, dispatched
by `mapping.py`. "Cubes" streams Analysis voxel values within each evaluated
region's axis-aligned bounds. Rotated/noncuboid regions use their bounding boxes.
"Arbitrary" uses evaluated geometry/modifiers and the legacy three-axis majority
rule, reporting ambiguous open/non-manifold geometry. Native voxel coordinates
preserve membership across stretch. Spatial centres use x+0.5/y+0.5, spectral
centres use integer channels and surface centres are included.

Arbitrary creates an editable vertex-only mesh per region. "Voxels" toggles
visibility. "Flux voxel map" provides Generate, Select and Delete. Object Mode
uses depth-tested GPU points, Edit Mode native vertices. Points are viewport-only.
Alt+B filtering remains without separate GUI verification. Generation preserves
region selection, uses wireframe and the 1,000,000-vertex budget. Batch failure
preserves earlier clouds/results.

"Recalculate" uses selected clouds or clouds of selected regions. It reads current
world vertex positions, rounds to voxels, excludes outside/nonfinite positions and
counts duplicate vertices once. Counts are reported. Manual transforms affect
sampling. Stretch changes preserve the sampled coordinates, including zero and
restoration. As for regions, edits while collapsed are discarded on restoration.
Calculating requires positive stretch. Owner pointers, clouds, results and
visibility survive saving/reopening. Region deletion removes its clouds.

"Flux results" opens automatically after successful flux calculations and voxel-map
generation. Its reopen button remains visible below "Sum flux", disabled when the
selection has no saved results. It shows raw sums, spectral integrals, Gaussian/top-hat corrections,
counts, metadata notes and timestamps. It displays at most two selected results.
Full results persist on regions/clouds and in per-region map histories. Text wraps
to the available popup width. "Save results" exports the displayed snapshot as
plain ASCII, defaulting to `Regions/<region>_SumFlux.txt`. The footer has a native
"OK" dismissal that expands beside "Save results", with a small gap and no
"Cancel" button. The panel shows the Gaussian value or per-pixel Jy total.
Console output remains detailed.

Beam factors use finite positive BMAJ/BMIN and the WCS projection-plane pixel
area, including rectangular/skewed pixels. Channel widths use boundaries in the
selected Analysis convention. Jy/beam becomes Jy, mJy scaling is retained and
Jy-per-pixel avoids double correction. K/unknown units retain their meaning,
including M33's "Data Value". Missing/invalid beams or BEAMS tables yield notes
and unavailable corrections. Per-channel beam integration is unimplemented.
Header edits affect new calculations. Existing results remain snapshots.

Accepted validation comprised 77 background assertions, six native GUI assertions
and 19 further automatic-dialog checks. These covered independent M33/NGC2903
sums, metadata, meshes, edits, stretch, rollback and persistence. Point/Edit Mode
and results screenshots were inspected. Evidence is under `work/flux-sum/` and
`work/flux-sum/gui-autopopup/`. The feature report retains detailed limits/results.
These scientific checks were not rerun for the folder change.

## Retained FITS header editor and operation histories

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) uses
`viewer/header_editor.py` and `fits_headers.py`. Its native Properties window
isolates drafts until Accept. Accepted overlays are scene/source-specific and
persist in viewers. Revert reloads disk headers. Coordinates/scientific operations
read accepted overlays, Display readers remain separate. Axes need Redraw and
affected maps/spectra need regeneration.

"Save modifications" writes exact header bytes and unchanged payload atomically,
bypassing Astropy dimensional repairs. Structural/scaling edits require
confirmation and can make files unreadable. Derived maps retain calculated
dimensions. Checks and detailed limits remain in the report.

[Region operation histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md) remain
in `Regions/<region>_maps.json` and `<region>_queries.json`, alongside Mbspect.
They append timestamps, operations and settings, including accepted headers.
Renaming/deleting a region retains previous history. Atomic writes retain corrupt
history and warn without cancelling the primary operation. Live appearance edits
and automatic previews do not log.

## Retained architecture and limitations

Main-axis line width remains independent of region axes. Navigation Auto defaults
off, with slice locking taking precedence. Help windows/templates and the external
Sparse factor label remain accepted. Display, Files, Region Setup, Mapping,
Coordinate configuration and Navigation
help content is accepted with wording decisions in their reviews. Native help
heading levels and default-closed fourth-level sections have focused checks. Other
unfinished help sections retain PLACEHOLDER text.

External Python under `FRELLED 6/viewer/` is authoritative. Launchers preserve
preferences/keymaps and enable trusted project scripts. Coordinates/Navigation use
the right TOOLS region (N), other panels the left UI region (T). The empty viewer
stores 400-pixel right and 509-pixel left regions. Older viewers may need widening.
The first axes redraw after changing Analysis FITS preserves an existing XY layout.
Selection outlines, Display peak navigation, sparse-plane cursor locking, movable
planar maps, image packing and scoped Alt+B clipping remain accepted.

Scientific operations remain synchronous after busy controls paint. Split views
cannot clip independently. The 15-field region coordinate format remains. Baseline
masks do not exclude FITS voxels. Pre-Hanning records earlier smoothing without
resampling. Position-fitting uncertainty and existing WCS/beam/library limits
remain documented in their reports. Supplied FITS data, reference exports, legacy
installations, earlier viewers and normal preferences were preserved.
