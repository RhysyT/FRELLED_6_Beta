# Current handoff — beta UX refinements, 2026-11-24

## Scope and next action

Phase 5 is accepted at `phase-5-complete` on `phase3-project-assets`; `main`
retains Phase 2. Preserve tags. The public [beta repository](https://github.com/RhysyT/FRELLED_6_Beta)
is the sole `origin`. Only local commits are authorised. No publication or push.
The private backup is archived. [Git scope](LOCAL_GIT.md).

**Limited beta testing has begun.** Rhys confirms both beta.4 installers work
and reports satisfactory display controls, velocity maps, 2D/3D switching,
heightfields, multiple volumes, regions, spectra, figures and particles.
Other feedback is pending. Refinements are ready for review.
**Rhys explicitly deferred extension/installer
rebuilding until the remaining issues are addressed.**

[First OS fixes](phase6-installation/beta-os-fixes/README.md) are committed locally
as `9ff0c4b` and `aa1278c`. Help restores missing sidebar timers, the folder popup
refreshes, and map placement reserves a full gap. Rhys accepts the corrected
Navigation ordering (help at the right, "Auto" moved left). Evidence retains
**83 placement, 82 scientific-map and nine help GUI checks**, plus folder
redraw/cancellation. Existing saved/moved maps are not relocated automatically.

[General UX refinements](phase6-installation/beta-ux-refinements/README.md) add
an Opacity-dependent Clip Alpha soft maximum and step, remove the routine
loaded-cube cursor status and extend the "Centre cursor" tooltip with ALT+Home.
Perspective placement uses float64 projection constraints at cursor depth,
retaining disabled Surface Project and native keymap bindings in other scenes.
Windows reproduced the native perspective offset. The corrected result passes
**24 click placements** within 0.1 pixel, **18 slice-plane checks**, five scope/
cleanup checks, **20 Clip Alpha API checks**, **61 existing isosurface checks**
and **32 navigation checks**. GUI range checks pass. Layout inspected.
**Clip Alpha dragging remains unverified:** automation entered
text-edit mode. Direct numeric entry worked. Native Linux confirmation and the
M33/VC1 views remain pending. OS1 output is about **5 MiB**.

**Next:** Rhys's remaining beta issues and native Linux confirmation after the
next agreed rebuild. No new package was produced. Existing packages remain
`../Beta Release Testing/B4/n23/packages/`, source **`1266014`**.
The [beta.4 report](phase6-installation/beta4/README.md) retains archive validation,
manual/M33 inclusion and matching source companions. Rhys's accepted manual
export is unchanged. [Exporter](manual-export/README.md).
The [cleanup review](phase6-installation/beta4/CLEANUP_REVIEW_2026-11-24.md) and
[preceding handoff](CURRENT_ARCHIVE_2026-11-24_PRE_OS_FIXES.md) retain earlier
package, cleanup and manual detail. No additional cleanup is authorised.

Gallifrey's production lookup shader with **viewport pixel size 2 and sparse
factor 1** is accepted for this limited beta. Its reported competitiveness is
manual feedback, not a matched benchmark. [Production follow-up](phase6-installation/render-probe/PRODUCTION_LOOKUP.md).
Direct-to-GPU work remains deferred alongside beta feedback. Preserve precision
colours, scheme inheritance, independent later choices, grey controls/boxed menus,
green file buttons and the compact notification. `viewer/lookup_transfer.py`
serves full-precision single-volume PNG8/PNG16 3D; other paths retain the existing
shader. GT 640/NVIDIA 470 remains below Blender 5's support baseline.

The [regression isolation incident](regression-suite/2026-11-21/ISOLATION.md)
requires separate existing user-resource directories for checks. Normal dependency
preparation remains untested/unrestored. Preserve working development libraries,
retained outputs, scientific inputs and durable repositories. Mini-PC Smart App
Control diagnosis/free signing is deferred; no security settings changed.
GPL-3.0-or-later and Qt Essentials/shiboken 6.9.3 pins remain unchanged.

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
