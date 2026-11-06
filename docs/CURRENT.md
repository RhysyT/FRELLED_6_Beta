# Current handoff — Phase 5 Stage 29 analysis batch, 2026-11-06

## Scope and next action

Rhys accepted Stage 29's particle directory, paired reorder and Quick preview
behaviour, including its 3D mode switch. The next batch is ready for review:
mask-aware spectral plot limits, direct isosurface flux sums, and a completed
NGC 2903 median-sampling investigation. Production sparse sampling is unchanged.
See [analysis changes and comparison screenshots](phase5-developer-tools/stage29/ANALYSIS_AND_SPARSE.md)
and [the accepted first batch](phase5-developer-tools/stage29/README.md).
Await review, including a decision on the median experiment. Stage 29 as a whole is not complete.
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

`flux_sum.calculate` accepts selected isosurfaces for “Arbitrary”. It uses their
resolved physical intensity levels and current parent bounding boxes, rather than
ray-testing their meshes. `flux_sum_science.extract` streams channels, selects
finite values strictly above the level and optionally returns original indices
for editable voxel maps. Beam/width corrections, history, voxel limits and edited
map recalculation remain available. Multiple selected levels retain separate
results/maps. Empty or over-budget requests retain previous maps. The tooltip and
flux results identify the rule. The full help entry remains for Rhys to revise.

Sparse sampling was literal nth-slice extraction. Experimental tools compare
it with finite raw medians in centred contiguous bins, at factors 4 and 8 on the
supplied NGC 2903 cube. Eight matched native screenshots were inspected. Median
sampling gives a cleaner sky-view background, but looks more patchy at factor 8
and retains sparse plane gaps. Prototype preparation took 112/64 seconds versus
11/3.5 seconds for direct extraction. These are one-run experimental timings,
not production benchmarks. Median can suppress narrow features and does not
preserve integrated flux. Recommendation: keep direct sampling as the default.
Any production median option needs Rhys's decision and separate implementation.

Checks passed: 27 new scientific/Blender assertions and existing spectrum-plot,
flux-sum, isosurface and flux-results-export regressions. Checks cover masked
foregrounds, the profile exception, manual scaling, exact threshold indices/sums,
beam correction, parent bounds, multiple levels, map budgets and recalculation.
The plotted example was inspected. Inventory and scoped whitespace checks passed.
No full suite, production median mode, large arbitrary-flux timing benchmark or
new supplied-data flux measurement was performed.

## Accepted Stage 29 first batch

`particles.py` remembers a per-scene source directory, also saved with the viewer.
2D Quick preview requests one central original slice facing the view, independently
of sparse sampling. Its one-frame timeline retains the original slice coordinate.
3D preview keeps the shortest projection. Leaving 2D preview restores compatible
ordinary cached projections without exporting, or shows axes alone. Returning to
2D retains the central slice. Explicit preview bundles cannot stand in for missing
full projections. Older previews and the preceding scalar exporter remain supported.

Paired 3D reordering updates stable-ID list order and cached 2D material order in
place. Independent-volume/2D reorders and structural changes retain staged builds.
The encountered missing-XZ axes guard is retained. Accepted checks included 55
Blender assertions, six native GUI checks, storage/feature regressions and inspected
screenshots. See the first-batch report for detailed behaviour and limits.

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
use a release-committing toggle. Live/view background update controls remain
independent. Jobs keep polling. Verbose/logging start off; diagnostic logs append
to a specified file or a session-dated Jobs/Logs file. Invalid replacements retain
the working log. Warning feedback remains session-specific.
[Console fixes](phase5-developer-tools/stage27/CONSOLE_FIXES.md) retain Unicode
handling, stream restoration and contained startup/cleanup errors. Forced
termination, disk-full and broad throughput/platform behaviour remain untested.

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
