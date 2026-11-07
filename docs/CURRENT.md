# Current handoff — Phase 5 Stage 29 refinements, 2026-11-07

## Scope and next action

Rhys accepted legacy region import after confirming it works with actual legacy
data. See [legacy region evidence](phase5-developer-tools/stage29/LEGACY_REGIONS.md).
His Region mapping help edit is included unchanged. Region-import help remains
for him to update. Two issues remain before Stage 29 completion. Rhys will assign
them in a new conversation. Do not infer their scope from the Roadmap.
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

## Accepted Stage 29 legacy region import

`region_masks.read` detects seven-column BlenderMask and five-column WCSMask
legacy rows by filename prefix, preserving current-format masks. Optional headers,
whitespace and commas work. Names lose `_RegionWire` and follow current counters.
Existing conflict and transactional import rules remain. Legacy Blender X/Y/Z
and full widths are preserved, with Y spectral. `LegacyWorld` converts optical
km/s via Analysis WCS, using a 5×5-pixel sky box. Display convention is irrelevant.
The normal import applies spectral stretch once. No format-selection UI was added.
Validation: 98 background assertions, native checks and inspected meshes.
Rhys confirmed actual legacy data imports successfully. Large catalogues remain
unbenchmarked. No additional checks were run for this acceptance handoff.

## Stage 29 survey connectivity and colour layout

[Mirror/layout follow-up](phase5-developer-tools/stage29/SURVEY_MIRRORS_AND_LAYOUT.md):
metadata and cutouts try two CDS hosts, with named failures. Both hosts timed out
locally while provider sites responded. Rhys will retest later. Cache/validation
and Custom URL policies remain. Wide colour rows place “Reverse” in the final
quarter, with a separate label/dropdown. Narrow rows retain their heading and
68/32 split. Validation: 364 assertions and native captures. No live success claimed.

## Stage 29 colour controls

[Colour controls](phase5-developer-tools/stage29/COLOURS.md) supply saved “Reverse”
flags for eligible products and “Invert” for RGB/single-band surveys. Rhys verified
reversal apart from unavailable live surveys. Colour bars follow reversal. Source
cutouts and opacity remain separate. Old survey materials upgrade in place.
History captures applicable flags. Animation snapshots retain fixed reversal.
Original checks: 541 assertions, seven native screenshots and four isolated
positive/negative renders. Live survey verification and animation export remain
unperformed.

## Accepted Stage 29 renzograms and query links

`renzogram_geometry.py` supplies one mesh per region. 2D XY filters original channel
indices. XZ, ZY and 3D keep all contours. Legacy curves remain supported. Appearance,
ownership and vertex budgets remain, without an object-count cap. Query HTML sorts
names case-insensitively. Accepted: 252 assertions and native/M33 checks.
[Details](phase5-developer-tools/stage29/RENZOGRAMS.md).

## Accepted Stage 29 analysis and sparse investigation

`spectrum_plot.y_limit_channels` excludes baseline masks, includes the profile
window and respects the visible range. Eligible raw/baseline-subtracted values use
minimum minus 10% of their range. MAD upper padding, flat/empty fallbacks and
manual/unit/annotation controls remain. The spectrum and measurements are unchanged.

`flux_sum.calculate` accepts selected isosurfaces for “Arbitrary”, selecting finite
values strictly above physical thresholds inside parent bounds. Corrections,
history, editable voxels and separate results remain. Empty/over-budget requests
retain maps. Native M33 popup/export verified the corrected 162,706-voxel result.

“Point cloud voxels” in Safety limits now independently gates new voxel-map
generation: default 1,000,000, soft maximum 10,000,000, minimum 1 and its own
“Apply” checkbox. It covers mesh-containment and isosurface threshold paths,
independently of contour/surface vertices. Value/toggle persist with the viewer.
Both voxel-limit error paths identify the “Safety limits” panel for adjustment.

Rhys retained direct nth-slice sparse sampling and deferred statistical options
post-release after the NGC 2903 median comparison. Details and timings remain in
the linked analysis report.

Accepted checks: 47 scientific/Blender assertions, spectrum/flux regressions,
raw/subtracted plots, seven native M33 checks, 53 safety assertions and export
regressions. Coverage includes profile minima, voxel notices, popup/export,
separate budgets and save/reopen.

## Accepted Stage 29 first batch

Particle source directories save per scene. 2D Quick preview shows one central
original slice on a one-frame timeline. 3D preview keeps the shortest projection.
Leaving preview restores cached coverage or axes alone. Preview bundles cannot
replace full projections. Paired 3D reordering updates cached order without
rebuilding. Other structural operations retain staged builds. Accepted validation:
55 Blender checks, six GUI groups and feature/storage regressions.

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

[Storage report](phase5-developer-tools/stage27/README.md): exported PNG sets use
the durable Image Repository or project Assets/Cubes. Partial jobs are disposable.
Reuse/saving never relocate shared sets. Only explicit Project management actions
may move/delete them. Packing restores existing display without original FITS.
Analysis/new exports require FITS. Changed-source recovery needs Apply. External
copies/moves and live cross-instance recovery remain limitations.

[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md): native tools
and independent background-view controls remain session-specific. Jobs keep polling.
Verbose/logging start off. Invalid log replacements retain the working destination.
[Console fixes](phase5-developer-tools/stage27/CONSOLE_FIXES.md) cover Unicode,
stream restoration and contained startup/cleanup errors. Forced termination,
disk-full and broad platform behaviour remain untested.

[SIMBAD mirrors](phase5-developer-tools/stage27/SIMBAD_MIRRORS.md): shared
Strasbourg/Harvard races and temporary availability choice support navigation,
browser opening and basic/advanced queries. Queries pin the selected server;
ambiguous submissions are not replayed. Sesame remains a sky-only fallback.
Both-site failures preserve coordinates and identify endpoint failures.
Browser work runs off Blender's UI thread. NED behaviour is unchanged.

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
