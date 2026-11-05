# Current handoff — Phase 5 Stage 27, 2026-11-05

## Scope and next action

Rhys authorised Stage 27 **Project management and shared FITS images**, including
implementation, focused validation and a local commit. No push is authorised.
The requested refinement pass is ready for Rhys's review. Other proposed Blender controls
are a separate follow-up. Rhys authorises including his existing Roadmap.md
changes in commits. Preserve its contents without editing them.

The current branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. See [local Git](LOCAL_GIT.md).
The [Stage 26 handoff](CURRENT_ARCHIVE_2026-11-04_STAGE26.md) preserves the preceding
state. [Stage 27's report](phase5-developer-tools/stage27/README.md) records the
storage contract, checks and limits.

## Shared FITS image storage

“FITS Management” replaces “FITS Developer”. “Project management” is its first
panel, followed by the existing “Safety limits”. Casual loading no longer
implicitly declares a disposable project. New PNG exports are published centrally
at `../User Stuff/Image Repository/`, with `FRELLED_IMAGE_REPOSITORY` as an override.
Partial exports stay in disposable jobs under `viewer/work_paths.py`.

Completed exports have permanent identifiers and immutable bundle manifests.
`image_repository.py` owns the SQLite registry, dependency records, inspection,
guarded deletion, relocation journals and warning settings. `asset_store.py`
continues compatibility discovery but returns reusable PNG paths directly.
`shared_images.py` stores identifiers, referenced filenames, reconstruction metadata
and last locations in the viewer. It resolves relocated exports and packed slices.
`image_recovery.py` owns explicitly confirmed cancellable reconstruction.
`project_management.py` supplies the panel, browser, confirmations and warnings.

Declaring a project moves every centrally held set used by the viewer into its
`Assets/Cubes/`. Sets held by other projects remain shared in place. Save As and
Save Copy share cube PNGs; other managed products retain their existing copy
behaviour. Scripted saves must use `viewer.saving.save_project`. Registry dependencies
are updated after successful saves and when saved viewers are opened.

The panel now has standard folder fields headed “Central image repository” and
“Define project folder”. The latter replaces Analysis Files' “Define folder” and
automatically saves a viewer in the chosen directory, including an empty viewer.
It preserves existing files by adding a filename suffix on collision. First-write
folder selection also saves. Failure restores live project state and resolves
retained images. The central path is a global management setting. Changing it
retains dependency/location records, including newer locations when switching
back to an earlier repository. Existing PNGs stay in place until explicitly moved.

The browser measures physical PNG storage, identifies export settings and lists
known saved viewers, including saved packed protection. It scans asynchronously
and has cancellation. Explicit deletion rechecks dependencies and managed paths.
Original FITS files and unrelated assets are not deleted. Moving project images
centrally updates locations. Project folders holding images receive a deletion
notice, preserving existing user edits.

“Centralise data” and “Pack FITS images” share a row. Inspectors are narrower with
one “Close” button and the requested tooltips. Routine set/error counts and the
threshold explanation are removed. Actual scan errors remain visible after
completion. Folder changes cancel inspection and invalidate measurements.

Packing includes all referenced slices/projections and supports reopening,
slice changes and display-mode changes without external PNGs or the original
FITS file. Save after packing. External files remain until explicitly deleted.
FITS data are still required for analysis/new exports; FRELLED code is not bundled.
The central-storage warning defaults to 500 decimal MB every tenth interactive
process opening. Its suppression and threshold are FRELLED user settings under
LOCALAPPDATA, independent of Blender preferences and saved projects.
The threshold slider's soft maximum is 10 GB. Existing saved thresholds are
retained, including higher values.

## Validation and limits

The Stage 27 report links retained standalone, Blender and GUI evidence. Tests
cover direct reuse, Save As/Copy, relocation, failure preservation, packed mode
switching, missing-image recovery, warning state and sparse supplied M33. A focused
Stage 26 safety regression was also run. The full suite and large PNG workloads
were not rerun. Tests use isolated repositories, settings and Blender configuration.
Existing testing projects were not migrated or deleted.

The refinement passed 45 Blender assertions, 17 storage assertions and 10 GUI
checks with isolated TEMP outputs/settings/configuration. Screenshots of the
management panel, narrower browser and Analysis Files were inspected. Checks
include automatic save/reopen, collisions, failed saves, repository switching and
inspection errors. Changed Python syntax and scoped whitespace checks passed.
Native picker mouse interaction and the full regression suite were not automated.

Dependency lists describe known saved projects. External copies/moves can make
that list incomplete. Live recovery after another instance deletes/moves images
is deferred. Reconstruction preserves existing path/size/mtime source-identity
checks. Changed sources need confirmation and a new export identity; volumes
assembled from several exports require a full reload to change their source
consistently. Analysis and generated maps may need regeneration after data changes.

Interrupted cross-filesystem moves favour retaining originals. A crash may leave
an extra copy; journals reconcile locations without guessing that a remaining
source is safe to delete. Compatibility with preceding testing viewers is not
provided. Historical independent-copy storage checks are retained as superseded
scripts; the maintained regression IDs now exercise the shared-storage contract.

## Earlier accepted features

[Stage 26](phase5-developer-tools/stage26/README.md) retains the six saved safety
limits, aligned Apply/Limit columns, confirmation choices and combined
segmentation/query imports. Its limits default enabled. The central-image warning
is an additional global warning, not an export cap.

Accepted particle, SPH, vector, animation, query, analysis, figure and axes features
remain as recorded in the [preceding handoff](CURRENT_ARCHIVE_2026-11-04_STAGE26.md).
Particle image occlusion, regional-vector export/animation ownership, broader GPU
coverage and release dependency bundling remain unresolved cross-cutting limits.
Consult the [evidence index](EVIDENCE_INDEX.md) for feature-specific reports.

Keep generated disposable outputs outside this checkout. Preserve supplied FITS
inputs, legacy sources, retained evidence and user preferences. Shared cube images
may be removed only through explicitly authorised management operations, never
through blanket testing/cache cleanup. The new central repository is durable and
must not be treated as part of disposable Testing.
Rhys confirmed its contents are preliminary tests. It can be emptied after its
viewers/jobs are closed. The cleanup audit found one registry entry into
Testing/New M33 with no saved dependencies recorded. Scratch folders regenerate.
No cleanup was performed.
