# Current handoff — Phase 5 regression failures, 2026-11-12

## Scope and next action

Phase 5 Stage 31 covers remaining cleanup, documentation and basic checks.
[Full regression evidence](regression-suite/2026-11-12/README.md) records the
complete 173-entry profile and harness follow-ups, plus 24 browser assertions.
[Small fix batches](regression-suite/2026-11-12/FIXES.md) now give **172 passed,
1 failed, none blocked** across recorded outcomes. This is not a clean full pass.
The converter import and SPH fixtures are corrected, with retained standalone,
M33, recovery and viewport evidence. SPH runtime/rendering code was unchanged.
`volumes.commit` now includes the first single-cube load in its stretch reset.
Five focused entries passed, covering first export/import and cached import,
replacement, additions, rollback, Quick preview and axes-only controls.
`coordinates.Source` now relays routine WCS repairs through diagnostics instead
of repeating them as axes notices. The updated real-handler test and numerical
coordinate checks pass (44 and 68 recorded checks), retaining quiet/verbose
behaviour and unrelated warnings.
Reports retain exact checks, inspected captures and implementation paths.
Rhys authorised small batches and explicitly deferred the full profile until
the initial failures are resolved.
Query-history and region-figure fixtures are corrected, including asynchronous
completion, a real single-plane preview, a valid survey material and render/save
checks. No application change was needed for these fixtures. Their reports
retain assertion counts, clean callback logs and inspected renders.
The unattended animation worker now explicitly keeps reused image sets in place.
All three stalled preparation entries pass (23/27/45 checks), plus their
logarithmic-interpolation prerequisite. Original PNG paths/hashes are preserved,
and no location prompts appeared. No user input is needed. Next and last initial
failure: copied animation PNG references in `stage16_cancellation`.
Stage 31/Phase 5 remain open until checks and Rhys's final acceptance.

[HTML coordinate display and help review](phase5-developer-tools/stage31/TABLE_DISPLAY.md)
are accepted. Use source-table conventions in mappings and checkboxes in Results,
retaining participation behaviour. HTML defaults to current absolute axes settings,
retains native frames/equinox/units, and offers sky, format and spectral choices.
FELO/VELO follow FRELLED's optical/radio definitions. Spectral reference frames
are not corrected. Displayed CSV follows browser choices across pages. Source
CSV/VOTables retain catalogue values. HTML retains choices offline. Pixel/offset
axes are outside the absolute-sky controls. The report retains scientific, native,
browser and help-review evidence. Preserve Rhys's accepted help and NED radius
wording. The rest-frequency controls occupy their own row for browser zoom.

[Catalogue mirrors and NED diagnosis](phase5-developer-tools/stage31/CATALOGUE_MIRRORS.md)
retain live Harvard/South African ASU search, metadata, RC3/HIPASS, filtering,
empty-field, cache and HTML checks. Tested mirror TAP endpoints returned 404.
Main CDS TAP remains first with bounded probing. Expert ADQL/joins require CDS.
Complete mirror candidate fields must fit budgets before local PRE filtering.
Numeric-degree normalization preserves sky mappings. Links retain the mirror.

"Survey mirrors" has image/catalogue columns with persistent CDS/Harvard/South
Africa catalogue choices. "Fix sources" and tenth-opening resets cover both.
South African Sesame joins the bounded sky-only resolver fallback. Direct SIMBAD
selection remains independent. Its report retains 42 focused/live, 12 native and
the preceding regression evidence. Catalogue-mirror help remains a placeholder.

Rhys confirmed the VC1 NED convention mistake. Restoring "Redshift" returned
galaxies in a bounded replay. The empty-result mask now declares `dtype=bool`,
with empty/nonempty checks. Stored user queries and inputs were untouched.

[Survey source controls](phase5-developer-tools/stage31/SURVEY_SOURCE_CONTROLS.md)
are accepted, including responsive retrieval and opacity. Failures are unchecked
and skipped. Every tenth opening re-enables sources unless "Fix sources" is set.
Coverage/size refusals do not disable sources. "Opaque" bypasses source alpha,
including missing coverage, with saved-material upgrades. "Transparent" retains
alpha × opacity. The report retains exact size/tooltip wording, Rhys's help and
native/policy/render evidence.

[Resolution/colour refinements](phase5-developer-tools/stage31/SURVEY_RESOLUTION_AND_COLOUR.md)
retain coarsening without cropping/mosaics and STScI's native 25′ limit. Enabled
CDS sources remain first. Backup routes follow that report. **Provider-supplied
RGB only** remains authoritative. Version-2 backups stay in `Assets/Surveys/`.
CDS keys, contained workers and atomic staging retain their contracts. Include
approved `astropy-healpix` 2.0.1 in release bundling.

