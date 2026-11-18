# Current handoff — Stage 3E assessed, Stage 3F Mint launcher check ready, 2026-11-18

## Scope and next action

Phase 5 is accepted at `phase-5-complete` on `phase3-project-assets`. `main`
retains Phase 2. Preserve tags. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole `origin`.
Only local commits are authorised. The private backup is archived. See [Git scope](LOCAL_GIT.md).

[Stages 3B](phase6-installation/stage3b/README.md),
[3C](phase6-installation/stage3c/README.md) and
[3D](phase6-installation/stage3d/README.md) have passing bounded Windows/Mint
lifecycle, non-Qt science-worker and experimental Qt evidence. The private cursor
library resolved Mint's X11 blocker. Rhys reports a normal spectrum window.

**Next action:** transfer `Beta Release Testing/Packages/FRELLED_Linux_Stage3F_Launchers.zip`
(751.3 KiB), extract beside the retained C/r2 folders and run the known-path
command in [Stage 3F instructions](phase6-installation/stage3f/INSTRUCTIONS.txt).
Return its ASCII report. This checks source-launcher startup and saved-project
reopening without repeating FITS conversion or Qt work. Native Linux Stage 3F
is pending. Keep Qt 6.9.3 experimental. Release pins remain 6.11.2.

Qt 6.9.3 targets glibc 2.28 and ran on Mint's 2.31. Accepted 6.11.2 needs 2.34.
Private cursor lookup remains child-only. No release/support exception occurred.
Keep the earlier C/Qt/Cursor folders and jobs. Their
[native result/handoff](phase6-installation/stage3d/NATIVE_RESULT_2026-11-18.md)
retains the earlier chooser observation. Also keep the passing Stage 3E r2 job
and private-dependencies folder, reused read-only by Stage 3F.

[Stage 3E's assessed result](phase6-installation/stage3e/NATIVE_RESULT_2026-11-18.md)
completes its bounded Windows/Mint source-viewer scope: 23 passing assertions per
platform: 80-map XY preview, real FITS-to-native-Qt extraction, closure and
cancellation before extraction. Spectral rounding is negligible (about 1e-7 native
units). Mint used private cursor lookup with xcb. Preferences, 36 stock metadata
files and bundles/input were unchanged. Spectrum screenshots are readable.
The Blender image caught shader compilation. Rhys later saw M33. Quick preview's
manual 0–100 and low opacity explain poor contrast.

[Stage 3F](phase6-installation/stage3f/README.md) adds source `.sh` launchers and
platform-specific saved reopen files through `viewer/project_launchers.py` and
`saving.write_launcher`. Windows output remains byte-identical. Eighteen shell
checks cover quoting, relocation, errors and custom-file protection. Isolated
Windows Blender passed 22 supported save/reopen assertions. Preferences, 88
stock/private metadata files and bundles were unchanged. No test processes remain.
Linux dispatch is pending. Scientific/display defaults are unchanged.

Resources/settings/caches are isolated. Qt uses the maintained child bootstrap and
ownership APIs. Stage 3E adds a private site outside Blender's extension tree to
Blender and explicitly supplies it to worker discovery. It is a source-viewer
wrapper, not an installed extension. Stage 3F likewise uses explicit private-site
test preparation. Linux retains monitored process-budget abort, requiring a working
supervisor and `/proc`. Installed extensions, dedicated isolated launchers,
first-run working folders, OS-native dialogs, animations, broader GPU, Mac, licensing,
packages and RTD remain separate. No completed suites were repeated.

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
