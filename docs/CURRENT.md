# Current handoff — Stage 45 Windows direct installation, 2026-11-30

## Scope and next action

Rhys accepts **Stage 39 as complete** and requests a Windows direct-install
extension before a Linux/Gallifrey version. Stage 45 now supplies the native
installation entry point. The final dated Windows candidate includes the tested
preference-persistence refinement and has **passed Windows review**.
Rhys confirms loading, source resolution, basic visualisation and project folders.
His subsequent `.2` review also confirms disable/enable folder persistence, full
save/reopen state including regions/maps, spectral plots, existing launchers and
complete restart. The intermittent startup error has not recurred. It exposed a teardown import bug.
The [cleanup follow-up](stage45-direct-install/CLEANUP_FOLLOWUP.md) records the
reproduced cleanup failure. Windows `.2` is ready with 53 focused native assertions,
11 actual-code upgrade assertions and 27 delivery checks passing. The original
SciPy DLL-loading trigger remains unknown.
**Next: production-code fixes from first user feedback reports**, which Rhys will
supply in a new conversation. Defer the Linux extension build until those fixes
are ready. Read the Docs and GitHub release automation remain separate.
No push or publication has been performed or authorised here.

Source delivery is agreed: exact upstream source links beside binary downloads,
with verified internal archives retained as a fallback. No routine duplicate
source uploads. Maintain access if upstream disappears. The developer ZIP remains
separate. [Release policy](../LICENSING.md). Builders still generate source
companions, pending later publishing changes.

Development remains on phase3-project-assets. Phase 5 is accepted at
phase-5-complete. Main retains Phase 2. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole origin.
The archived private backup must receive no pushes. Local commits remain the
development contract. [Git scope](LOCAL_GIT.md).

## Stage 45 implementation and candidate

[The Stage 45 report](stage45-direct-install/README.md) records the implementation,
package provenance and focused checks. [extension_entry.py](../FRELLED%206/extension_entry.py)
provides first-run setup, persistent working-folder settings, Preferences controls
and the native Help entries. The installed wrapper selects it for ordinary
extension activation. Explicit isolated installed launches retain their original
route, and source startup remains authoritative.

First activation asks for a working folder. Later activations reuse it without
repeating the chooser. Cancelling leaves Blender usable, with setup available
through "Help" → "Open FRELLED interface" or the extension's Preferences.
Settings use Blender's per-extension user directory, outside installed code.
Updates retain the setting. Native uninstall removes extension settings but
retains the external working directory and project. Reinstall is a first run.

FRELLED opens the script-free template as a new unsaved file. Blender's native
Save/Don't Save/Cancel dialog protects existing unsaved work. Direct-install
projects save through the existing save implementation and reopen through
Blender with the extension enabled. They do not generate CMD reopening launchers.
Source and isolated installed sessions keep their launchers. Session keymap,
appearance and environment cleanup retain the previous values on disable.
When preference autosaving is enabled, the extension saves its enabled choice
before the viewer temporarily suspends autosaving for its session appearance.

The Help menu now groups "Open FRELLED interface" and "Report a FRELLED issue"
under FRELLED, followed by the existing Blender entries. A published FRELLED
manual link remains part of the Read the Docs work.

The builder's --direct-install option adds a directly installable Windows ZIP
beside its existing setup/developer/third-party-source outputs. Date-bearing
version 6.0.0-beta.20261130.2 precedes the eventual stable 6.0.0. The latest build
is in B4/d47/packages under Beta Release Testing, from source a180cb9. The direct
Windows ZIP is 159,653,364 bytes. Earlier artifacts remain in B4/d45 and B4/d46.
Qt/shiboken 6.9.3, the 24 Windows wheel pins and the existing
manifest policy remain unchanged. No downloads or established dependency
installation changes were needed. Full HTML manual/example delivery is separate.
Rhys's uncommitted help/manual edits remain untouched.

The original `.1` ZIP passes **110 native assertions** in S45/m, covering FITS
loading, an independently checked peak map, save/reopen, two-frame animation,
repeated disable/enable, source handover, the legacy wrapper, updates, removal,
fresh-process dependency cleanup and reinstallation. A separate first-run/restart
run in S45/n passes **11 assertions** without a test-script preference save.
Its archive audit passes **27 checks**. All 385 runtime-test protected files
and 386 build-test protected files are unchanged. Four final UI captures were
visually inspected. No stock test Blender process remains. Reports, checksums and
screenshots are retained in the Stage 45 report. Windows user review is next.

All tests use stock Blender 5.2.1 in the authorised Beta Release Testing folder
with explicit isolated resources. Ordinary extension paths work at the checked
depth, without the launcher's Windows namespace prefix. This does not establish
arbitrarily long installation paths. The longest expected build path is 233
characters. No normal Blender configuration, registry, PATH or system Python
changes were made.

## Accepted renderer and scientific behaviour

Eevee remains the default and Direct GPU remains optional. Rhys confirms
significant practical gains on Gallifrey with
[Linux beta.6](phase6-installation/beta6/README.md), satisfactory clipping and
volume blinking, and accepts the existing engine validation.
[Stage 39](stage39-direct-gpu/RESULT_39C.md),
[opaque drawing](stage39-direct-gpu/OPAQUE_RESULT.md) and
[scalar/colour basis](stage39-direct-gpu/RESULT_39A.md) retain bounded evidence.
Figures and animations use Eevee and restore state. General transparent ordering,
cursor occlusion, mesh artifacts and exact mixed-colour parity remain accepted
limits. Direct GPU still requires the single-volume supported display path.

Float TIFF32/EXR32 transfers, cached per-volume pages and the standard half-precision
checkbox retain their passing focused evidence. The latest checkbox check passed
34 assertions. The earlier 51-check integration suite and 14 controlled opaque/map
checks passed. Rhys owns the help edits and HTML re-export.

Preserve selectable objects/outlines, accepted panel wording, colour inheritance,
channel filtering independently of "Show FITS", visible-FITS slice cursor locking
and exact clipped/native-pixel map faces. Existing affected maps need regeneration.
[Storage](phase5-developer-tools/stage27/README.md) retains immutable shared images,
packed reopen, guarded relocation/deletion and the external-FITS analysis contract.
Only confirmed Project management operations may move/delete shared image sets.

## Retained evidence and limits

The [21 November regression report](regression-suite/2026-11-21/README.md) retains
178 passing entries across the full run and focused reruns, plus 24 browser
assertions. This is not a clean single full-profile pass.
[Accepted testing scope](regression-suite/2026-11-13/ACCEPTANCE_SCOPE.md) excludes
repeated live services, development-project backwards compatibility and capacity
stress runs. Stage 45 does not repeat those scientific/performance benchmarks.

The [HTML exporter](manual-export/README.md) retains the accepted 54-page,
warning-free export and 259 checked links. New help edits await re-export.
[NED async diagnosis](phase6-installation/beta-ned-diagnosis/README.md), headset/VR
work, broader GPU coverage and external asset relocation/recovery retain their
previous limits. The map-shader feasibility probe remains separate from production.

[The pre-Stage 45 handoff](CURRENT_ARCHIVE_2026-11-30_PRE_STAGE45.md) preserves the
previous package locations, accepted beta refinements and detailed feature links.
Use work_paths for disposable outputs. Preserve prior evidence, supplied FITS,
durable repositories and user assets. No cleanup or Linux build is requested yet.
