# Current handoff — Stage 31 survey-image backups ready for review, 2026-11-10

## Scope and next action

Phase 5 Stage 31 covers remaining cleanup, documentation and basic checks.
[Survey-image backups](phase5-developer-tools/stage31/SURVEY_BACKUPS_IMPLEMENTATION.md)
implement the accepted handoff: CDS first, then Legacy for DR10/GALEX, STScI for
Pan-STARRS and SkyView for SDSS/DSS2/2MASS. Legacy is an additional SDSS/PS1 route
for RGB and g/r/i only. No Custom equivalent is invented. Metadata outages use
local survey sampling and numeric coordinates. Catalogue queries are unchanged.

**Retrieve provider-supplied RGB only** remains authoritative. Scalar companions
establish geometry/coverage, never colour channels. Unavailable RGB/bands fail
normally. Returned bands, type, WCS and coverage are checked, then provider data
is reprojected onto `survey_science.grid`. Backups use separate provider/
release/band/processing cache identities in project `Assets/Surveys/`, retaining
CDS cache keys. Progress identifies actual attempts and successful source/cache.
Detailed diagnostics are relayed once. Cancellation, stale-source/region rejection
and atomic map staging retain previous maps after failure.

Checks: 185 deterministic, 23 focused Blender, 24 messages, 37 mirror, 47 science
and 64 existing Blender assertions passed. Native progress/success/failure sidebar
captures were inspected. Five small live adapter requests succeeded, with one
further SkyView RGB validation. No live successful CDS fallback or full suite.
Conservative single-cutout limits are Legacy 512, STScI 6000 native and SkyView
4096 pixels per envelope side. Oversized/wide footprints fail without mosaicking
or changing the target grid. Actual coverage edges, large workloads and all live
bands remain untested. Test-registry isolation was corrected (see report).
Ready for Rhys's review.

Rhys accepted [casual analysis and optional histories](phase5-developer-tools/stage31/CASUAL_ANALYSIS.md)
following the [project-folder audit](phase5-developer-tools/stage31/PROJECT_FOLDER_AUDIT.md).
Internal maps/flux calculations have no project prompt or histories until a
project exists. Histories do not backfill casual work. Region/flux exports use
their own choosers and project Regions defaults.
External products retain project requirements. No central repository expansion.
The silent Testing/Projects fallback is removed. Discovery/cursor queries and
animation preparation prompt. Direct helpers refuse a missing project. The
noninteractive animation builder retains its explicit destination contract.
The report retains 195 assertions, inspected export captures and remaining limits.
Rhys's four related help updates were committed unchanged in `aab2626`.

The [panel defaults and documentation review](phase5-developer-tools/stage31/README.md)
retains Rhys's decisions. Management order 10–15 puts Project management and
I Should Be Working first/open, the other four collapsed. An isolated Blender
capture confirmed panel defaults and Display/Analysis/Figures/Management tab order.
Static parsing passed. Saved area state may override defaults.

Preserve Rhys's help corrections and accepted wording decisions. Requested
segmentation/vector tooltip suffixes and NED/Results references are corrected,
with static checks. `advanced-query-results.md` and `analysis-queries.md` await
CDS availability and Rhys's loaded-table inspection before completion. Continue
the assigned cleanup with Rhys.
Stage 31/Phase 5 remain open. No publishing, push or additional features authorised.

Stage 30's [recreation panel](phase6-recreation/README.md) is accepted: VR Scene
Inspection and throttled flight. The report retains checks and Rhys's help.
Headset/OpenXR testing is deferred.

Stage 29's [loading/texture tools](phase5-developer-tools/stage29/LOADING_VISIBILITY.md)
are accepted. Replacement loads temporarily uncheck “Show FITS”, then restore it.
Rebuild retains appearance. The report retains numerical/native/GPU checks.
Preserve Rhys's help.

The [repository inspection/deletion follow-up](phase5-developer-tools/stage29/REPOSITORY_INSPECTION.md)
is accepted after Rhys tested over 1.4 GB. Progress disables controls, returns
results to the requesting scene/window and refreshes lists. The report retains
inspection/deletion evidence and malformed-metadata handling.

