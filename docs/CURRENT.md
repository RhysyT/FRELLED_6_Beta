# Current handoff — Phase 5 Stage 27, 2026-11-05

## Scope and next action

Rhys authorised project management/shared FITS images, validation and local
commits. No push is authorised.
Rhys accepted functionality at `9e55a5d`. Final recovery cosmetics are ready for
review after regular-font screenshot inspection and focused checks. The
[shutdown handoff](phase5-developer-tools/stage27/RECOVERY_HANDOFF_2026-11-05.md)
preserves the interruption point. Other Blender controls are separate.
Rhys authorises including his existing Roadmap.md
changes in commits. Preserve its contents without editing them.

The current branch remains `phase3-project-assets`. Phase 4 is accepted at
`phase-4-complete`; `main` retains Phase 2. See [local Git](LOCAL_GIT.md).
[Stage 27's report](phase5-developer-tools/stage27/README.md) records storage,
checks and limits.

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

New images go centrally without a project, or into its assigned `Assets/Cubes/`.
Casual reuse from any folder does not prompt or move files. Declaring a folder
later offers central/project/“Don't move” for borrowed sets, or “Keep central”/
“Move to project” for central sets. Reuse from another project with a folder
already assigned still asks. Existing viewers follow registry moves. Saving never
moves existing PNG sets. Non-cube products retain their copy behaviour. Scripted
saves use `viewer.saving.save_project`. Saves/openings update dependencies.

Standard folder fields replace the repository label and Analysis “Define folder”.
Declaration saves even empty viewers, suffixing filenames on collision. First-write
folder selection also saves. Failures restore live state and resolve retained
images. The central path is global. Changing it preserves dependency/location
records, including newer locations when returning to an earlier repository.

The cancellable browser measures physical PNGs and lists export settings and known
viewers/packing. Deletion rechecks dependencies and managed paths, preserving FITS
and unrelated files. Project folders holding images receive a deletion notice,
preserving user edits.

“Centralise data” and “Pack FITS images” share a row. Inspectors are narrower with
one “Close” button and text measured against popup width, including long paths.
Routine counts and threshold text are removed. Actual scan errors remain visible.
Folder changes cancel inspection and redraw editors immediately after the save.
Moves close their popup and paint a disabled interface with “Moving files, please
wait...” at the panel bottom before file work. Feedback clears on completion/error.

Central reuse after declaring an empty project remains central. Its inspector now
offers selected-only “Move to project”, warning about sets unused by the viewer.
The project inspector's “Centralise data” moves all local sets. With a project
assigned, the main action offers “Move to project” while required sets are central,
then returns to “Centralise data”. Mixed storage prioritises adoption. Other
projects' sets stay shared unless explicitly moved. Failed moves retain references.

Packing includes all referenced slices/projections and supports reopening,
slice changes and display-mode changes without external PNGs or the original
FITS file. Save after packing. External files remain until explicitly deleted.
FITS data are still required for analysis/new exports; FRELLED code is not bundled.
The central-storage warning defaults to 500 decimal MB every tenth interactive
opening. Its suppression/threshold are global FRELLED settings under LOCALAPPDATA,
independent of Blender preferences/projects. The slider's soft maximum is 10 GB.
Existing saved thresholds are retained.

## Validation and limits

Stage 27's report retains earlier checks.
Accepted functionality passed 97 integration assertions and 19 native GUI checks.
The current recovery refinement reran 97 assertions and five focused UI/recovery
checks, including both destinations, previous settings and a replacement FITS file.
Final regular-font screenshots were inspected for clipping and premature wrapping.
Recovery now matches Inspect's width, with labels above path fields, destination
toggles and only Locate/Regenerate actions. Successful Locate clears stale status.
The Stage 27 report retains evidence. The full suite and large PNG
workloads were not rerun. User projects and normal preferences were not changed.

The development blend was restored from Git and remains byte identical. Its Save
routes to Save As, including empty viewers. Working files save in place regardless
of dataset changes. Save As confirms existing targets after the browser closes.
The 500 MB warning is global, independent of the blend.
Save profiling found repeated reference/path scans. Saves now capture references
once rather than three times and avoid repeated manifest parsing. A 12-slice test
fell from about 0.15 to 0.10 seconds, not a large-file performance guarantee.

Dependency lists describe known saved projects. External copies/moves can make
that list incomplete. Live recovery after another instance deletes/moves images
is deferred. Reconstruction preserves path/size/mtime source-identity checks.
Recovery's explicit Apply accepts changed sources with a new export identity;
the low-level API still requires opt-in. Volumes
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
Stage 27 retains the cleanup audit. No cleanup was performed.
