# Current handoff — Phase 6 Stage 2 prototype complete, 2026-11-15

## Scope and next action

Rhys accepted Phase 5 on 13 November 2026. The checkpoint is `phase-5-complete`
on `phase3-project-assets`. `main` retains Phase 2. Preserve milestone tags. The
[pre-completion handoff](CURRENT_ARCHIVE_2026-11-13_PHASE5.md) retains the preceding
review state. [Backup scope](LOCAL_GIT.md#phase-5-completion--13-november-2026)
excludes external inputs, Blender, user projects and ignored outputs.

The agent-maintained [Installation Roadmap](../Installation%20Roadmap.md) records
Phase 6 stages, findings and recommendations. Rhys's main Roadmap remains separate
and unmodified. [Stage 1](phase6-installation/stage1/README.md) and the
[Stage 2 Windows prototype](phase6-installation/stage2/README.md) are complete for
their bounded scopes. Recommend Stage 3A: central interpreter/resource/dependency
lookup and child-only bootstrap through existing Windows workers, retaining
containment/cancellation. Await Rhys's assignment before implementing it.

Recommend separate Blender with launcher-selected user resources. Bundle pinned
dependencies in platform extension ZIPs through GitHub, with a separate developer
package. First-run working-folder selection should separate images from jobs/logs.
Preserve scientific behaviour and normal workflow. Stage 1's 27 conservative pins
have wheel candidates on Windows x64, Linux x64/glibc 2.34 and macOS ARM64/macOS 13.
Stage 2's clean Windows Blender confirms Python 3.13.13, NumPy 2.3.4 and OpenImageIO
3.1.13.1. A 150.24 MiB prototype installs 24 pinned wheels, reuses stock NumPy and
uses Qt Essentials/shiboken without the full metapackage/Addons. Imports, child
I/O, real spectrum window/export, restarts, three registration cycles, removal,
reinstall and an empty project reopening without embedded scripts passed.
The initial MAX_PATH failure was resolved with an isolated extended-path extension
root. Test products are under `../Beta Release Testing/`. Native Linux/Mac execution, licensing and
final support versions remain unverified. The full viewer is not yet an extension.
Official Blender 5.2.1 has no Intel Mac build. Windows-specific containment,
multiprocessing and animation tokens need porting. The saved template code-root,
working/settings folders, executable lookup and reopen launchers need release work.
The public [beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole
`origin`. The private `FRELLED_6_Development_Backup` is archived: no further pushes.
Preserve development history/tags without merging Phase 2 `main`. Stage 5 repository
setup has begun, but RTD and full release packages remain unconfigured. Plan to
rename the beta to `FRELLED--6` after validation. See the
[repository transition](LOCAL_GIT.md#phase-6-beta-repository--15-november-2026).
Only test tools, evidence and tracking documents changed. Hashes/file enumeration
matched for 293 protected runtime, blend, established distribution metadata and
normal Blender configuration files. No processes from the test installation
remained at the check. No production science/render/regression suite ran.
Typical-use benchmarks, broader GPU/other-machine/UX feedback and further VR work
retain their deferred scopes.

## Accepted checks and decisions

[Fresh full regression evidence](regression-suite/2026-11-13/README.md) records
173 passed, zero failed or blocked, plus 24 passing browser assertions. The full
profile ran at `8e01629` after the [small fix batches](regression-suite/2026-11-12/FIXES.md).
[Three focused additions](regression-suite/2026-11-13/FINAL_CHECKS.md) passed
35 single-slice/activation, 29 automatic-worker and five actual Blender shutdown
assertions. The maintained profile now has 176 entries, but those additions were
not followed by another full run. No settled checks should be repeated routinely.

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
ownership, broader GPU coverage and release dependency bundling remain unresolved.
Use `work_paths` for disposable outputs. Earlier raw Testing/Temp products may no
longer exist after Rhys's cleanup. Retained reports in Git remain the evidence.
Preserve supplied inputs, protected legacy sources, normal preferences and wanted
project/image assets. Do not infer permission to clean additional files.
