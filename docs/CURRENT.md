# Current handoff — Direct GPU volume blinking and float images, 2026-11-30

## Scope and next action

Phase 5 is accepted at `phase-5-complete` on `phase3-project-assets`; `main`
retains Phase 2. Preserve tags. The public [beta repository](https://github.com/RhysyT/FRELLED_6_Beta)
is the sole `origin`. Only local commits are authorised. No publication or push.
The private backup is archived. [Git scope](LOCAL_GIT.md).

**Stage 38 and the bounded opaque renderer are accepted. Eevee remains the
default and Direct GPU remains an option.** Rhys confirms excellent large-cube
gains, reduced/absent GUI lag and no appreciable opaque-pass cost on his machine.
Cuboids and opaque/transparent plane maps are useful. Isosurfaces require FITS
hidden in his review. General transparent ordering remains deferred. Keeping the
option does not depend on Gallifrey gains or full occlusion.

**Stage 39C is accepted. Rhys confirms significant Direct GPU gains over Eevee
lookup on Gallifrey with [Linux beta.6](phase6-installation/beta6/README.md).**
It remains slower than TIMEWIMEY but considerably more usable. This is practical
review, not measured FPS. GitHub Release delivery and a pure installation test
remain planned. Rhys confirms smooth
VC1 region clipping, including real-time scaling, and correct camera views.
[Stage 39C](stage39-direct-gpu/RESULT_39C.md): Direct GPU
now supports viewport, selected-region and camera clipping with the existing
definitions. Region/camera clipping remains FITS-only. Figures/animations visibly
use Eevee, with success/cancellation/failure restoration checked. 27 focused
39C checks, the updated 51-check integration suite and 14 controlled opaque/map
checks pass. Matched clipping images and a moving two-frame native animation
have evidence. Offline annotations, surveys, particles and vectors draw, with
limitations explicitly recorded. Cursor occlusion, mesh artifacts and exact
mixed colour parity remain accepted limits. No speculative artifact correction
or replacement cursor was added. No push or test-owned Blender remains.
Six main feature jobs retain about 72 MB. Enabling "Region clip" now
switches the single active selected region to wire once. Later display overrides
are retained. Five isolated Blender checks pass for this small follow-up.

**Stage 39 follow-up is accepted.** Rhys confirms that Direct GPU blinking works
very nicely and considers the existing Gallifrey engine validation sufficient.
The Encoding panel now gives the renderer selector a hover description and omits
the Direct GPU status text. "Half precision textures" uses a standard Blender
checkbox for both renderers. Its UI property requests confirmation before changing
the actual precision setting when Direct GPU is selected. The focused Windows
check passed 34 assertions with this property, including confirmation and
cancellation. The `G39/half2` job under Beta Release Testing also retains a
visually inspected Encoding panel capture and exited cleanly. The
[Direct GPU technical page](../FRELLED%206/docs/manual/technical-direct-GPU.md)
describes exclusive eye buttons for blinking, the distinction between visibility
and the row being edited, and the floating-point TIFF32/EXR32 transfer. PNG8 and
PNG16 retain the lookup. Per-volume pages are cached after first use. Simultaneous
display still uses Eevee. The FRELLED controls for 2D, paired components, velocity
colouring, half precision, solid/wire shading and VR ask before switching. Standard/sRGB
remains the supported colour conversion. A warning allows deliberately approximate
display when choosing Direct GPU with other Blender colour settings. Rhys owns the
help edits and HTML rebuild.

The [blink and precision check](../tools/check_stage39_blink.py) passed 33 Windows
Blender assertions, including a mouse click in the production panel, popup
cancellation/confirmation, cached switching and real float image exports. Both
float formats distinguished samples inside one PNG16 step. The 51-check renderer
integration run also passed. Final reports and screenshots are in the isolated
`G39/blinkg` and `G39/blinkh` jobs under Beta Release Testing. Earlier fixture
variants reported a native shutdown error while manipulating the sidebar for
screenshots. Both final runs exited cleanly. Gallifrey has the earlier beta.6 build.

Bounds retains picking/outlines. Packed reopen, copies, undo, multiple views/windows and teardown
retain evidence. All projections prepare before custom drawing and stay cached
for rotation. Hardware allocation limits remain. Opaque maps cover invalid pixels,
while transparent maps retain masks. [39B](stage39-direct-gpu/RESULT_39B.md),
[opaque depth/cost](stage39-direct-gpu/OPAQUE_RESULT.md) and
[39A scalar/colour basis](stage39-direct-gpu/RESULT_39A.md) retain details.
The measured M33 opaque-pass cost is not presented FPS or a large-cube/platform
benchmark. [Plan](stage39-direct-gpu/PLAN.md).

**Limited beta testing continues.** Linux beta.5's listed revisions are confirmed
on Gallifrey. Windows remains at beta.4. Tester feedback is pending.

Rhys accepts the [OS](phase6-installation/beta-os-fixes/README.md),
[UX](phase6-installation/beta-ux-refinements/README.md),
[survey/channel](phase6-installation/beta-channel-lock/README.md) and
[fractional-map](phase6-installation/beta-map-boundaries/README.md) refinements.
Preserve channel filtering independently of "Show FITS", cursor slice locking
only with visible FITS, and exact clipped image-map faces/native-pixel UVs.
Existing maps need regeneration. Scientific selections and "Default" coordinates
are unchanged.

Accepted [installation refinements](phase6-installation/beta-installation-controls/README.md)
have **74 passing checks**. Blender 5.3.0 has basic manual evidence only.

Accepted [advanced queries](phase6-installation/beta-advanced-queries/README.md)
have **223 passing checks**. Preserve SIMBAD scalar/named-array handling, small
NED sync, **10-check** waits and large/expert async queries.

[NED diagnosis](phase6-installation/beta-ned-diagnosis/README.md): verified HTTPS
resumed, but async remained queued while sync worked. Cause unknown. No workaround.

[Project declaration](phase6-installation/beta-project-declaration/README.md) keeps
central images without a popup and saves automatically. **18 Windows GUI checks
pass**. Manual movement and foreign-image prompts remain.

[HTML export](manual-export/README.md) generates `FRELLED 6/docs/HTML_manual/`
from `guides`, `help` and `manual`, with one top-level index. **22 checks pass**.
Rhys accepted the **54-page**, warning-free export with **259 checked links**.
Beta.5 and source **`ebf8836`** retain the approved export also used in beta.6.
Rhys's new help edits and the revised Direct GPU technical page await HTML re-export.

**Latest delivery:** [Linux beta.6](phase6-installation/beta6/README.md),
`../Beta Release Testing/B4/n29/packages/`, source **`536599f`**. **40 package
checks pass**, with **365 protected files unchanged**. Direct GPU through 39C
and the wireframe-on-enable refinement are included. Rhys's native Linux renderer
review is positive. A pure installation test and broader checks remain separate.
[Beta.5's 13 native checks](phase6-installation/beta5/NATIVE_RESULT_2026-11-27.md)
retain their earlier scope.
The manifest uses the extension-system floor (4.2.0) without an upper cap, not a
compatibility claim. Qt/dependency pins are unchanged. Outputs total about
**4.46 GB**, without cleanup. This is the existing nested-ZIP setup and companion
source delivery. No publication, install, dependency changes or downloads.

No further rebuild or cleanup is requested. Earlier [beta.5](phase6-installation/beta5/README.md)
and [beta.4 packages](phase6-installation/beta4/README.md) remain in `B4/n27` and
`B4/n23`. Versioned prebuilt GitHub Release ZIPs are the accepted next distribution
strategy. No public reconstruction script or ZIP-layout change is requested.

**Separate feasibility work, ready for review:** the [VC1 map-shader probe](map-shader-probe/README.md)
compares spatial division and subtraction/division in Direct GPU and the Eevee
lookup graph, using all three full-resolution PNG stacks. Arithmetic division
costs up to about 17% in Direct GPU and usually 6–23% in Eevee on the RTX 2060.
The report retains a higher short Eevee sample, its longer repeat and neutral-map
controls. CPU/GPU scalar checks and inspected composites support the bounded
experiment. No production feature, noise estimator or package was changed.
The [pre-Stage 39 handoff](CURRENT_ARCHIVE_2026-11-27_PRE_STAGE39.md)
preserves delivery detail and links to earlier package/manual context.

Gallifrey's lookup shader with viewport pixel size 2 and sparse factor 1 is accepted.
[Production follow-up](phase6-installation/render-probe/PRODUCTION_LOOKUP.md).
Preserve precision colours, scheme inheritance, grey controls, boxed menus, green file buttons and
the compact notification. `lookup_transfer.py` serves full-precision
single-volume PNG8/PNG16 3D; other paths retain the existing shader.

The [isolation incident](regression-suite/2026-11-21/ISOLATION.md) requires existing
separate user-resource directories. Normal dependency preparation remains
untested/unrestored. Preserve libraries, inputs and durable repositories.
Smart App Control/free signing is deferred. GPL-3.0-or-later and Qt
Essentials/shiboken 6.9.3 pins are unchanged.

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
