# Current handoff — HTML manual accepted, final beta shipping next, 2026-11-23

## Scope and next action

Phase 5 is accepted at `phase-5-complete` on `phase3-project-assets`; `main`
retains Phase 2. Preserve tags. The public [beta repository](https://github.com/RhysyT/FRELLED_6_Beta)
is the sole `origin`. Only local commits are authorised. No publication or push.
The private backup is archived. [Git scope](LOCAL_GIT.md).

**Gallifrey is accepted for limited-beta preparation.** On 23 November Rhys
reports highly competitive results with the production lookup shader,
**viewport pixel size 2 and sparse factor 1**, though below his ideal. This is
manual feedback, not a matched benchmark. [Production follow-up](phase6-installation/render-probe/PRODUCTION_LOOKUP.md).
The intended beta is **Rhys plus three others**; it has not begun.

**Next:** Rhys will start a new conversation for final limited-beta packaging
and shipping. He accepts the technical pages and HTML presentation for this
release, with wider-release refinement deferred. He corrected the Blender link
and Windows-install Markdown himself, ran `Export_Manual.cmd`, and confirmed the
new HTML works. The accepted export is `site/index.html` beneath
`../User Stuff/Testing/Jobs/manual-html/d0e27bc6b4c148dd89362aeb44605b3e/`.
Its report records **53 pages, 78 links converted, 231 references checked,
153 source files unchanged and zero warnings**. [Exporter and validation](manual-export/README.md).

The exporter creates a fresh folder each run. Do not ship an older B6 preview
by mistake. Existing manual Markdown/images and Rhys's technical-page edits are
still uncommitted and must enter the release source checkpoint without rewriting
them. The exporter and shared CSS are committed through `34b6e1b`. Never edit his
Roadmap. Native Linux export remains untested. The planned sequence is Linux
extension generation/native Gallifrey testing, then Windows generation and
distribution within Rhys's next authorised scope. No fresh package was built here.

Rhys confirms all [23 November refinements](phase6-installation/beta-refinements/README.md)
pass on Windows. The sparse numerical entry, 5-degree session rotation,
Screen/Print region colours and remembered Print blackground retain **79 passing
Windows checks**. Linux help sizing uses X11 and still lacks native confirmation.
No extension was rebuilt in the documentation task. The next authorised build must include
`M33.fits`; existing beta.3 ZIPs contain neither these refinements nor the new
manual pages. Direct-to-GPU work remains planned alongside beta UX/defect testing,
following the [earlier probes](phase6-installation/render-probe/PATH_PROBE.md).

**Windows/Linux 6.0.0-beta.3 ZIPs:** `../Beta Release Testing/B4/n22/packages/`,
source **`e0174b3`**. The [delivery report](phase6-installation/beta3/README.md)
records 75 archive/content checks and both Blender validations. Existing help
is included; the unfinished manual is excluded. Build/verification output is
**4.70 GB**, or **5.18 GB** including the prior regression. Rhys was notified.
No cleanup or fresh installation matrix occurred.

The Windows mini-PC installation was blocked by reported Smart App Control.
Exact-file diagnosis/free options such as SignPath are deferred. **Paid signing
is outside the budget.** Temporary disable/install/re-enable is unverified;
no security settings or signing configuration changed.

The [21 November refinements](phase6-installation/render-probe/LOOKUP_REFINEMENTS.md)
and [packing/startup fixes](phase6-installation/render-probe/LOOKUP_FOLLOWUP.md)
are accepted. Preserve precision colours, first-use scheme inheritance and later
independent mode choices. Grey controls/boxed menus, green file buttons and the
compact notification are accepted; no further styling experiments.

`viewer/lookup_transfer.py` serves full-precision single-volume PNG8/PNG16 3D.
Float formats, half precision, velocity, paired/multiple volumes and opaque 2D
retain the existing shader. Table updates follow appearance, not navigation.
The panel exposes native viewport pixel size. GT 640/NVIDIA 470 remains below
Blender 5's support baseline.

**Regression isolation incident:** the first attempt cleared normal generated
extension dependencies. The [report](regression-suite/2026-11-21/ISOLATION.md)
records intact package files/24 wheels, separate working development libraries
and Rhys's intact "User Stuff" assessment. All 306 post-incident hashes stayed
unchanged. Normal dependency preparation remains untested/unrestored. The runner
now isolates all user resources. Regression output was 485 MB; alert above 5 GB.

[Stage 4B](phase6-installation/stage4b/README.md) and the
[native assessment](phase6-installation/stage4b/NATIVE_RESULT_2026-11-19.md)
retain installation evidence. Source launchers remain the development route;
ordinary extension activation/final entry UX are deferred. `Start_FRELLED` uses
an isolated profile; `Open_FRELLED` retains ordinary source behaviour. Preserve
CRLF Windows launchers, custom files and explicit relocation recovery. Do not
repeat installation sweeps/full regressions merely to build packages.

GPL-3.0-or-later and beta Qt Essentials/shiboken 6.9.3 pins/notices/sources are
unchanged. [Final Qt policy](phase6-installation/stage4a/QT_AND_LICENSING.md)
awaits beta feedback. Robert's navigation/pointer issues, Vojta's UHD 620 lag and
unclassified `EGL_BAD_ALLOC` remain open. Mac work is optional; worker ownership
refuses macOS.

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
