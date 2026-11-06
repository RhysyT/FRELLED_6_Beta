# Current handoff — Phase 5 Stage 28 complete, 2026-11-06

## Scope and next action

Rhys accepted Stage 28's functionality and cosmetic refinements. His completed
help entry has been reviewed against the implementation. Stage 28 supplies visibility/selection controls in
“FITS Management”, plus exact-name object controls, object/cursor centring and a
normal help icon.
See [Stage 28 implementation and evidence](phase5-developer-tools/stage28/README.md).
The assigned scope is complete. Await Rhys's next instruction. Do not implement
further roadmap stages without it.

Rhys accepted Stage 27 on 6 November, including project management, Blender
controls, console/startup fixes, help and working SIMBAD mirror failover in
navigation and basic/advanced queries. NED mirrors and independent NED name
lookup remain deferred. The detailed preceding handoff is preserved in
[the Stage 27 archive](CURRENT_ARCHIVE_2026-11-06_STAGE27.md).

The branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. No push is authorised. Preserve
Rhys's Project management help and Roadmap.md contents. Existing Roadmap edits
may be included in local commits without changing them. See [local Git](LOCAL_GIT.md).

## Stage 28 controls

“Visibility and selection” follows “Blender controls”. FITS images and main axes
have direct visibility/selectability checkboxes. “Individual components” has an
“Open controls...” button spanning both checkbox columns. It opens the full
eight-group pop-up: FITS images, main axes, regions, generated maps, region
annotations, cameras, catalogue markers and particles. Generated maps includes
region axes, colour bars, survey maps and regional vectors. All scene cameras
are covered. GPU particles/vectors obey the particle visibility master too.

Group visibility gates the viewport and rendered outputs, preserving individual
map/camera display settings and slice/projection rules. FITS visibility proxies
“Show FITS”; main axes proxies Analysis “Hide”. Hiding maps restores main-axis
labels normally replaced by colour bars. Group selection explicitly applies to
all group objects, including future objects. Existing defaults survive until a
group is changed. Initially mixed selection is unchecked. GPU displays have no
native selectable object.

“Object” searches/accepts an exact, case-sensitive name in this scene, including
unrelated objects. Individual visibility overrides local display choices but
cannot bypass a hidden group. Individual selection cannot bypass a locked group.
A new group selection choice clears earlier individual selection overrides.
“Centre view on object” frames evaluated bounds without changing selection or
viewing direction, briefly evaluating hidden geometry. It leaves camera view for
perspective inspection. Excluded objects need their collection enabled first.
“Centre view on cursor” uses Blender's native operator. Both centring buttons
share a row. FITS capitalisation and “component type” tooltips were refined.
The standard help icon
opens Rhys's reviewed `management-components.md`. An additional targeted Blender
check confirmed that the exact-name object control clears native local hiding
for objects without dedicated visibility controls, and the help loader reads the
completed entry. The acceptance check now expects the completed help page.

`component_controls.py` supplies UI/proxies/operators. `component_visibility.py`
classifies ownership tags and applies native visibility/selection gates without
rearranging collections. Scene/object custom properties save choices. Visibility
writers retain local render choices while master gates are active. Guarded
depsgraph/load/render handlers cover new and reopened objects. FITS projection,
annotation and region-axis selection policies respect the explicit controls.
The preceding `frelled_components` multi-component FITS mode remains separate.

Checks passed: 64 Blender integration assertions, six native GUI check groups
(including three off/on cycles each for visibility and selection), actual small
Eevee visible/hidden renders, sparse supplied M33 display, save/reopen and repeat
registration cleanup. Seven maintained regressions passed for regions, region
axes, annotations, region figures, scientific maps, particle appearance and
renzogram legends. The inventory audit passed. Detailed evidence/screenshots are
in the Stage 28 report. Full-suite execution, complete animation export, large
scenes and linked multi-scene behaviour were not rerun. Standard collection
exclusions and shared object restriction properties still apply.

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
management actions. This stage used an isolated temporary project/repository and
did not clean up user data or shared image sets.
