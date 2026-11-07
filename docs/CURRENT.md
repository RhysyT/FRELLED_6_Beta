# Current handoff — Phase 5 Stage 29 refinements, 2026-11-07

## Scope and next action

Rhys accepted the first remaining Stage 29 issue, axes offsets, with full
"Distance"/"Systemic" captions. Main "Sky coordinates" adds "Physical" and "Angular offset". Region
"WCS" exposes "Offset" instead of disabled physical fields. See
[offset axes and evidence](phase5-developer-tools/stage29/OFFSET_AXES.md).
The second issue awaits his assignment. Do not infer its scope from the Roadmap.
Rhys accepted legacy region import with actual data. His Region mapping help
edit remains unchanged. Region-import help remains for him to update.
Live survey verification remains deferred until CDS connectivity returns.
No additional survey fallbacks are authorised. Stage 29 remains open.
Do not implement other deferred features without instruction. Rhys accepted the
earlier [flux/results refinements](phase5-developer-tools/stage29/FLUX_POPUP_AND_VOXEL_LIMIT.md),
[analysis/sparse decisions](phase5-developer-tools/stage29/ANALYSIS_AND_SPARSE.md)
and [first batch](phase5-developer-tools/stage29/README.md).
Earlier handoff: [Stage 28 archive](CURRENT_ARCHIVE_2026-11-06_STAGE28.md).

Stage 27 is accepted. NED mirrors and independent NED name lookup remain deferred.

The branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. No push is authorised. Preserve
Rhys's Project management help and Roadmap.md contents. Existing Roadmap edits
may be included in local commits without changing them. See [local Git](LOCAL_GIT.md).

## Accepted Stage 29 axes offsets

Main physical offsets use the Analysis cube centre with saved manual distance,
units and optional systemic cz/H0 controls. "Distance" and "Systemic" use two rows in the
narrower panel and appear only for "Physical". Parameter changes apply with
"Redraw". Region physical behaviour remains. Angular offsets use the cube or
region centre with automatic arcsec/arcmin/degree units and signed numeric ticks.
Spectral conventions/ticks remain. Region settings are independent of main
offset modes. Other analysis tasks retain absolute native sky coordinates.

Implementation: `physical_axes.py`, `coordinates.py`, `analysis.py`, `mapping.py`,
`region_axes.py` and `region_history.py`. Removed redundant text and clarified
"Analysis FITS file" tooltips.

Validation: 72 new checks, 62 physical-region and 348 region regressions passed,
including saved settings/snapshots and selected-only redraw. Inspected seven
native captures at 300-pixel main and 509-pixel region widths. Fields fit on two
rows. Full-suite/performance checks were not run. Details are in the linked report.

## Accepted Stage 29 legacy region import

[Legacy import](phase5-developer-tools/stage29/LEGACY_REGIONS.md) detects
BlenderMask/WCSMask rows by filename prefix, retaining current-format masks and
transaction rules. Blender Y remains spectral. LegacyWorld converts optical km/s
through Analysis WCS with a 5×5-pixel sky box. Stretch applies once. Accepted:
98 assertions, native checks, meshes and Rhys's actual-data verification.
Large catalogues remain unbenchmarked.

## Stage 29 survey connectivity and colour layout

[Mirror/layout follow-up](phase5-developer-tools/stage29/SURVEY_MIRRORS_AND_LAYOUT.md):
metadata and cutouts try two CDS hosts, with named failures. Both hosts timed out
locally while provider sites responded. Rhys will retest later. Cache/validation
and Custom URL policies remain. Wide colour rows place “Reverse” in the final
quarter, with a separate label/dropdown. Narrow rows retain their heading and
68/32 split. Validation: 364 assertions and native captures. No live success claimed.

## Stage 29 colour controls

[Colour controls](phase5-developer-tools/stage29/COLOURS.md) save “Reverse” for
eligible products and “Invert” for surveys. Colour bars, history and animation
snapshots follow applicable flags. Rhys verified reversal apart from unavailable
live surveys. Original checks: 541 assertions, seven native screenshots and four
renders. Live survey verification and animation export remain unperformed.

