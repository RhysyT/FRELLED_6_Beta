# Current handoff — Stage 4B Windows/Mint passed, 2026-11-19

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

The full Windows exercise passed installed science/save/reopen, two-frame
animation, native Qt/export/cancel, dependency refusal, update/remove/reinstall,
explicit profile/Blender relocation and editable-source startup. The enumerated
45 normal-preference/stock-metadata files match. Owned trees exit. Seven focused
checks and two controlled retry cases pass. Setup verifies installed content
and uses at most three fresh-process attempts after Blender's silent staging
failure. An existing invalid-metadata error now names the affected package.
All 5,498 consolidated upstream notice records match their original hashes.

Rhys selects **GPL-3.0-or-later** for FRELLED release code. First limited-beta
candidates use matched **Qt Essentials/shiboken 6.9.3**, preserving Mint access.
**Final Qt policy is deferred to actual limited-beta results**, including newer
Linux. Separate newer-Qt downloads remain an option if testing justifies them.
Qt 6.9's ended standard support is explicit in the
[assessment](phase6-installation/stage4a/QT_AND_LICENSING.md). Licence/notices and
the matching Qt/PySide source archives accompany the local candidates.
The established environment and historical manifests/pins remain unchanged.

The [native Mint assessment](phase6-installation/stage4b/NATIVE_RESULT_2026-11-19.md)
matches the issued package/check hashes and records passing FITS/map/save/reopen,
animation, native Qt/export/cancel, dependency refusal, update/remove/reinstall,
profile relocation and editable-source startup. All 36 enumerated protected files
match and owned controllers exit. Mint did not move Blender itself. Rhys also
reports manual installation and persistence in fresh Windows/Linux ZIP Blender,
plus passing preliminary Windows cube/display/spectrum use. Manual Linux M33
display is slow even after appending into an ordinary blend, and improves when
FITS is hidden. One initial load closed Blender, without recurrence on several
retries. Blank-viewer shader compilation exceeds ten seconds. Save/reopen,
spectra and external images work. Supplied system info confirms GT 640,
NVIDIA 470.141.03, OpenGL 4.6/OPENGL and X11. Rhys reports smooth M33 in 2D even
with heightfields, narrowing suspicion toward 3D transparent-stack drawing rather
than general GUI/geometry failure. Driver, material cost and memory causes remain
unseparated. A newer second Linux machine also displays M33 very slowly, but has
known TOPCAT graphics/UI problems and its system-info export fails with
`EGL_BAD_ALLOC`. Specifications are unavailable. A third, known-good Linux machine
is reportedly considerably better but still laggy compared with FRELLED 5.
The corrected third report identifies Intel UHD 620, Mesa 25.2.8,
OpenGL 4.6 and Wayland, on the same Blender build. A single NVIDIA-driver or
X11-specific explanation cannot account for both identified machines. Rhys
reports FRELLED 6 is much faster than 5 on Windows. Its GPU/backend remain unknown.
A FRELLED/Eevee interaction with graphics stacks remains in contention. Existing
half-precision textures and smaller-window comparisons can help isolate
memory/drawing cost.
No driver change, measured bottleneck or improvement is established. These issues
are unresolved by the tiny-cube pass.
The candidate panels require the supplied viewer scene: the setup kit's
"Install_FRELLED" prepares its dedicated profile, then "Start_FRELLED" opens
the layout. An ordinary Blender scene intentionally hides the panels. Rhys
accepts this for initial tests and defers a clearer final-release entry point.
Rhys confirms PowerShell can invoke existing `.cmd` files with `.\` and select
Blender through `$env:FRELLED_BLENDER`. No launcher change is needed.
**Next action: further manual testing and Linux display diagnosis.** No publication
or push is authorised. Mac work stays optional. Worker ownership refuses macOS.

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
