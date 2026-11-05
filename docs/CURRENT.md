# Current handoff — Phase 5 Stage 27, 2026-11-05

## Scope and next action

Rhys authorised Stage 27 **Project management and shared FITS images**, including
implementation, focused validation and a local commit. No push is authorised.
The refinements and explicit move controls are ready for review. Other Blender controls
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

Exports have permanent identifiers and immutable manifests. `image_repository.py`
owns the SQLite registry, dependencies, inspection, guarded deletion, relocation
and settings. `asset_store.py` discovers reusable PNGs. `shared_images.py` stores
references/reconstruction metadata and resolves moved/packed images.
`image_recovery.py` owns cancellable reconstruction. `project_management.py`
supplies the panel, browser, confirmations and warnings.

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
one “Close” button and text measured against popup width, including long paths.
Routine counts and threshold text are removed. Actual scan errors remain visible.
Folder changes cancel inspection and redraw editors immediately after the save.

Central reuse after declaring an empty project remains central. Its inspector now
offers selected-only “Move to project”, warning about sets unused by the viewer.
The project inspector's “Centralise data” moves all local sets. With a project
assigned, the main action offers “Move to project” while required sets are central,
then returns to “Centralise data”. Mixed storage prioritises adoption. Other
projects' sets remain shared. Failed multi-set moves retain usable references.

Packing includes all referenced slices/projections and supports reopening,
slice changes and display-mode changes without external PNGs or the original
FITS file. Save after packing. External files remain until explicitly deleted.
FITS data are still required for analysis/new exports; FRELLED code is not bundled.
The central-storage warning defaults to 500 decimal MB every tenth interactive
opening. Its suppression/threshold are global FRELLED settings under LOCALAPPDATA,
independent of Blender preferences/projects. The slider's soft maximum is 10 GB.
Existing saved thresholds are retained.

## Validation and limits

Stage 27's report retains the initial storage/safety checks and earlier refinement.
Latest checks passed 55 Blender assertions and 13 GUI checks with isolated TEMP
fixtures/settings/configuration. They cover reuse, Save As/Copy, packing/recovery,
M33, automatic saves, failures, repository switching, both move directions,
selected/unused sets and partial moves. Screenshots confirm folder redraw without
mouse movement, both inspector rows, wrapping and the unused-set warning. A native
crash from retaining a dismissed popup region was corrected before the final run.
Syntax/whitespace checks passed. The full suite, large PNG workloads and native
file-picker clicks were not rerun. Existing user test projects were not changed.

Rhys's modified development blend remains outside the checkpoint. Comparison
found layout, startup metadata/path and World-colour changes, exceeding his
condition of including only a warning-limit change. That limit is global state.

Dependency lists describe known saved projects. External copies/moves can make
that list incomplete. Live recovery after another instance deletes/moves images
is deferred. Reconstruction preserves existing path/size/mtime source-identity
checks. Changed sources need confirmation and a new export identity; volumes
assembled from several exports require a full reload to change their source
consistently. Analysis and generated maps may need regeneration after data changes.

Interrupted cross-filesystem moves favour retaining originals. A crash may leave
an extra copy; journals reconcile locations without guessing that a remaining
source is safe to delete. Compatibility with preceding testing viewers is not
provided.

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
