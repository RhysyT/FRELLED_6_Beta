# Current handoff — Phase 5 Stage 27, 2026-11-05

## Scope and next action

Rhys authorised project management/shared FITS images, validation and local
commits. No push is authorised.
Placement choices, save routing and popup refinements are ready for review. Other Blender controls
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

Exports have permanent IDs and immutable manifests. `image_repository.py` owns
the registry and guarded storage operations. `asset_store.py` discovers PNGs.
`shared_images.py` resolves references and packing. `image_recovery.py` handles
reconstruction. `project_management.py` supplies controls and choices.

New images go centrally without a project, or into an assigned project's
`Assets/Cubes/`. Declaring a folder with loaded central images offers “Move to
project” or “Keep central”, then saves the viewer. Reusing another project's images
pauses loading for central/project/keep-here choices. Existing viewers follow
moves through the registry. Saving never moves existing PNG sets. Other managed
products retain their copy behaviour. Scripted saves use `viewer.saving.save_project`.
Dependencies update after successful saves and when saved viewers are opened.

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
Latest checks passed 76 Blender assertions and 12 GUI checks with isolated TEMP
fixtures/settings/configuration. They cover reuse, Save As/Copy, packing/recovery,
M33, automatic saves, failures, repository switching, both move directions,
selected/unused sets, paused choices and partial moves. Native popup buttons and
Save/Save As confirmation/cancellation were exercised. Management and deletion
dialogs match inspector width and use measured wrapping, with revised packing advice.
Syntax/whitespace checks passed. The full suite, large PNG workloads and native
directory-picker clicks were not rerun. User test projects were not changed.

The development blend was restored from Git and remains byte identical. Its Save
routes to Save As, including empty viewers. Working files save in place regardless
of dataset changes. Save As confirms existing targets after the browser closes.
The 500 MB warning is global, independent of the blend.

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
Rhys may empty Testing after its viewers/jobs close. Scratch folders regenerate.
The earlier cleanup audit remains in Stage 27's report. No cleanup was performed.
