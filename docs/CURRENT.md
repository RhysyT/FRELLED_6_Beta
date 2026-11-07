# Current handoff — Phase 5 Stage 29 refinements, 2026-11-07

## Scope and next action

Rhys accepted the unmasked spectral y-range policy and confirmed direct sparse
sampling will remain. Statistical aggregation options are deferred post-release.
Rhys confirmed the isosurface flux/results correction and accepted the minor
wrap-up: minimum-based spectral lower bounds and clearer voxel-limit notices.
His Region mapping help edit is included unchanged. See [7 November refinements](phase5-developer-tools/stage29/FLUX_POPUP_AND_VOXEL_LIMIT.md),
[analysis/comparison evidence](phase5-developer-tools/stage29/ANALYSIS_AND_SPARSE.md)
and [the accepted first batch](phase5-developer-tools/stage29/README.md).
All assigned changes are accepted. Rhys will start a new conversation for the
next bounded Stage 29 assignment. Stage 29 as a whole is not complete.
Do not implement other deferred features without instruction.
Earlier handoff: [Stage 28 archive](CURRENT_ARCHIVE_2026-11-06_STAGE28.md).

Stage 27 is accepted. NED mirrors and independent NED name lookup remain deferred.
See [the Stage 27 archive](CURRENT_ARCHIVE_2026-11-06_STAGE27.md).

The branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. No push is authorised. Preserve
Rhys's Project management help and Roadmap.md contents. Existing Roadmap edits
may be included in local commits without changing them. See [local Git](LOCAL_GIT.md).

## Stage 29 analysis and sparse investigation

`spectrum_plot.y_limit_channels` excludes baseline masks from automatic y-limit
calculations but always includes the source profile window, as Rhys clarified.
It respects the visible spectral range. The existing robust lower limit/headroom,
manual limits, intensity units and annotation toggles are retained. The full
spectrum is still drawn and its scientific results are unchanged.
For eligible plotted values (raw or baseline-subtracted), the lower limit is now
minimum minus 10% of the eligible y-range, including the profile window. The
existing MAD-based upper padding and flat/empty fallbacks are retained.

`flux_sum.calculate` accepts selected isosurfaces for “Arbitrary”. It uses their
resolved physical intensity levels and current parent bounding boxes, rather than
ray-testing their meshes. `flux_sum_science.extract` streams channels, selects
finite values strictly above the level and optionally returns original indices
for editable voxel maps. Beam/width corrections, history, voxel limits and edited
map recalculation remain available. Multiple selected levels retain separate
results/maps. Empty or over-budget requests retain previous maps. The tooltip and
flux results identify the rule. The automatic popup now includes selected
isosurfaces while excluding stale selected voxel maps. Console output is flushed
immediately. WholeCube/M33 at 0.01 reproduced the prior empty-popup bug despite a
completed 162,706-voxel sum. The corrected native Save button exported that result.

“Point cloud voxels” in Safety limits now independently gates new voxel-map
generation: default 1,000,000, soft maximum 10,000,000, minimum 1 and its own
“Apply” checkbox. It covers mesh-containment and isosurface threshold paths,
independently of contour/surface vertices. Value/toggle persist with the viewer.
Both voxel-limit error paths identify the “Safety limits” panel for adjustment.

Sparse sampling was literal nth-slice extraction. Experimental tools compare
it with finite raw medians in centred contiguous bins, at factors 4 and 8 on the
supplied NGC 2903 cube. Eight matched native screenshots were inspected. Median
sampling gives a cleaner background but can suppress narrow features, changes
the data and retains sparse plane gaps. Prototype preparation took 112/64 seconds
versus 11/3.5 seconds for direct extraction. These are one-run observations.
Rhys decided to retain direct sampling and defer statistical options post-release.

Current checks passed: 47 scientific/Blender assertions plus spectrum-plot and
flux-sum regressions. Raw/subtracted baseline plots were inspected. Earlier seven
native M33 checks, 53 safety assertions and export regressions passed. Coverage
includes profile minima, unchanged upper limits, both voxel notices, popup/export,
separate budgets and save/reopen. No full suite or large-mesh benchmark was run.

## Accepted Stage 29 first batch

Particle source directories save per scene. 2D Quick preview shows one central
original slice facing the view on a one-frame timeline. 3D preview keeps the
shortest projection. Leaving 2D preview restores ordinary cached coverage without
exporting, or shows axes alone. Preview bundles cannot replace full projections.
Paired 3D reordering updates stable-ID list/cached 2D order without rebuilding.
Other structural operations retain staged builds. The missing-XZ axes guard and
older-viewer/export compatibility remain. Accepted validation: 55 Blender checks,
six GUI groups and feature/storage regressions. Details are in the first-batch report.

## Accepted Stage 28 controls

[Component controls](phase5-developer-tools/stage28/README.md) supply visibility/
selectability in FITS Management for eight groups, including GPU particles/vectors
and all scene cameras. Generated maps includes region axes, colour bars, survey
maps and regional vectors.

`component_controls.py` supplies the controls. `component_visibility.py` applies
ownership-based gates, preserving saved local appearance/projection policies.
Case-sensitive object lookup includes unrelated objects. Object centring uses
evaluated bounds without changing selection/direction. Cursor centring uses
Blender's native operator. Help opens Rhys's reviewed `management-components.md`.

Accepted validation included 64 Blender assertions, native GUI/render checks,
sparse M33, save/reopen and seven regressions. Full animation, large scenes and
linked multi-scene behaviour remain untested. Collection/shared-object restrictions apply.

## Stage 27 retained behaviour

[Storage report](phase5-developer-tools/stage27/README.md): exported PNG sets use
the durable central Image Repository or project Assets/Cubes. Partial jobs remain
disposable. Casual reuse and saving never relocate shared sets. Only explicit
Project management actions may move/delete them. Declaration offers placement
choices. Inspection covers settings, viewers, packing and dependencies. Packing
supports reopening without original FITS for existing display modes/slices;
analysis and new exports still require FITS. Changed-source recovery needs Apply.
Dependency records cannot track arbitrary external copies/moves. Live recovery
after another instance changes files remains deferred.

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