Rhys broadly verified [encoding/loading](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md),
accepting PNG8/PNG16/TIFF32/EXR32, live per-scene half precision and
Gaussian-equivalent MAD sigma. Advanced encoding work is deferred. The
[design handoff](phase5-developer-tools/stage29/ENCODING_AND_LOADING_HANDOFF.md)
is historical. “Load data” selects bounds/encoding and resets appearance defaults
while retaining mode. “Manual load” uses independent GUI settings. Defaults remain
PNG16, logarithmic manual encoding, full precision and shared 2D/3D images.
Separate loads retain per-mode variants. Mode changes start no export.

Automatic celestial 3D uses `abs(median) <= 1.4826 * MAD` to choose zero-to-positive-max
logarithmic encoding. Otherwise/2D uses true min/max, logarithmic only for positive
minima. Collapsed representative intervals prompt Proceed/Cancel, including reuse.
Signed true-range 2D remains accepted despite M33/NGC2903 limitations. The report
retains the full contract, 92 integration/18 science checks, eight GPU combinations,
55 previews and scene-copy/saved-variant evidence. Main/Encoding help is complete.
Full-suite/FPS/export coverage remains limited.

Live CDS verification awaits connectivity. Continue Stage 31 cleanup with Rhys
after his backup review. No Roadmap implementation is authorised.
Branch: `phase3-project-assets`.
No push is authorised. Preserve Rhys's help and Roadmap contents. Existing Roadmap
edits may be committed unchanged.

## Accepted Stage 29 work

[Axes offsets](phase5-developer-tools/stage29/OFFSET_AXES.md): main “Sky coordinates”
adds Physical/Angular offset. Region WCS adds Offset. Physical axes use cube/region
centres and saved Distance/Systemic settings. Main/region controls remain independent.
Redraw applies changes. The report retains 72 checks and native captures.

[Legacy region import](phase5-developer-tools/stage29/LEGACY_REGIONS.md): filename
prefixes detect formats. LegacyWorld converts optical km/s via Analysis WCS with
a 5×5-pixel sky box. Stretch applies once. The report retains 98 assertions and
Rhys's verification. Large catalogues remain unbenchmarked. Rhys owns help wording.

[Colour controls](phase5-developer-tools/stage29/COLOURS.md) save eligible Reverse/
Invert settings in maps, bars, history and snapshots. Rhys verified reversal
apart from unavailable surveys. The
[mirror/layout follow-up](phase5-developer-tools/stage29/SURVEY_MIRRORS_AND_LAYOUT.md)
retains two-host and wide/narrow layout evidence. Survey animation export remains unverified.

[Renzograms](phase5-developer-tools/stage29/RENZOGRAMS.md) use one mesh per region,
filter original channel indices in 2D XY and retain contours in other projections.
Query HTML sorts names without case sensitivity. Accepted: 252 assertions and
native/M33 checks.

[Analysis/sparse decisions](phase5-developer-tools/stage29/ANALYSIS_AND_SPARSE.md)
and [flux/voxel limits](phase5-developer-tools/stage29/FLUX_POPUP_AND_VOXEL_LIMIT.md)
retain nth-slice sampling, improve spectrum lower padding, permit selected
isosurface flux thresholds and provide independent saved point-cloud limits.
Accepted numerical/native/export checks are retained in those reports.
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
accepted session behaviour. NED mirrors/name lookup remain deferred. Phase 4 is
accepted at `phase-4-complete`; `main` retains Phase 2. Earlier implementation
links remain in [the Stage 28 archive](CURRENT_ARCHIVE_2026-11-06_STAGE28.md) and
[Phase 4 handoff](CURRENT_ARCHIVE_2026-11-03_PHASE4.md).

Particle-image occlusion, regional-vector animation/export ownership, broader GPU
coverage and release dependency bundling remain unresolved. Use `work_paths` for
disposable outputs. Checks used isolated TEMP settings, repositories and Blender
configurations. Preserve supplied FITS, protected legacy sources, earlier evidence,
normal user preferences and durable project/image assets.
