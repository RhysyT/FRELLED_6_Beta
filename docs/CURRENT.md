# Current handoff — beta.3 packages delivered, 2026-11-22

## Scope and next action

Phase 5 is accepted at `phase-5-complete` on `phase3-project-assets`. `main`
retains Phase 2. Preserve tags. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole `origin`.
Only local commits are authorised. The private backup is archived.
See [Git scope](LOCAL_GIT.md). No publication or push is authorised.

**Installation Stage 4B passed Windows and native Mint.** The
[report](phase6-installation/stage4b/README.md) and
[native assessment](phase6-installation/stage4b/NATIVE_RESULT_2026-11-19.md)
retain b10, five-machine installation evidence and navigation issues.
`tools/build_release.py` and `tools/release/bootstrap.py` provide packages and
isolated setup/start/removal with content verification. Final entry UX is deferred.

Release code is GPL-3.0-or-later. Limited-beta Qt Essentials/shiboken 6.9.3 pins,
notices and source archives remain unchanged. [Final Qt policy](phase6-installation/stage4a/QT_AND_LICENSING.md)
awaits beta evidence.

**Production Eevee lookup is integrated, pending Gallifrey review on Monday.**
Rhys reports faster, quieter local display, including NGC 2903 and VLAGPS.
He accepted the [21 November refinements](phase6-installation/render-probe/LOOKUP_REFINEMENTS.md):
precision changes preserve the current scheme, first use of the other mode
inherits it, and later mode choices remain independent. Filled grey toggles,
grey boxed menus, green file buttons and the compact storage notification are
accepted. No further styling experiments are warranted.

Rhys confirms the [packing/startup fixes](phase6-installation/render-probe/LOOKUP_FOLLOWUP.md).
Source launchers remain the development route. Ordinary extension activation is
deferred. **Windows and Linux 6.0.0-beta.3 setup ZIPs are delivered** under
`../Beta Release Testing/B4/n22/packages/`, source **`e0174b3`**. The
[delivery report](phase6-installation/beta3/README.md) records 75 passing archive/
content checks, both Blender extension validations and intact protected hashes.
This build totals **4.70 GB**. Combined with the prior regression's 485 MB,
accumulated output is **5.18 GB** and Rhys was notified. No new installation test
or regression repeat ran. Existing help is included. Rhys's untracked
`FRELLED 6/docs/manual/` drafts are preserved and excluded. Monday's Gallifrey/
mini-PC testing and manual writing are next. MkDocs/GitHub Pages is preferred
initially; Read the Docs can follow later. No publication or push occurred.

**Resource-isolation incident:** the first attempt cleared Blender's normal
generated extension dependencies. The [correction/recovery report](regression-suite/2026-11-21/ISOLATION.md)
records intact installed package files and 24 wheels, separate working development
dependencies, and Rhys's confirmation that "User Stuff" looks intact. The runner
now isolates and asserts all Blender user resources. All 306 post-incident
package/configuration hashes stayed unchanged. Normal extension dependency
preparation remains untested/unrestored. New test output totals about **485 MB**.
Alert Rhys above 5 GB. No cleanup was performed.
The [integration report](phase6-installation/render-probe/PRODUCTION_LOOKUP.md)
retains full-domain, encoding, capture, animation and persistence checks.

`viewer/lookup_transfer.py` adds a shared float32 RGBA lookup to the existing
appearance group. Full-precision, single-volume PNG8/PNG16 3D displays use it.
Float formats, half precision, velocity colouring, paired components, multiple
volumes and opaque 2D retain the existing shader. Table updates follow appearance
changes, not navigation. **Encoding and performance controls** exposes native
viewport pixel size without changing saved/default values. Its help-file identity
is unchanged.

The [Gallifrey prototype](phase6-installation/render-probe/LOOKUP_GALLIFREY_RESULT.md)
is not full-viewer evidence. GT 640/NVIDIA 470 is below Blender 5's baseline.
Direct GPU work is deferred.

Stage 3 is accepted for Windows/Mint. The
[native closeout](phase6-installation/stage3m/NATIVE_RESULT_2026-11-18.md)
retains installation evidence. Do not repeat installation sweeps or full
regressions just to build packages. `Start_FRELLED` uses an isolated source
profile; `Open_FRELLED` retains ordinary source behaviour. Windows launchers
require CRLF. Preserve custom launchers and explicit relocation recovery.

Robert's navigation/pointer issues remain open. Vojta's UHD 620 is laggy;
his workstation's `EGL_BAD_ALLOC` remains unclassified. Mac work is optional
and worker ownership refuses macOS.

## Accepted checks and decisions

The [21 November report](regression-suite/2026-11-21/README.md) supersedes the
[13 November full-run checkpoint](regression-suite/2026-11-13/README.md).
The full run recorded **174 passed, four failed, zero blocked**, then all four
passed focused reruns. All **178 current entries** have passing evidence, plus
**24 browser assertions**. This is not a clean single full-profile pass.
[File-by-file corrections](regression-suite/2026-11-21/FIXES.md) cover an outdated
survey-worker wrapper, shared FITS fixtures, a missing scene argument and an RNA
reference retained across collection growth. Native crash evidence is preserved.
Static inventory/syntax/selection checks pass: 576 tools, 178 entries. Focused
reruns retain exact arrays and existing render tolerances.

[Rhys's testing scope](regression-suite/2026-11-13/ACCEPTANCE_SCOPE.md) excludes
repeated live-service checks, development-project backwards compatibility, long
playback and capacity stress tests. Practical UX is satisfactory. Rhys confirms
rendered axes and accepts the small differences in his
[Virgo/mbspect comparison](regression-suite/2026-11-13/VIRGO_COMPARISON.md).
The pair is retained. No fitting change or new tolerance is required.

[VR startup](phase6-recreation/VR_START.md) is accepted after the
[orientation correction](phase6-recreation/VR_ORIENTATION.md), as are the
[recreation panel](phase6-recreation/README.md), VR Scene Inspection and throttled
flight. Further headset/VR work is deferred. Broader SteamVR/setup issues are
not established as FRELLED defects.

## Accepted Phase 5 behaviour

[HTML coordinates and help](phase5-developer-tools/stage31/TABLE_DISPLAY.md)
retain source-table mappings, Results checkboxes, current axes defaults and
offline choices. Displayed CSV follows browser choices; source exports retain
catalogue values. Spectral frames are not corrected. Preserve Rhys's help and
NED radius wording.

[Catalogue mirrors](phase5-developer-tools/stage31/CATALOGUE_MIRRORS.md) retain
bounded CDS TAP probing before ASU fallback, field budgets, persistent choices
and tenth-opening resets. Expert ADQL/joins require CDS. Sesame's South African
fallback is sky-only. SIMBAD remains independent. Mirror help is a placeholder.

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
shared cube images and Save As/Copy references. Only confirmed management
operations may relocate/delete shared sets. Packed display works without external
images; analysis/new exports need FITS. External moves and cross-instance
recovery remain limitations.

[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md),
[console safeguards](phase5-developer-tools/stage27/CONSOLE_FIXES.md) and
[SIMBAD mirrors](phase5-developer-tools/stage27/SIMBAD_MIRRORS.md) retain their
accepted contracts. Particle-image occlusion, regional-vector animation/export
ownership and broader GPU/platform coverage remain unresolved.
Use `work_paths` for disposable outputs. Retained Git reports cover earlier
Testing/Temp products removed by Rhys. Preserve inputs, legacy sources,
preferences and wanted assets. No additional cleanup is authorised.
