# Current handoff — Phase 5 Stage 29 first batch, 2026-11-06

## Scope and next action

Rhys confirmed particle chooser directory memory and paired 3D reordering.
2D Quick preview correctly generates/displays one image. Its subsequent 3D mode
switch is now refined and ready for review: use matching ordinary cached images
or show axes alone when only the preview exists.
See [Stage 29 implementation and evidence](phase5-developer-tools/stage29/README.md).
Await review or the next bounded assignment. Stage 29 as a whole is not complete.
Do not implement other deferred features without instruction. Rhys accepted
Stage 28, including refinements and his completed help entry. Its preceding
handoff is preserved in [the Stage 28 archive](CURRENT_ARCHIVE_2026-11-06_STAGE28.md).

Stage 27 is accepted. NED mirrors and independent NED name lookup remain deferred.
See [the Stage 27 archive](CURRENT_ARCHIVE_2026-11-06_STAGE27.md).

The branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. No push is authorised. Preserve
Rhys's Project management help and Roadmap.md contents. Existing Roadmap edits
may be included in local commits without changing them. See [local Git](LOCAL_GIT.md).

## Stage 29 first batch

`particles.py` saves the last chosen directory in this scene's hidden particle
settings. All its components use it, falling back to the selected component's
source when no directory is remembered. Different viewers do not share a global
directory. The setting also survives saving/reopening, which was straightforward
within the permitted scope. Cancelling the native browser preserves it.

2D Quick preview samples the viewport orientation and requests the central
original slice of that projection, using the lower central slice for even lengths
regardless of sparse sampling. `loading_shortcuts.py` selects that projection
and image frame 1. Existing timeline synchronisation sets the current frame and
playback range to 1. Geometry retains the original slice coordinate. 3D preview
keeps its shortest-projection behaviour. The tooltip describes both modes.

`sampling.requested_indices` supports explicit indices in the worker, cache
validator and resolver. Full exports can supply the one image without new export.
Preview bundles cannot satisfy requests for missing slices. The preceding exporter
hash remains accepted because scalar encoding is unchanged. Other loaded FITS
files still require matching cached slices under existing common-grid rules.

When leaving a 2D preview, `restore_preview_3d` resolves ordinary complete cached
projections with matching settings/sampling. Explicit preview exports are excluded.
It stages a cancellable 3D assembly without exporting, preserving file roles and
appearance banks. Without common coverage, 3D shows axes alone and retains the
preview for returning to 2D. Restored coverage remaps the original central slice
to its corresponding timeline frame. Earlier unmarked previews are recognised.

`volumes.structural` reorders paired 3D components by writing the list/active row.
Stable IDs retain opacity/colour roles. No source validation or construction is
scheduled. Cached 2D overlay material order is updated in place. Independent 3D
volumes, actual 2D reorders, removals and component-mode changes retain their
staged construction paths. An encountered existing axes bug was also guarded:
retained XZ layouts no longer read missing XZ coverage after another projection
is loaded. The cube centre chooses the axes boundary in that case.

Checks passed: 55 Blender checks, six native GUI checks, 17 earlier storage assertions
and seven earlier existing regression entries. Transition work reran the component
and loading-shortcut regressions. Checks cover scientific PNG values
for all projections, original coordinates, timeline/appearance, cache reuse,
rollback, save/reopen, repeat registration, unchanged paired-display resources
and cached 2D ordering, cache settings/partial coverage, source-free mode switching
and cancellation/activation rollback. Picker/preview/3D screenshots were inspected. Inventory and
scoped whitespace checks passed. Initial fixture/axes failures are recorded in
the report. No full suite or large-file timing benchmark ran.

## Accepted Stage 28 controls

[Component controls](phase5-developer-tools/stage28/README.md) follow Blender
controls in FITS Management. Direct FITS images/main axes checkboxes precede the
eight-group popup: FITS images, main axes, regions, generated maps, region
annotations, cameras, catalogue markers and particles. Generated maps includes
region axes, colour bars, survey maps and regional vectors. All scene cameras and
GPU particles/vectors obey their relevant visibility masters.

`component_controls.py` supplies the controls. `component_visibility.py` applies
ownership-based gates, preserving saved local appearance/projection policies.
Case-sensitive object lookup includes unrelated objects. Object centring uses
evaluated bounds without changing selection/direction. Cursor centring uses
Blender's native operator. Help opens Rhys's reviewed `management-components.md`.

Accepted validation included 64 Blender assertions, six native GUI groups, small
Eevee renders, sparse M33, save/reopen, registration cleanup and seven regressions.
Full animation, large scenes and linked multi-scene behaviour were not rerun.
Collection exclusions and shared-object restrictions still apply.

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
