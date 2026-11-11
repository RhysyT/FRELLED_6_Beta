# Current handoff — Stage 31 survey resolution/colour ready for review, 2026-11-11

## Scope and next action

Phase 5 Stage 31 covers remaining cleanup, documentation and basic checks.
[Resolution/colour refinements](phase5-developer-tools/stage31/SURVEY_RESOLUTION_AND_COLOUR.md)
follow Rhys's successful retrieval review. The initial provider size refusals were
too restrictive. Legacy/SkyView/direct SDSS now coarsen pixel sampling to their
budgets, preserving sky boundaries and the FRELLED cap. No exposure mosaics.
STScI's 6000 native pixels cover about 25′. Output coarsening cannot enlarge that
native field. Wider PS1 RGB/g/r/i can fall back to Legacy. Wider z/y remain limited.

CDS remains first. DSS2 RGB now prefers ESA's existing DSS colour HiPS, then SkyView.
`survey_hips.py` geometrically samples provider RGB tiles, without CDS services or
local colour assembly. SDSS RGB uses direct SkyServer DR20, then Legacy, then
SkyView. The final imaging calibration remains DR13. Other survey/band routes
are retained. SkyView's invalid RGB identifier gets one retry. Catalogue queries,
help and Roadmap are unchanged. No Custom equivalent is invented.

**Provider-supplied RGB only** remains authoritative. Bands/types/WCS/coverage are
checked. Backups use version-2 provider/product/processing/grid identities in
project `Assets/Surveys/`. Old backups remain, and CDS cache keys are unchanged.
Contained workers, cancellation, diagnostics and atomic map staging retain their
contracts. Approved `astropy-healpix` 2.0.1 was added only to disposable Blender
Python for ESA geometry. Include it in future release bundling.

Checks: 232 provider/numerical, 29 focused Blender, 24 messages, 37 mirror,
47 science and 64 existing Blender assertions passed. Native sidebar states and
live colour maps were inspected. Five wide-field live successes used 1′ radio
pixels and 20′ regions, including Legacy 503², ESA M33 1199² and direct SDSS 2039².
No live CDS success or full suite. All-band live coverage, broad SDSS absolute
astrometry, wider STScI fields and survey animation/export remain limited.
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
The report retains validation and export captures. Rhys's help updates are in `aab2626`.

The [panel defaults and documentation review](phase5-developer-tools/stage31/README.md)
retains Rhys's decisions. Management order 10–15 puts Project management and
I Should Be Working first/open, the other four collapsed. An isolated Blender
capture confirmed defaults/tab order. Saved area state may override defaults.

Preserve Rhys's help corrections and accepted wording decisions. Requested
segmentation/vector tooltip suffixes and NED/Results references are corrected,
with static checks. `advanced-query-results.md` and `analysis-queries.md` await
CDS availability and Rhys's loaded-table inspection before completion. Continue
the assigned cleanup with Rhys.
Stage 31/Phase 5 remain open. No publishing, push or additional features authorised.

Stage 30's [recreation panel](phase6-recreation/README.md) is accepted: VR Scene
Inspection and throttled flight. The report retains checks and Rhys's help.
Headset/OpenXR testing remains deferred.

Stage 29's [loading/texture tools](phase5-developer-tools/stage29/LOADING_VISIBILITY.md)
are accepted. Replacement loads temporarily uncheck “Show FITS”, then restore it.
Rebuild retains appearance. The report retains numerical/native/GPU checks.
Preserve Rhys's help.

The [repository inspection/deletion follow-up](phase5-developer-tools/stage29/REPOSITORY_INSPECTION.md)
is accepted after Rhys tested over 1.4 GB. The report retains asynchronous progress,
scene/window ownership and malformed-metadata handling evidence.

Rhys broadly verified [encoding/loading](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md),
accepting PNG8/PNG16/TIFF32/EXR32, live per-scene half precision and
Gaussian-equivalent MAD sigma. Advanced encoding work is deferred.
“Load data” selects bounds/encoding and resets appearance defaults
while retaining mode. “Manual load” uses independent GUI settings. Defaults remain
PNG16, logarithmic manual encoding, full precision and shared 2D/3D images.
Separate loads retain per-mode variants. Mode changes start no export.

Automatic celestial 3D uses `abs(median) <= 1.4826 * MAD` to choose zero-to-positive-max
logarithmic encoding. Otherwise/2D uses true min/max, logarithmic only for positive
minima. Collapsed representative intervals prompt Proceed/Cancel, including reuse.
Signed true-range 2D remains accepted despite M33/NGC2903 limitations. The report
retains validation and saved-variant evidence. Main/Encoding help is complete.
Full-suite/FPS/export coverage is limited.

Live CDS verification awaits connectivity. Continue Stage 31 cleanup with Rhys
after his backup review. No Roadmap implementation is authorised.
Branch: `phase3-project-assets`.
No push is authorised. Preserve Rhys's help and Roadmap contents. Existing Roadmap
edits may be committed unchanged.

## Accepted Stage 29 work

[Axes offsets](phase5-developer-tools/stage29/OFFSET_AXES.md): main “Sky coordinates”
adds Physical/Angular offset. Region WCS adds Offset. Physical axes use cube/region
centres and saved Distance/Systemic settings. Main/region controls remain independent.
Redraw applies changes. The report retains validation.

[Legacy region import](phase5-developer-tools/stage29/LEGACY_REGIONS.md): filename
prefixes detect formats. LegacyWorld converts optical km/s via Analysis WCS with
a 5×5-pixel sky box. Stretch applies once. Rhys verified this. Large catalogues
remain unbenchmarked. Rhys owns help wording.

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
