# Current handoff — Phase 5 Stage 27, 2026-11-06

## Scope and next action

Project management, Blender controls and console/startup fixes are accepted.
Rhys confirmed that SIMBAD mirror failover and navigation feedback work correctly
in navigation and basic/advanced queries. These changes are accepted. NED mirror
support and independent NED name lookup are deferred unless needed later.
The final Stage 27 GUI refinement pairs the update checkboxes on one row and
verbose/logging on another. Standard Blender tools now uses a pressed-state
toggle button, preserving the release/deferred action. Native screenshots were
inspected and three programmatic plus three held-click on/off cycles passed.
Rhys has drafted the Blender controls help. Review identified two logging-text
corrections (all console output is captured and the default name is
`YYMMDD_HHMMSS_log.txt`) plus minor wording/spacing. His text is unchanged.
Safety limits help is now `management-safety-limits.md`, with its panel route
updated. Stage 27 awaits the help corrections and Rhys's wrap-up. See
[implementation and checks](phase5-developer-tools/stage27/SIMBAD_MIRRORS.md).
No push is authorised. Preserve Rhys's
Project management help and Roadmap.md contents. His existing Roadmap changes
may be included in local commits without editing them.

The branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. See [local Git](LOCAL_GIT.md).
[Stage 27's report](phase5-developer-tools/stage27/README.md) records storage;
[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md) records
the diagnostic behaviour, screenshots and checks.

## SIMBAD mirrors and navigation

`viewer/simbad_service.py` shares Strasbourg/Harvard roots, five-second read-only
races and a two-minute in-memory availability choice. Navigation races the existing
formatted query at both sites. Sesame remains a bounded sky-only fallback,
including names absent from SIMBAD. Status identifies the responding site,
explains partial spectral extraction and retains endpoint-specific failures.
Existing coordinate fields survive failure. No routine navigation log output
was added. No independent NED resolver was implemented.

Browser selection runs off Blender's UI thread and updates the existing index
before opening. Both-site failure leaves both links and reasons in the index.
NED-only browsing remains immediate. File load/unregister cancels pending opening.
Basic pagination pins its first successful server. Advanced metadata supports
mirrors; async jobs select before creation and retain that host through cleanup.
Ambiguous submissions are not replayed. Manifests retain the selected root for
source/object links. Harvard's guide uses its verified `/simbad/guide/` path.
NED endpoints, predicates, spatial filtering and spectral conventions are unchanged.

Checks passed: 34 deterministic, 16 live and 31 Blender assertions, plus six
maintained regression entries (254 assertions). All four reported galaxy names
returned positions/redshifts via Harvard in 0.35–0.53 seconds. Live async creation,
retrieval and confirmed deletion passed. Native UI feedback was inspected.
The regression inventory now classifies seven recent manual tools, repairing its
bookkeeping audit without adding live/GUI work to automatic profiles.
Availability may change after selection; jobs never migrate between mirrors.
Heavy downloads and mirror synchronisation lag remain untested.

## Blender controls

“Blender controls” follows “Safety limits” in “FITS Management”. Its normal help
icon opens Rhys's `management-blender.md`. `blender_controls.py` saves
checkbox states and the log path in each viewer's `frelled_blender_controls`
snapshot. New files start with native tools off, both background update groups
on, verbose/logging off, no path and an empty warning box. The field placeholder
is “Specify log file location”. The warning box remains session-specific.

Standard tools use a toggle-button operator committing on release, with deferred
region/filter changes to avoid Blender's drag-toggle crash. Live display and
view/projection controls gate `runtime.tick()` sections. Job completion and
pending display-mode construction keep polling. Explicit operations, animation
handlers and drawing callbacks remain separate.

`diagnostics.py` captures Python/native stdout/stderr and registered worker logs.
Reader threads never call Blender APIs. Quiet routine FITS/redraw warnings still
reach the warning box; verbose mode prints new instances. Logging appends to the
selected file or `Jobs/Logs/YYMMDD_HHMMSS_log.txt` using the session start time.
The default directory is created only on enabling logging. File changes drain
queued output; invalid replacements preserve the working file. Worker messages
can appear twice because raw logs and relayed console text are both included.

Native-console streams and cached loggers temporarily use compatible UTF-8
wrappers. WriteConsoleW forwarding preserves Unicode without changing code pages.
Essential registration finishes before optional diagnostics activates. Activation,
cleanup and load-post failures are contained and reported. Unregister restores
streams, descriptors, handlers and filters. See
[console implementation/evidence](phase5-developer-tools/stage27/CONSOLE_FIXES.md).
Earlier native checkbox, help, saved-state and console checks remain retained.
Large-output throughput, forced termination, physical disk-full conditions,
explicit console visibility toggling and cross-platform capture remain untested.

## Shared FITS image storage

“FITS Management” replaces “FITS Developer”. New PNG exports use the durable
`../User Stuff/Image Repository/`, overridden by `FRELLED_IMAGE_REPOSITORY`, or
the declared project's `Assets/Cubes/`. Partial exports remain disposable jobs.
Exports have permanent IDs and immutable manifests. `image_repository.py` owns
guarded operations; `shared_images.py` resolves references/packing;
`image_recovery.py` reconstructs; `project_management.py` supplies controls.

Casual reuse never moves files. Declaring a project offers central/project/
“Don't move” choices as applicable. Reuse from another project with a folder
already assigned still asks. Existing viewers follow registry moves. Saving
never relocates existing PNG sets. Non-cube products retain copying behaviour.
Use `viewer.saving.save_project` for scripted saves. Successful saves/openings
update dependency records. Failed operations retain live references.

Declaration saves even empty viewers, suffixing names on collision. Inspect lists
physical PNGs, settings, viewers and packing. Deletion rechecks managed
paths/dependencies and preserves FITS/unrelated files. Inspect movements are
selection-only. Main “Move to project”
adopts required central sets, then returns to “Centralise data”. Other projects'
sets remain shared unless explicitly moved.

Regeneration disables controls while retaining Cancel and temporary feedback.
Packing supports reopening, slice changes and display modes without external PNGs
or the original FITS source. Save after packing. FITS remain necessary for analysis
and new exports. The global central-storage warning defaults to 500 decimal MB
every tenth interactive opening, independently of Blender preferences/projects.

Dependency records describe known saved viewers. External copies/moves may make
them incomplete. Live recovery after another instance deletes/moves images is
deferred. Reconstruction retains source identity checks. Its explicit Apply
accepts changed FITS sources with new export identities. Multi-export volumes
require full reloads to change source consistently. Interrupted cross-filesystem
moves favour retained originals and may leave an extra copy after a crash.

## Earlier features and preservation

[Stage 26](phase5-developer-tools/stage26/README.md) records the six saved safety
limits and combined segmentation/query imports. Earlier accepted features remain
in the [preceding handoff](CURRENT_ARCHIVE_2026-11-04_STAGE26.md). Particle image
occlusion, regional-vector export/animation ownership, broader GPU coverage and
release dependency bundling remain unresolved. Use the evidence index for detail.

Keep disposable outputs outside this checkout. Preserve FITS inputs, protected
legacy sources, retained evidence and user preferences. Shared cube images are
durable assets, removable only through explicitly authorised management actions.
No cleanup was performed. Rhys may empty Testing after its viewers/jobs close.
