# Current handoff — Stage 31 project-folder audit, 2026-11-10

## Scope and next action

Phase 5 Stage 31 covers remaining cleanup, documentation and basic checks. The
[project-folder audit](phase5-developer-tools/stage31/PROJECT_FOLDER_AUDIT.md)
lists every first-write gate and related destination behaviour. Internal maps
and flux calculations currently require a folder for JSON histories, not their
Blender objects or packed images. Region/flux exports already have destination
choosers. These requirements remain unchanged pending Rhys's decision. Survey,
catalogue and animation products retain project ownership. No central image
repository expansion is authorised.

The silent timestamped Testing/Projects fallback is removed. Advanced discovery,
cursor queries and animation preparation now prompt through existing setup UI.
Helper calls refuse a missing/unavailable project. The separate noninteractive
animation-config builder retains its explicitly supplied destination contract.
Offline checks passed 23
background and 27 native UI assertions, including cancellation and one resumed
table search. Its prompt capture was inspected. No live queries or science tests
ran. Directory-picker mouse interaction/automatic saving were not rechecked.

The [panel defaults and documentation review](phase5-developer-tools/stage31/README.md)
retains Rhys's documentation decisions. Management
defaults now put Project management first and I Should Be Working second, both
open, with the remaining four panels collapsed and their relative order retained.
After Rhys identified a tab-order regression, Management order values were moved
to 10–15. An isolated empty Blender 5.2.1 capture confirmed FITS Display, Analysis,
Figures, Management and all six panel defaults. Static checks parsed 153 viewer
files. No feature/scientific tests ran. Saved area state may override defaults.

Rhys supplied help corrections after the 32-file review. Preserve his wording.
The requested segmentation/vector tooltip suffixes, NED "Basic query" reference
and Results "FITS Management" reference are corrected. Static parsing and exact
map-choice comparisons passed. No Blender/database/scientific checks ran for
these text edits. `advanced-query-results.md` and `analysis-queries.md` await CDS
availability and Rhys's loaded-table inspection before phase completion. His
Roadmap records this. The report retains his accepted wording decisions,
including casual PNG terminology, unchanged recreation/isosurface explanations
and no extra recovery-button prose. Continue the assigned cleanup with Rhys.
Stage 31/Phase 5 remain open. No publishing, push or additional features authorised.

Rhys accepted Stage 30's [recreation panel](phase6-recreation/README.md): bundled
VR Scene Inspection controls and custom throttle-controlled flight, including
temporary panel compaction. Its report retains the controls, state contracts,
17 background checks and 31 native GUI checks with inspected captures. Rhys's
final help is preserved. Headset/OpenXR testing remains deferred.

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

Rhys broadly verified the [encoding/loading revisions](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md)
with the available FITS files and deferred advanced display/encoding work until
after release.
Rhys approved all four image formats and live per-scene half precision. He
replaced ordinary sigma with Gaussian-equivalent MAD sigma and moved
“Reload selected” into Multi-volume. The
[preceding design handoff](phase5-developer-tools/stage29/ENCODING_AND_LOADING_HANDOFF.md)
is historical, including its former ordinary-sigma recommendation.

“Load data” automatically chooses export bounds/encoding, resets the established
appearance/composition defaults and initial median–95th-percentile opacity
limits, and preserves the starting 2D/3D mode. “Manual load” uses the GUI settings.
The manual encoding preference remains independent of live Log controls and of
automatic decisions. “Quick preview” and selected-volume reload retain their roles.

Encoding controls default to 16-bit PNG, logarithmic manual encoding, full texture
precision and shared 2D/3D images. Other choices are PNG8, float32 TIFF and float32
EXR. Half precision applies live and to later textures. Separate loads retain
per-mode image associations and inactive saved variants. Shared loads replace
both associations. Mode changes start no export. See the encoding report for
the complete manual/automatic loading contracts.

Automatic 3D uses usable celestial WCS and `abs(median) <= 1.4826 * MAD` to choose
zero to the positive maximum with logarithmic encoding. Otherwise, and in 2D,
it uses true min/max and logarithmic encoding only for a strictly positive minimum.
Collapsed representative display intervals prompt “Proceed”/“Cancel” for automatic
loads, including cache reuse and paired candidates. Signed true-range 2D loading
remains accepted despite M33's coarse PNG16 interval and NGC 2903's extreme
negative voxel. This guards catastrophic loss, not general quality.

Encoding validation: 92 integration assertions, 18 science checks, eight GPU
combinations, 55 previews and related regressions passed. See its report for
captures, scene-copy and saved-variant checks. Main/Encoding help is complete.
The precision demo remains local-only. Full-suite/FPS/export coverage is limited.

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
