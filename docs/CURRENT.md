# Current handoff — Stage 31 casual analysis, 2026-11-10

## Scope and next action

Phase 5 Stage 31 covers remaining cleanup, documentation and basic checks.
Rhys accepted [casual analysis and optional histories](phase5-developer-tools/stage31/CASUAL_ANALYSIS.md)
following the [project-folder audit](phase5-developer-tools/stage31/PROJECT_FOLDER_AUDIT.md).
Internal maps and flux calculations now run without project setup or history
files when no project is assigned. Subsequent operations in a declared project
retain JSON histories in Regions. Earlier casual operations are not backfilled.
Region-mask/flux exports open their own choosers, defaulting to project Regions
when assigned. Fresh unsaved exports otherwise default to the home folder.
Survey, catalogue, Mbspect and animation products retain project requirements.
No central image repository expansion. Rhys will revise related help himself.

Checks passed 102 background and 14 native casual-analysis assertions, including
all 12 internal map types with/without a project, packed maps, histories, export
destinations and cancellation. Both export screenshots were inspected. Retained
guards passed 24 background and 29 native UI assertions, including surveys. The
maintained project-routing check passed 26 assertions with a Quick Mbspect worker,
M33, exports and saved/copied disposable projects. Full science/rendering suites
and live services were not checked. The feature report retains evidence and limits.

The silent timestamped Testing/Projects fallback is removed. Advanced discovery,
cursor queries and animation preparation now prompt through existing setup UI.
Helper calls refuse a missing/unavailable project. The separate noninteractive
animation-config builder retains its explicitly supplied destination contract.
Directory-picker mouse interaction/automatic saving were not rechecked.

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
Inspection and throttle-controlled flight, with temporary panel compaction.
The report retains 17 background/31 native checks and Rhys's final help.
Headset/OpenXR testing remains deferred.

Stage 29 is accepted. The [loading visibility and texture tools](phase5-developer-tools/stage29/LOADING_VISIBILITY.md)
retain the previous dataset while replacement loads temporarily uncheck “Show
FITS”, restoring the prior checkbox on completion/cancel/failure. “Rebuild
textures” uses manual settings and retains appearance/stretch. “Inspect textures”
reports bound scalar formats and estimated sizes. Main data controls says
“Manual data range”. Main/Encoding help was reviewed, preserving Rhys's wording.
Checks: 22 loading-visibility assertions, 92 encoding/loading assertions and
native layout/rebuild checks with four GPU probes. See the report for scope.

The [repository inspection/deletion follow-up](phase5-developer-tools/stage29/REPOSITORY_INSPECTION.md)
is accepted after Rhys tested over 1.4 GB. Inspection/deletion disable controls
with progress messages, return the popup to the requesting scene/window and
refresh the list. Malformed metadata is reported per directory without hiding
later valid sets. The report retains complete-list, popup and deletion evidence.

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
The precision demo is local-only. Full-suite/FPS/export coverage remains limited.

Live survey verification awaits CDS connectivity. No additional survey fallback
or Roadmap implementation is authorised. Branch: `phase3-project-assets`.
No push is authorised. Preserve Rhys's help and Roadmap contents. Existing Roadmap
edits may be committed unchanged.

## Accepted Stage 29 work

[Axes offsets](phase5-developer-tools/stage29/OFFSET_AXES.md): main “Sky coordinates”
adds “Physical” and “Angular offset”. Region WCS adds “Offset”. Physical axes use
the Analysis cube/region centre and saved Distance/Systemic controls. Angular units
are automatic. Redraw applies parameter changes. Main/region settings remain
independent. Accepted: 72 new checks, physical/region regressions and native narrow
panel captures. Full Distance/Systemic captions are accepted.

[Legacy region import](phase5-developer-tools/stage29/LEGACY_REGIONS.md): filename
prefixes detect BlenderMask/WCSMask. LegacyWorld converts optical km/s through
Analysis WCS, using a 5×5-pixel sky box. Stretch applies once. Current format and
transaction rules remain. Accepted: 98 assertions, native checks and Rhys's
actual-data verification. Large catalogues remain unbenchmarked. Rhys owns the
remaining region-import help wording.

[Colour controls](phase5-developer-tools/stage29/COLOURS.md) save eligible Reverse/
survey Invert settings and propagate them to bars, history and snapshots. Rhys
verified reversal apart from unavailable live surveys. The
[mirror/layout follow-up](phase5-developer-tools/stage29/SURVEY_MIRRORS_AND_LAYOUT.md)
tries two CDS hosts, identifies failures and fits wide/narrow colour rows. Both
hosts timed out locally. Survey animation export remains unverified.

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
