# Current handoff — shader regression preflight, 2026-11-21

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

**Production Eevee lookup is integrated, pending Rhys's full-viewer review on Gallifrey.**
Rhys reports faster, quieter local display, including NGC 2903 and VLAGPS.
[21 November refinements](phase6-installation/render-probe/LOOKUP_REFINEMENTS.md)
fix stale appearance banks on precision changes and inherit the current scheme
on first use of the other mode, retaining independent choices thereafter. Rhys
selected filled grey toggles with grey boxed menu entries. File buttons remain
green. The storage notification is narrower, wraps its text, has one "Close"
button and a brighter "Open project management" action that dismisses it.
Focused API and actual-checkbox/live-M33 checks passed. **Rhys accepted these
refinements on 21 November**, confirming the visual appearance, independent 2D/3D
schemes and full → half colour preservation. Grey menu boxes are acceptable.
Further styling experiments or radical colour changes are not warranted.

Rhys confirms the [packing/startup fixes](phase6-installation/render-probe/LOOKUP_FOLLOWUP.md).
Source launchers remain the development route. Ordinary extension activation is
deferred. Existing Linux **6.0.0-beta.2** (`B4/lk1/packages/`, source `59548d6`)
predates these refinements. Rhys requested a shader-related test preflight, a full
regression run, then Windows/Linux ZIP rebuilds, but explicitly instructed this
pass to **stop after the preflight**. The [preflight report](regression-suite/2026-11-21/PREFLIGHT.md)
records unchanged older assertions, two newly scheduled self-contained lookup
checks and the repaired inventory. Static audit/selection checks pass. **No
regression entries or package builds ran. Await Rhys before starting the full
run.** Installation sweeps remain separate. Track new output
and alert Rhys above 5 GB. The inventory
identifies 2.15 GB of removable staging and a 190 MB extraction. No cleanup was
performed. Small fixtures remain useful through Monday.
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
does not establish full-viewer performance. GT 640/NVIDIA 470 remains below
Blender 5's support baseline. Direct GPU integration is deferred.

Stage 3 is accepted for Windows/Mint; the
[native closeout](phase6-installation/stage3m/NATIVE_RESULT_2026-11-18.md)
retains 131 checks and Stage 3L retains 143. Do not repeat settled installation
or full regressions just to build packages. `Start_FRELLED` uses an isolated
source profile; `Open_FRELLED` retains ordinary source behaviour. Repository
preferences persist. Windows launchers require CRLF. Owned launchers retain
fixed locations and explicit relocation recovery; custom files stay protected.

Robert's navigation/pointer issues remain open. Vojta's UHD 620 is laggy on both
OSs; his workstation's `EGL_BAD_ALLOC` remains unclassified. Mac work is optional
and worker ownership refuses macOS.

## Accepted checks and decisions

[Fresh full regression evidence](regression-suite/2026-11-13/README.md) records
173 passed, zero failed or blocked, plus 24 passing browser assertions. The full
profile ran at `8e01629` after the [small fix batches](regression-suite/2026-11-12/FIXES.md).
[Three focused additions](regression-suite/2026-11-13/FINAL_CHECKS.md) passed
35 single-slice/activation, 29 automatic-worker and five actual Blender shutdown
assertions. The maintained profile now has 178 entries, without another full run.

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
