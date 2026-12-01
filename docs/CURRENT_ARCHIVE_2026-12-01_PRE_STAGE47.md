# Current handoff — Stage 46 spectral feedback, 2026-12-01

## Scope and next action

Rhys confirms all four original spectral feedback fixes work as intended through
the source launcher. "Spectral analysis" now has its own FITS chooser. Analysis
"Files" selections replace that choice, while spectral selections affect spectra
only. Displayed regions transfer through FITS world coordinates into the spectral
cube, including automatic ranges, masks and extraction footprints. This should
support a truncated display cube and a full-length spectral baseline without
reinterpreting the original channel numbers. Explicit widths use spectral-cube
pixels. Fitted positions transfer back to the displayed coordinate reference.
Other FRELLED panels become available once extraction finishes, while the plot
remains open. The "Range" tooltip explains pressing again for exact limits.
The final follow-up changes the "Manual" tooltip to the requested MIRIAD/mbspect
wording and excludes "Whole Cube" regions from automatic baseline masks.

[Stage 46](stage46-spectral-feedback/README.md) records implementation, evidence
and limits. Its final native Windows check passes 44 assertions, with 218 focused
spectral assertions also passing. Rhys confirms the world-coordinate behaviour
with different spectral cubes. The independent cube and channel-origin failure
class also have a numerical reproduction. **Next: review the two final spectral
refinements, then Rhys supplies the next feedback batch.** No new installer build, Linux packaging,
publication or push was requested. The existing Windows ZIP predates these fixes.

Development remains on `phase3-project-assets`. Phase 5 is accepted at
`phase-5-complete`. Main retains Phase 2. The public
[beta repository](https://github.com/RhysyT/FRELLED_6_Beta) is the sole origin.
The archived private backup must receive no pushes. Use local commits for
meaningful versions. [Git scope](LOCAL_GIT.md).

## Spectral implementation and checks

`viewer/spectrum_ui.py` owns the independent saved file choice, request snapshot,
file browser and preview lifecycle. `viewer/analysis.py` supplies one-way file
synchronisation. `viewer/spectrum_coordinates.py` transfers geometry between the
actual displayed manifest source and the spectral FITS file, using a common
frequency WCS and checking the inverse transfer. Without a loaded display,
Analysis supplies the region reference. Distinct cubes require usable sky and
spectral WCS. Manual limits retain their selected plot-axis units. Same-file
pixel-only use retains its existing route. No reference-frame correction is added.
Project README source records include the independent external FITS file.
Automatic mask contributors exclude the `WHOLE_CUBE` region type regardless of
its name or selection. Such regions remain available as analysis targets.

The final isolated run is `../Beta Release Testing/S46/r5`. It checks cropped/full
and descending spectral axes, changed spatial sampling, radio/frequency conversion,
a singleton Stokes axis, masks, widths, manual/automatic limits, fitted cursor and
region positions, actual worker extraction, visible Qt preview, available Blender
controls, cancellation and project save/reopen. It also checks the "Manual"
operator and selected/unselected renamed Whole Cube regions. The panel capture
was visually inspected. The test source is at 1,250 km/s. Its automatic X limits are
-750 to 3,250 km/s, with profile bounds 1,150 to 1,350 km/s.

Controls/refinement/lifecycle suites pass 88/69/61 assertions in S46/rg2,
including supplied M33 and NGC 2903 extraction and a Whole Cube baseline comparison.
The general runner stops on its
pre-existing stale script inventory. These focused suites ran through its
maintained execution wrapper with isolated resources instead. This is not a new
full regression run. Native checking used isolated resources and a checked
168-character expected product path. No test-owned Blender or Qt process remains.

A single spectral job/preview remains supported. Saves, project-folder changes
and spectral output renames retain their existing open-preview guards. The new
help section is a placeholder for Rhys. Other user help/manual/instruction edits
remain untouched. The [pre-Stage 46 handoff](CURRENT_ARCHIVE_2026-11-30_PRE_STAGE46.md)
preserves the preceding installation detail.

## Accepted Windows installation

Rhys accepts Stage 39 and the Windows self-contained direct installation. The
latest accepted ZIP is version `6.0.0-beta.20261130.2`, in
`../Beta Release Testing/B4/d47/packages`, built from source `a180cb9`.
[Stage 45](stage45-direct-install/README.md) and its
[cleanup follow-up](stage45-direct-install/CLEANUP_FOLLOWUP.md) retain evidence.
The original SciPy DLL-loading trigger remains unknown. The reproduced teardown
import bug was corrected in that candidate.

Native extension activation asks for a working folder once, then reuses its
per-extension setting. Disable/enable and updates preserve it. Uninstall removes
the setting but retains external projects. Native projects reopen through Blender
with the extension enabled. Source and isolated installed sessions retain their
launchers. Trusted script startup, session keymap and preference cleanup retain
the accepted behaviour. `Open_FRELLED.cmd` continues to read this source checkout,
so development needs a restart, without building or reinstalling a ZIP.

Source delivery remains exact upstream source links beside binary downloads,
with verified internal archives as fallback. Developer ZIP delivery is separate.
[Release policy](../LICENSING.md). Read the Docs, release automation and Linux
extension delivery remain deferred. No dependency reinstall is needed for these
spectral changes.

## Accepted renderer and retained limits

Eevee remains the default and Direct GPU optional. Rhys confirms practical gains
on Gallifrey with [Linux beta.6](phase6-installation/beta6/README.md), satisfactory
clipping and volume blinking. [Stage 39](stage39-direct-gpu/RESULT_39C.md),
[opaque drawing](stage39-direct-gpu/OPAQUE_RESULT.md) and
[scalar/colour basis](stage39-direct-gpu/RESULT_39A.md) retain bounded evidence.
Figures/animations use Eevee and restore state. Transparent ordering, cursor
occlusion, mesh artifacts and exact mixed-colour parity remain accepted limits.
Direct GPU requires the supported single-volume display path.

Float TIFF32/EXR32 transfers, cached per-volume pages and half precision retain
their passing evidence. Preserve selectable objects/outlines, colour inheritance,
independent channel filtering, visible-FITS slice cursor locking and exact clipped
map faces. [Storage](phase5-developer-tools/stage27/README.md) retains immutable
shared images, packed reopen and guarded relocation/deletion. Only confirmed
Project management operations may move/delete shared image sets.

The [21 November regression report](regression-suite/2026-11-21/README.md) retains
178 passing entries across a full run and focused reruns, plus 24 browser
assertions. [Accepted testing scope](regression-suite/2026-11-13/ACCEPTANCE_SCOPE.md)
excludes repeated live services, development-project backwards compatibility and
capacity stress runs. [HTML export](manual-export/README.md) retains its previous
54-page/259-link evidence. Rhys's newer help edits await re-export. NED async,
headset/VR, wider GPU coverage and asset recovery retain their existing limits.

Use `work_paths` for disposable outputs. Preserve supplied FITS, durable image
repositories, project assets and earlier retained evidence.
