# Current handoff — Phase 5 Stage 29 refinements, 2026-11-07

## Scope and next action

The current assignment adds region-name ordering to query HTML and XY channel
visibility to renzograms. New renzograms use one mesh per region with evaluated
channel filtering, following the requested investigation. No object-count limit
is needed for this implementation. See [renzogram evidence](phase5-developer-tools/stage29/RENZOGRAMS.md).
This assignment awaits Rhys's review. Stage 29 as a whole is not complete.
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

## Stage 29 renzograms and query links

`renzogram_geometry.py` builds one editable edge mesh per region. Named channel
and colour attributes feed Geometry Nodes which filter channels before converting
edges into four-sided contour tubes. XY in 2D resolves original channels from the
display manifest, including sparse/preview indices. XZ, ZY and 3D keep all channels.
The projection/frame path updates visibility without waiting for the live timer.
Saved legacy curves also receive channel visibility without conversion.
Thickness, colours, stretch, ownership, legends, selection and transactional
generation remain available. Removing maps releases their meshes/materials/nodes.
The existing vertex safety limit remains. Bounded synthetic channel evaluations
took median 0.8–1.4 ms with up to 1,000 channels/100,000 contour points. These are
single-run observations, not a performance guarantee for arbitrary scenes.

Basic query regions already came from a name-sorted selection. `query_links.index`
now independently orders HTML sections by case-insensitive name, preserving caller
order. Focused checks passed 48 assertions, including sparse frames, save/reopen,
legacy curves, resource cleanup and HTML. M33 renzograms, legends, panel and query
links regressions also passed. Five native checkpoints and M33 renders were
inspected. See the feature report for visual evidence and
remaining limits. No full suite or extreme-scene benchmark was run.

## Accepted Stage 29 analysis and sparse investigation

`spectrum_plot.y_limit_channels` excludes baseline masks from automatic y-limit
calculations but always includes the source profile window, as Rhys clarified.
It respects the visible spectral range. The existing robust lower limit/headroom,
manual limits, intensity units and annotation toggles are retained. The full
spectrum is still drawn and its scientific results are unchanged.
For eligible plotted values (raw or baseline-subtracted), the lower limit is now
minimum minus 10% of the eligible y-range, including the profile window. The
existing MAD-based upper padding and flat/empty fallbacks are retained.

`flux_sum.calculate` accepts selected isosurfaces for “Arbitrary”, using physical
intensity thresholds within their current parent bounds. Channel streaming selects
finite values strictly above each level. Beam/width corrections, history, editable
voxel maps and separate results remain available. Empty/over-budget requests retain
previous maps. The results popup includes selected isosurfaces and excludes stale
voxel maps. Native M33 export verified the corrected 162,706-voxel result.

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
the durable central Image Repository or project Assets/Cubes. Partial jobs remain
disposable. Casual reuse and saving never relocate shared sets. Only explicit
Project management actions may move/delete them. Declaration offers placement
choices. Inspection covers settings, viewers, packing and dependencies. Packing
supports reopening without original FITS for existing display modes/slices;
analysis and new exports still require FITS. Changed-source recovery needs Apply.
External copies/moves and live cross-instance recovery remain limitations.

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