## Accepted Stage 29 renzograms and query links

`renzogram_geometry.py` supplies one mesh per region. 2D XY filters original channel
indices. XZ, ZY and 3D keep all contours. Legacy curves remain supported. Appearance,
ownership and vertex budgets remain, without an object-count cap. Query HTML sorts
names case-insensitively. Accepted: 252 assertions and native/M33 checks.
[Details](phase5-developer-tools/stage29/RENZOGRAMS.md).

## Accepted Stage 29 analysis and sparse investigation

Spectrum lower limits use eligible raw/subtracted minima minus 10% of their
range, respecting visible/profile windows and baseline masks. MAD upper padding,
fallbacks and existing controls remain.

“Arbitrary” flux accepts selected isosurfaces, using finite voxels strictly above
physical thresholds within parent bounds. Empty/over-budget requests retain maps.
Native M33 popup/export verified the corrected 162,706-voxel result.

Saved “Point cloud voxels” independently gates voxel generation, covering both
mesh-containment and isosurface paths. Default 1,000,000, soft maximum 10,000,000,
minimum 1, with its own “Apply”. Errors identify “Safety limits”.

Rhys retained nth-slice sampling and deferred statistical options after the
NGC 2903 median comparison. Details remain in the linked report.

Accepted: 47 science/Blender assertions, spectrum/flux regressions and plots,
seven native checks, 53 safety assertions, exports and save/reopen.

## Accepted Stage 29 first batch

Particle directories save per scene. 2D Quick preview shows one central slice
on a one-frame timeline. 3D keeps the shortest projection. Leaving preview restores
cached coverage or axes alone. Preview cannot replace full bundles. Paired 3D
reordering uses cached order. Accepted: 55 checks, six GUI groups and regressions.

## Accepted Stage 28 controls

[Component controls](phase5-developer-tools/stage28/README.md) supply visibility/
selectability in FITS Management for eight groups, including GPU particles/vectors
and all scene cameras. Generated maps includes region axes, colour bars, survey
maps and regional vectors.

`component_controls.py` and `component_visibility.py` preserve saved local policies.
Object lookup is case-sensitive. Centring uses evaluated bounds or Blender's native
cursor operator. Accepted validation: 64 assertions, native checks, sparse M33,
save/reopen and seven regressions. Full animation, large scenes and linked
multi-scene behaviour remain untested. Collection/shared-object restrictions apply.

## Stage 27 retained behaviour

[Storage](phase5-developer-tools/stage27/README.md): PNG sets use the durable Image
Repository or project Assets/Cubes. Only explicit Project management actions may
move/delete shared sets. Packing restores display without FITS, which analysis/new
exports still need. Changed sources need Apply. External moves/copies and live
cross-instance recovery remain limitations.

[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md) remain
session-specific. Verbose/logging start off. [Console fixes](phase5-developer-tools/stage27/CONSOLE_FIXES.md)
cover Unicode, stream restoration and contained startup/cleanup errors. Forced
termination, disk-full and broader platforms remain untested.

[SIMBAD mirrors](phase5-developer-tools/stage27/SIMBAD_MIRRORS.md) use shared
Strasbourg/Harvard races and temporary choice. Queries pin the server and never
replay ambiguous submissions. Sesame remains sky-only. Both-site failures retain
coordinates and identify endpoints. Browser work runs off the UI thread.

## Earlier features and preservation

[Stage 26](phase5-developer-tools/stage26/README.md) records saved safety limits
and combined imports. Earlier accepted features remain in
[the preceding handoff](CURRENT_ARCHIVE_2026-11-04_STAGE26.md). Particle image
occlusion, regional-vector export/animation ownership, broader GPU coverage and
release dependency bundling remain unresolved. Use the evidence index as needed.

Keep disposable outputs outside this checkout through work_paths. Preserve FITS
inputs, protected legacy sources, earlier evidence and user preferences. Shared
cube images are durable assets, removable only through explicitly authorised
management actions. Stage 29 used isolated TEMP configurations, settings and
repositories, and did not clean up user data or production image sets.
