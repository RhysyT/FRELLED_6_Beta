# Current handoff — Stage 31 catalogue mirrors ready for review, 2026-11-12

## Scope and next action

Phase 5 Stage 31 covers remaining cleanup, documentation and basic checks.
[Catalogue mirrors and NED diagnosis](phase5-developer-tools/stage31/CATALOGUE_MIRRORS.md)
are implemented for review. Live Harvard and South African VizieR ASU queries
passed search, metadata, RC3/HIPASS, filtering, empty fields, worker caches and
HTML. Their tested TAP endpoints returned 404. Main CDS TAP remains preferred,
with a bounded availability check before ASU failover. Expert ADQL/joins require
main CDS. Complete mirror candidate fields must fit budgets before local PRE
filtering, so large fields may need narrowing. Numeric-degree normalization
preserves preset sky mappings. Manifests and browser links retain the mirror.

"Survey mirrors" has image/catalogue columns with persistent CDS/Harvard/South
Africa catalogue choices. "Fix sources" and tenth-opening resets cover both.
South African Sesame joins the bounded sky-only resolver fallback. Direct SIMBAD
selection remains independent. Existing help is preserved with a catalogue
placeholder. No substantial GUI restructuring. Checks: 42 focused including live,
12 new native, 86 core, 46 transport, 34 SIMBAD, 10 HTML, 59 Blender catalogue,
17 basic footprint/filter assertions and the native condition script passed.
The affected panel was captured and inspected. No full suite or user-scene query.

The saved VC1 NED request had contradictory filters because `z` was mapped as
optical velocity. Rhys may have changed that setting. Restoring "Redshift"
returned galaxies in a bounded live replay. The resulting empty table also
exposed an untyped empty Boolean-mask array, now explicitly `dtype=bool` with
empty/nonempty regression checks. Stored user queries and inputs were untouched.

[Survey source controls](phase5-developer-tools/stage31/SURVEY_SOURCE_CONTROLS.md)
are accepted by Rhys, who confirmed responsive retrieval and working opacity.
The collapsed "Survey mirrors" panel follows "Safety limits", with seven persistent
image-source checkboxes plus the new catalogue column. Rhys supplied its help and the Region mapping server
restrictions note. "A chain of mirrors" now lists image restrictions before routes.
Offline sources are unchecked and skipped. Every tenth opening re-enables
all sources, even when storage warnings are off. "Fix sources" preserves choices
against failures and periodic resets. Coverage/size refusals do not disable sources.

"Opaque" now bypasses source alpha, including missing-coverage pixels. Saved
materials upgrade on setup. "Transparent" retains alpha × opacity. Oversized
STScI z/y requests show Rhys's exact 25′ message. The "Load data" tooltip starts
"Load the data using recommended automatic settings." Its second sentence remains.

Checks: 37 focused native/policy/render, 232 provider, 24 messages, 47 science and
64 existing Blender assertions passed. Eevee overlap renders and collapsed/expanded
panel captures were inspected. No live retrieval or repeat of Rhys's M33 scene.
The runner's stale script-inventory audit prevented dispatch. Existing checks passed
directly. No full suite.

[Resolution/colour refinements](phase5-developer-tools/stage31/SURVEY_RESOLUTION_AND_COLOUR.md)
retain provider-limited coarsening without cropping or exposure mosaics. STScI's
native 25′ field remains limited. Wider RGB/g/r/i can fall back to Legacy.
Enabled CDS sources remain first. DSS2 RGB backups prefer ESA HiPS, then SkyView.
SDSS RGB backups use SkyServer, Legacy, then SkyView. **Provider-supplied RGB only**
remains authoritative. Version-2 backups stay in `Assets/Surveys/`. CDS cache keys,
contained workers and atomic map staging retain their contracts. Include approved
`astropy-healpix` 2.0.1 in release bundling.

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
Rhys's loaded-table inspection using the mirrors or recovered CDS. Continue
the assigned cleanup with Rhys.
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
