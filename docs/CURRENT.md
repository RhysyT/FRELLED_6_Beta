# Current handoff — Stage 3H assessed, Stage 3I startup check ready, 2026-11-18

## Scope and next action

Phase 5 is accepted at `phase-5-complete` on `phase3-project-assets`. `main`
retains Phase 2. Preserve tags. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole `origin`.
Only local commits are authorised. The private backup is archived. See [Git scope](LOCAL_GIT.md).

[Stages 3B](phase6-installation/stage3b/README.md),
[3C](phase6-installation/stage3c/README.md) and
[3D](phase6-installation/stage3d/README.md) retain passing Windows/Mint lifecycle,
science-worker and experimental Qt evidence.

**Next action:** transfer `Beta Release Testing/Packages/FRELLED_Linux_Stage3I_Installed_r4.zip`
(about 771 KiB), extract beside the retained Stage 3H folder and follow
[Stage 3I instructions](phase6-installation/stage3i/INSTRUCTIONS.txt). No clicks
are needed. Return the ASCII report and `first-viewer.png`/`reopen-viewer.png`.
Native Mint Stage 3I remains pending.
The [r3 assessment and r4 follow-up](phase6-installation/stage3i/FOLLOWUP_R4.md)
show setup still queued when the old observer demanded an active runtime.
The test now waits for setup completion and active tick, with a 60-second timeout.
No production code changed in r4. Windows passed 39 checks with controlled delayed
setup in both phases, recording pending-to-ready transitions. Native Linux
confirmation remains required. Preferences, 88 metadata files and bundles were
unchanged. Owned trees were empty. No test processes remained.
Stage-named ZIP roots are verified. Actual r3 extraction passed.
No FITS/Qt repeat is requested. Keep Qt 6.9.3 experimental. Pins remain 6.11.2.

Mint's glibc 2.31 cannot use accepted Qt 6.11.2 (needs 2.34). Keep the earlier
C/Qt/Cursor/E-r2/F/G/H jobs and private dependencies. The
[Stage 3D handoff](phase6-installation/stage3d/NATIVE_RESULT_2026-11-18.md) retains
the experimental dependency boundary.

[Stage 3E's assessed result](phase6-installation/stage3e/NATIVE_RESULT_2026-11-18.md)
completes Windows/Mint FITS-to-Qt integration (23 assertions each). Quick preview
retained manual 0–100/low opacity, explaining M33's poor contrast. No display fix.

[Stage 3F's Mint assessment](phase6-installation/stage3f/NATIVE_RESULT_2026-11-18.md)
passes 22 source/project launcher assertions, including punctuation/Unicode
reopening and preservation. No repeat needed.

[Stage 3G](phase6-installation/stage3g/NATIVE_RESULT_2026-11-18.md) passes native
folder confirmation. The shortened dialog wording is implemented.

`Start_FRELLED` remains the opt-in source-profile route. `Open_FRELLED` retains
ordinary source behaviour. Durable images use "Image Repository", jobs/logs use
"Work", and explicit repository choices persist. Windows launchers require
CRLF, with old owned files updated on resave and custom files protected.

[Stage 3H](phase6-installation/stage3h/NATIVE_RESULT_2026-11-18.md) passes 61 native
installed-lifecycle assertions with preservation and visual evidence.

[Stage 3I](phase6-installation/stage3i/README.md) connects installed startup and
supported saves to the isolated profile and generated project launchers.
`launch_profile.py --extension-module` enables installed code before file load.
`saving.py` and `project_launchers.py` retain installed paths and profile in reopen
files. The initial 35 Windows integration, 21 source-profile, 21 source-launcher
and six launcher/boundary checks remain retained. Latest checks are above.

Dependencies still come from test-only startup preparation. The script-free
template is constructed from the clean development layout. Installed launchers
retain fixed installation/profile/Blender locations. Combined managed dependency
startup/update/removal is next. Activation error rollback is not production-ready.
Linux process ownership retains monitored limits and requires its supervisor
and `/proc`. Qt/native-library policy, animation ownership, OS-native dialogs,
broader GPU/Mac checks, licensing, release packages and RTD remain separate.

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
ownership, broader GPU coverage and release dependency bundling remain unresolved.
Use `work_paths` for disposable outputs. Retained Git reports cover earlier
Testing/Temp products removed by Rhys. Preserve inputs, legacy sources,
preferences and wanted assets. No additional cleanup is authorised.
