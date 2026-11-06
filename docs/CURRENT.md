# Current handoff — Phase 5 Stage 27, 2026-11-06

## Scope and next action

Project management/shared FITS images are accepted. Rhys accepted the Blender
display switches and warning box, then requested saved checkbox states and a
standard-tools crash fix. Those refinements were accepted. His subsequent log
review exposed a native-console logging failure and interrupted registration.
[Assessment and reproduction](phase5-developer-tools/stage27/LOG_REVIEW.md) are
recorded. No fix was requested or implemented in that review. Console compatibility
and startup isolation are recommended next, awaiting Rhys's instruction.
No push is authorised. Preserve Rhys's
Project management help and Roadmap.md contents. His existing Roadmap changes
may be included in local commits without editing them.

The branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. See [local Git](LOCAL_GIT.md).
[Stage 27's report](phase5-developer-tools/stage27/README.md) records storage;
[Blender controls](phase5-developer-tools/stage27/BLENDER_CONTROLS.md) records
the diagnostic behaviour, screenshots and checks.

## Blender controls

“Blender controls” follows “Safety limits” in “FITS Management”. Its existing-style
help icon opens `management-blender.md`, containing only `PLACEHOLDER`.
`viewer/blender_controls.py` supplies controls shared by viewer windows. Checkbox
states and the log path save in the scenes' `frelled_blender_controls` snapshot
and restore on opening that file, including a fresh Blender process. New files
use native tools off, both background update
groups on, verbose mode off, logging off, no filename, and an empty warning box.
The file field shows “Specify log file location”.

“Standard Blender tools” restores native viewport panels, the toolbar, header
and tool settings. “Live display updates” controls appearance, cursor, region,
map, particle and preview polling. “View and projection updates” controls
view-dependent axes and projection switching. Both gate sections of
`runtime.tick()`. Job completion and pending display-mode construction keep
polling. Explicit operations, animation handlers and drawing callbacks remain
separate. The settings belong to the viewer, independently of Blender preferences.
The warning box remains specific to the current session. Standard tools use a
checkbox-style operator that commits on release, then defers region/filter
changes. The reported crash stack was in Blender's checkbox drag-toggle handler.

`diagnostics.py` observes warnings and tees Python/native stdout/stderr through
two reader threads, which never call Blender APIs. A main-thread timer tails
registered worker logs and redraws the panel. “Verbose mode” prints new routine
FITS repair and redraw-timing warnings. Quiet mode still records them. Other
warnings retain their existing filters. The box labelled “Warning and error
messages” wraps the last observed warning/error, including native operator reports.

Logging appends to the selected file, or uses `Jobs/Logs/YYMMDD_HHMMSS_log.txt`
under `work_paths.py` with the FRELLED session start time. Nothing creates the
default Logs directory until logging is enabled. File changes/toggling drain
queued output. Invalid replacement paths retain the working file and field.
Existing worker logs are included, so relayed worker text can occur twice.
`process_tree.py` registers these logs and requests structured routine warnings
from standalone workers. `fits_warnings.py` handles package/standalone imports.
Unregistering restores descriptors, Win32 handles and warning hooks/filters.

The native Windows console launch currently breaks Python output after pipe
capture starts. Restoring saved logging can therefore interrupt registration,
leaving Project management unavailable. Redirected automated checks missed this.
The isolated native-console probe reproduced both failures. The warning box and
ordinary viewport can remain usable despite incomplete startup.

The refined focused check passed 36 background assertions. A fresh-process test
verified saved flags/path and resumed logging. Native review exercised three
programmatic on/off cycles and six actual mouse clicks (including held clicks),
plus interactive save/reopen and disabling restored tools. Screenshots were
inspected. The initial GUI review also covered placeholder help. The preceding
management integration check passed all 106 assertions after a sandbox denial
of Windows multiprocessing pipes required an outside-sandbox rerun. Normal
preferences and the development blend were not saved. The 106-assertion regression
was not rerun for the persistence/toggle refinement. Large-console throughput,
forced termination, disk-full recovery and cross-platform capture remain untested.

## Shared FITS image storage

“FITS Management” replaces “FITS Developer”. New PNG exports use the durable
`../User Stuff/Image Repository/`, overridden by `FRELLED_IMAGE_REPOSITORY`, or
the declared project's `Assets/Cubes/`. Partial exports remain disposable jobs.
Exports have permanent IDs and immutable manifests. `image_repository.py` owns
the registry and guarded operations; `asset_store.py` discovers PNGs;
`shared_images.py` resolves references/packing; `image_recovery.py` reconstructs;
`project_management.py` supplies controls.

Casual reuse never moves files. Declaring a project offers central/project/
“Don't move” choices as applicable. Reuse from another project with a folder
already assigned still asks. Existing viewers follow registry moves. Saving
never relocates existing PNG sets. Non-cube products retain copying behaviour.
Use `viewer.saving.save_project` for scripted saves. Successful saves/openings
update dependency records. Failed operations retain live references.

Folder fields set the global central destination and project directory.
Declaration saves even empty viewers, suffixing names on collision. The
cancellable Inspect browser measures physical PNGs and lists settings, viewers
and packing. Deletion rechecks managed paths/dependencies and preserves FITS and
unrelated files. Inspect movements are selection-only. Main “Move to project”
adopts required central sets, then returns to “Centralise data”. Other projects'
sets remain shared unless explicitly moved.

Movement paints “Moving files, please wait...” before file work. Regeneration
disables FRELLED controls while retaining Cancel and temporary feedback. Packing
supports reopening, slice changes and display modes without external PNGs or
the original FITS source. Save after packing. FITS remain necessary for analysis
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
