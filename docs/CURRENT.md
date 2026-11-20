# Current handoff — Gallifrey performance investigation, 2026-11-20

## Scope and next action

Phase 5 is accepted at `phase-5-complete` on `phase3-project-assets`. `main`
retains Phase 2. Preserve tags. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole `origin`.
Only local commits are authorised. The private backup is archived. See [Git scope](LOCAL_GIT.md).

**Stage 4B has passing finished-package evidence for Windows and native Mint.**
The [report](phase6-installation/stage4b/README.md) retains the b10 artifacts,
source `becd110`, receipts and screenshots. `tools/build_release.py` builds
recorded Windows/Linux setup kits, developer and source downloads from Git.
`tools/release/bootstrap.py` supplies isolated setup/start/remove and developer
profiles. The dependency carrier registers no viewer. Templates are script-free.
HTML/JS, 33 help pages, portable agent instructions and the approved writing guide
are included. Rhys's deleted checkout guide remains deleted.

Windows passed science/save/reopen, animation, Qt/export/cancel, lifecycle,
relocation and editable-source checks. The report retains 45 matching protected
files, owned-process shutdown, seven focused checks, bounded setup retries and
5,498 verified upstream notice records. Setup verifies installed content rather
than trusting Blender's exit code alone.

Rhys selects **GPL-3.0-or-later** for FRELLED release code. First limited-beta
candidates use matched **Qt Essentials/shiboken 6.9.3**, preserving Mint access.
**Final Qt policy is deferred to actual limited-beta results**, including newer
Linux. Separate newer-Qt downloads remain an option if testing justifies them.
Qt 6.9's ended standard support is explicit in the
[assessment](phase6-installation/stage4a/QT_AND_LICENSING.md). Licence/notices and
the matching Qt/PySide source archives accompany the local candidates.
The established environment and historical manifests/pins remain unchanged.

The [native Mint/manual assessment](phase6-installation/stage4b/NATIVE_RESULT_2026-11-19.md)
retains matching package/check hashes, passing installed science/lifecycle/Qt/
developer checks, 36 protected files and owned-process shutdown. Blender itself
was not relocated on Mint. Three users now report installation without problems
on five machines. Robert's AMD WX 3200/Mesa 23.1.4/OpenGL/Wayland is responsive.
His centring succeeded, but wheel/pivot symptoms and an invisible pointer before
splash dismissal remain unresolved. Vojta's UHD 620 laptop is laggy on both OSs.
His workstation's `EGL_BAD_ALLOC` remains unclassified.

The [20 November performance assessment](phase6-installation/render-probe/ASSESSMENT_2026-11-20.md)
reviews Rhys's notes, system reports and historical benchmarks. Updated Gallifrey
(GT 640, NVIDIA 470.256.02, Linux 5.4/X11) remains slow. The texture-free probe's
80-plane scenes are smooth, while 270/300-plane scenes lag even with one material.
Smaller windows, fewer planes and larger viewport pixels help. This implicates
drawing cost but does not isolate GPU shading/blending, bandwidth or driver work.
The GT 640 is below Blender 5's published NVIDIA support baseline, but subsequent
direct-GPU results support useful display on this machine. Rhys's corrected
Rendered Cycles comparison was unsuitable for the present real-time task.
No production runtime fix is established.