Rhys accepted [casual analysis and optional histories](phase5-developer-tools/stage31/CASUAL_ANALYSIS.md)
following the [project-folder audit](phase5-developer-tools/stage31/PROJECT_FOLDER_AUDIT.md).
Internal maps/flux calculations have no project prompt or histories until a
project exists. Histories do not backfill. Region/flux exports use their own
choosers and project Regions defaults. External products retain project requirements.
The silent Testing/Projects fallback is removed. Discovery/cursor queries and
animation preparation prompt. Direct helpers refuse missing projects. The
noninteractive animation builder retains its explicit destination contract.

The [panel defaults and documentation review](phase5-developer-tools/stage31/README.md)
retains Rhys's decisions. Management order 10–15 puts Project management and
I Should Be Working first/open, the other four collapsed. An isolated Blender
capture confirmed defaults/tab order. Saved area state may override defaults.

Preserve Rhys's help corrections and accepted wording decisions. Requested
segmentation/vector tooltip suffixes and NED/Results references are corrected,
with static checks. His `advanced-query-results.md` and `analysis-queries.md`
updates are reviewed as described above. Continue the assigned cleanup with Rhys.
Stage 31/Phase 5 remain open. No publishing, push or additional features authorised.

Stage 30's [recreation panel](phase6-recreation/README.md) is accepted: VR Scene
Inspection and throttled flight. The report retains checks and Rhys's help.
Headset/OpenXR testing remains deferred.

Stage 29 [loading/texture tools](phase5-developer-tools/stage29/LOADING_VISIBILITY.md)
and [repository inspection/deletion](phase5-developer-tools/stage29/REPOSITORY_INSPECTION.md)
are accepted. Preserve Rhys's help. The reports retain validation and ownership rules.
[Encoding/loading](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md) retains
PNG8/PNG16/TIFF32/EXR32, per-scene half precision and Gaussian-equivalent MAD sigma.
Defaults remain PNG16, logarithmic manual encoding, full precision and shared 2D/3D
images. Automatic signed-range decisions, collapsed-interval prompts and separate
mode variants follow that report. Advanced encoding and broader FPS/export checks
remain deferred.

Main CDS recovery verification awaits connectivity. Continue Stage 31 review with Rhys.
No Roadmap implementation is authorised.
Branch: `phase3-project-assets`.
No push is authorised. Preserve Rhys's help and Roadmap contents. Existing Roadmap
edits may be committed unchanged.

## Accepted Stage 29 work

[Axes offsets](phase5-developer-tools/stage29/OFFSET_AXES.md),
[legacy region import](phase5-developer-tools/stage29/LEGACY_REGIONS.md) and
[colour controls](phase5-developer-tools/stage29/COLOURS.md) are accepted.
Their reports retain conversion/ownership rules and validation. The
[mirror/layout follow-up](phase5-developer-tools/stage29/SURVEY_MIRRORS_AND_LAYOUT.md)
retains two-host and wide/narrow layout evidence. Survey animation export remains unverified.

[Renzograms](phase5-developer-tools/stage29/RENZOGRAMS.md) retain accepted channel
filtering and query HTML sorting, with 252 assertions and native/M33 checks.

[Analysis/sparse decisions](phase5-developer-tools/stage29/ANALYSIS_AND_SPARSE.md)
and [flux/voxel limits](phase5-developer-tools/stage29/FLUX_POPUP_AND_VOXEL_LIMIT.md)
retain accepted sampling, spectrum padding, isosurface thresholds and point-cloud
limits. Numerical/native/export checks remain in those reports.
[First-batch refinements](phase5-developer-tools/stage29/README.md) retain per-scene
particle directory memory, central 2D preview, cached 3D preview restoration and
paired component reordering.

## Retained contracts and limitations

[Stage 28 component controls](phase5-developer-tools/stage28/README.md) preserve
visibility/selectability, GPU particles/vectors, generated maps and all scene
cameras. Stage 27 [shared image storage](phase5-developer-tools/stage27/README.md)
retains immutable central/project assets. Save As/Copy share image references.
Only explicitly confirmed management actions may relocate/delete shared sets.
Packed display can work without FITS, which analysis and new exports still need.
External moves and live cross-instance recovery remain limitations.

[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md),
[console safeguards](phase5-developer-tools/stage27/CONSOLE_FIXES.md) and
[SIMBAD mirrors](phase5-developer-tools/stage27/SIMBAD_MIRRORS.md) retain their
accepted session behaviour. NED service mirrors/name lookup remain deferred.
VizieR and Sesame follow the new Stage 31 report above. Phase 4 is
accepted at `phase-4-complete`; `main` retains Phase 2. Earlier implementation
links remain in [the Stage 28 archive](CURRENT_ARCHIVE_2026-11-06_STAGE28.md) and
[Phase 4 handoff](CURRENT_ARCHIVE_2026-11-03_PHASE4.md).

Particle-image occlusion, regional-vector animation/export ownership, broader GPU
coverage and release dependency bundling remain unresolved. Use `work_paths` for
disposable outputs. Checks used isolated TEMP settings, repositories and Blender
configurations. Preserve supplied FITS, protected legacy sources, earlier evidence,
normal user preferences and durable project/image assets.