The accepted test route uses "Install_FRELLED" then "Start_FRELLED" to open the
viewer scene. Ordinary Blender scenes hide the panels. Final-release entry UX
is deferred. PowerShell `.\` scripts and `$env:FRELLED_BLENDER` are confirmed.
The [minimal-transparency probe](phase6-installation/render-probe/README.md) is
ready in `../Beta Release Testing/Packages/FRELLED_Minimal_Transparency_r1.zip`.
Its script-free blend contains M33-sized 80/270/300-plane scenes with per-slice
and shared minimal materials. Saved-file audits, four Eevee renders and a Windows
GUI inspection pass. No FRELLED runtime code changed.
**Next action: a local colour/opacity transfer-lookup prototype and parity checks,
then one bounded Gallifrey comparison before production integration.** The
[Gallifrey shader result](phase6-installation/render-probe/GALLIFREY_SHADER_RESULT.md)
records matched A/F/A medians of 68/136/77 ms: the production graph takes roughly
1.8--2 times the minimal graph's callback interval. Rhys reports significantly
worse F response, especially face-on. This reproduces a large shader penalty
without full-viewer machinery. It does not quantify every deployment cost.
The report proposes exact enumeration of PNG16 scalar values in a transfer table,
with numerical/rendering and slider-response checks. This prototype is not yet
built. The preceding full-shader probe passed 97 Windows checks with matching
full-resolution A/F images. Optional coarse-resolution images differ. The
[texture probe report](phase6-installation/render-probe/M33_TEXTURE_PROBE.md)
now retains Gallifrey's 19 completed textured samples and UX notes. All three
projections are manually fully usable in C at pixel size 1. Minimal Eevee is also
entirely usable and much faster than full FRELLED, while C is noticeably faster.
The matched XY callback medians are 80 versus 50.5 ms (not FPS). XZ/ZY C at pixel
size 1 was observed manually but not sampled. Opacity works. Sample-count effects
appear marginal by inspection. Shader complexity is a priority hypothesis,
not an isolated cause. The report preserves Rhys's JSON and UX notes from both
uniform and textured comparisons.
`FRELLED_M33_Texture_r1.zip` is in the external beta `Packages/` folder. It
contains packed M33 scalars, 80/270/300-plane projections, minimal Eevee and
direct atlas drawing, live opacity, and notes copied into each sample. Windows
passed 66 GUI checks plus saved-atlas scalar checks. Images are similar with
visible faint-emission differences, so production rendering parity remains open.
This probe uses the established simple log/greyscale recipe, not the full transfer
graph. Brief moderate-zoom trials suffice given Gallifrey's temperatures.
Manual startup needs no terminal. FRELLED's zero Eevee samples means unlimited,
but no runtime default changed. Full-transfer performance, rendering parity,
depth/export integration and navigation verification remain open.
No publication or push is authorised.
Mac work stays optional. Worker ownership refuses macOS.

**Stage 3 is accepted for Windows/Mint.** The
[native closeout](phase6-installation/stage3m/NATIVE_RESULT_2026-11-18.md)
passes 131 assertions, matching Windows. Workers retain installed identity and
repository preferences. Clean rollback permits retry. Cleanup errors require
restart. Failed startup leaves the project unopened. Native Stage 3L passes 143
dependency-refusal/recovery assertions. Earlier checks remain in the
[index](EVIDENCE_INDEX.md#phase-6-installation-and-release).
Do not repeat settled lifecycle, FITS-to-Qt, scientific parity or full regression
checks merely to build packages. Preserve earlier jobs/dependencies.

`Start_FRELLED` remains the opt-in source-profile route. `Open_FRELLED` retains
ordinary source behaviour. Durable images use "Image Repository", jobs/logs use
"Work", and explicit repository choices persist. Windows launchers require CRLF.
Custom files remain protected. Installed launchers retain fixed Blender/profile
locations. The contract specifies explicit recovery after relocation, without
promising transparent moves. Wider GPU and OS-native dialogs retain beta/platform
scope. Linux ownership retains monitored limits, its supervisor and `/proc`.
The package builder is implemented. RTD is not yet configured.

## Accepted checks and decisions

[Fresh full regression evidence](regression-suite/2026-11-13/README.md) records
173 passed, zero failed or blocked, plus 24 passing browser assertions. The full
profile ran at `8e01629` after the [small fix batches](regression-suite/2026-11-12/FIXES.md).
[Three focused additions](regression-suite/2026-11-13/FINAL_CHECKS.md) passed
35 single-slice/activation, 29 automatic-worker and five actual Blender shutdown
assertions. The maintained profile has 176 entries, without another full run.

[Rhys's testing scope](regression-suite/2026-11-13/ACCEPTANCE_SCOPE.md) excludes
repeated live-service checks, development-project backwards compatibility, long
playback and capacity stress tests. Practical UX is satisfactory. Rhys confirms
rendered axes and accepts the small differences in his
[Virgo/mbspect comparison](regression-suite/2026-11-13/VIRGO_COMPARISON.md).
The pair is retained. No fitting change or new tolerance is required.

[VR startup](phase6-recreation/VR_START.md) has sensible size and location in
Rhys's headset after the [orientation correction](phase6-recreation/VR_ORIENTATION.md).
The guard waits beyond Blender's placeholder pose. Its failing reproduction and
86 passing focused assertions are retained. Geometry, cameras, units and Y/Z
mapping are unchanged. Broader SteamVR/setup jank is not established as a FRELLED
defect. Stage 30's [recreation panel](phase6-recreation/README.md), VR Scene
Inspection and throttled flight are accepted. Further headset/VR work is deferred.

## Accepted Phase 5 behaviour

[HTML coordinates and help](phase5-developer-tools/stage31/TABLE_DISPLAY.md)
retain source-table conventions in mappings and checkboxes in Results. HTML uses
current absolute axes defaults, native frames/equinox/units, and sky/format/spectral
choices. FELO/VELO follow FRELLED optical/radio definitions. Spectral frames are
not corrected. Displayed CSV follows browser choices. Source CSV/VOTables retain
catalogue values. Choices survive offline. Pixel/offset axes remain separate.
Preserve Rhys's help and NED radius wording.

[Catalogue mirrors](phase5-developer-tools/stage31/CATALOGUE_MIRRORS.md) retain
bounded CDS TAP probing before ASU fallback. Expert ADQL/joins require CDS. Mirror
fields must fit budgets before local filtering. Numeric sky mappings remain
degrees. Links retain the mirror. Persistent source choices, "Fix sources" and
tenth-opening resets share the source panel. South African Sesame is a sky-only
fallback. SIMBAD remains independent. Catalogue-mirror help is a placeholder.

[Survey sources](phase5-developer-tools/stage31/SURVEY_SOURCE_CONTROLS.md) skip
unchecked failures and reset every tenth opening unless fixed. Coverage/size
refusals do not disable sources. Opaque bypasses alpha, including missing coverage.
Transparent retains alpha times opacity. [Resolution/colour](phase5-developer-tools/stage31/SURVEY_RESOLUTION_AND_COLOUR.md)
retains coarsening without cropping/mosaics, STScI's native 25-arcminute limit,
enabled CDS first and provider-supplied RGB only. Version-2 backups remain in
`Assets/Surveys/`. Include approved `astropy-healpix` 2.0.1 in release bundling.

[Casual analysis](phase5-developer-tools/stage31/CASUAL_ANALYSIS.md) and the
[folder audit](phase5-developer-tools/stage31/PROJECT_FOLDER_AUDIT.md) retain
internal maps/flux without project prompts or histories before a project exists.
Histories do not backfill. Region/flux exports have independent choosers. External
products, discovery/cursor queries and animation preparation require projects.
The noninteractive animation builder keeps its explicit destination contract.
[Panel defaults and wording](phase5-developer-tools/stage31/README.md) are accepted.
Preserve Rhys's help corrections. Saved area state may override panel defaults.

Stage 29 [loading visibility](phase5-developer-tools/stage29/LOADING_VISIBILITY.md),
[repository inspection](phase5-developer-tools/stage29/REPOSITORY_INSPECTION.md) and
[encoding](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md) retain
PNG8/PNG16/TIFF32/EXR32, per-scene half precision and Gaussian-equivalent MAD sigma.
Defaults are PNG16, logarithmic manual encoding, full precision and shared 2D/3D
images. Signed-range decisions, collapsed-interval prompts and mode variants
follow that report. Advanced encoding and broader FPS/export checks remain deferred.

[Axes offsets](phase5-developer-tools/stage29/OFFSET_AXES.md),
[legacy region import](phase5-developer-tools/stage29/LEGACY_REGIONS.md),
[colours](phase5-developer-tools/stage29/COLOURS.md),
[renzograms](phase5-developer-tools/stage29/RENZOGRAMS.md),
[analysis/sparse sampling](phase5-developer-tools/stage29/ANALYSIS_AND_SPARSE.md) and
[flux/voxel limits](phase5-developer-tools/stage29/FLUX_POPUP_AND_VOXEL_LIMIT.md)
are accepted. Their reports retain scientific/native/export evidence. Survey
animation export remains unverified.

## Retained contracts and limitations

[Stage 28 controls](phase5-developer-tools/stage28/README.md) preserve component
visibility/selectability, GPU particles/vectors and cameras.
[Stage 27 storage](phase5-developer-tools/stage27/README.md) retains immutable
shared central/project cube images. Save As/Copy share image references. Only
explicitly confirmed management operations may relocate/delete shared sets.
Packing supports display without external images, but analysis/new exports need
FITS. External moves and live cross-instance recovery remain limitations.

[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md),
[console safeguards](phase5-developer-tools/stage27/CONSOLE_FIXES.md) and
[SIMBAD mirrors](phase5-developer-tools/stage27/SIMBAD_MIRRORS.md) retain their
accepted contracts. Particle-image occlusion, regional-vector animation/export
ownership and broader GPU/platform coverage remain unresolved.
Use `work_paths` for disposable outputs. Retained Git reports cover earlier
Testing/Temp products removed by Rhys. Preserve inputs, legacy sources,
preferences and wanted assets. No additional cleanup is authorised.
