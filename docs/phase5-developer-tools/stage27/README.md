# Stage 27 — Project management and shared FITS images

Implemented 4 November 2026, refined 5 November for review. This supersedes the Phase 3 independent
copy contract for exported FITS PNGs. Other project products retain their previous
ownership/copy behaviour. Rhys prioritised disk space and waived migration of the
old testing viewers. Other Blender controls remain a separate assignment.

## Storage and saved references

`viewer/image_repository.py` manages the durable central repository, SQLite
registry, inspection, guarded deletion and journalled relocation. The default is
`User Stuff/Image Repository/` beside the maintained checkout. Set
`FRELLED_IMAGE_REPOSITORY` for an alternative location. The panel's directory
field also selects a persistent global destination in the management settings.
Changing it retains known image locations and dependencies in the selected
registry, including newer locations when returning to an earlier repository.
Existing PNGs remain in place until an explicit move. This is not disposable
Testing storage. Unfinished exports and recovery jobs use `work_paths.py` and
become discoverable only after validation and publication.

Each immutable bundle has a permanent ID. The registry records its location,
known saved viewer dependencies and whether each successful saved viewer has all
its required images packed. Saved viewers also carry IDs, required filenames,
last-known locations and original export requests/results. Resolution checks
packed data, the saved local location and the registry. A valid saved local bundle
can repair a lost registry entry. Compatibility checks retain source path/size/
mtime, export range, encoding, shape and projection coverage.

Casual viewing exports centrally without declaring a project. Opening the Save As
browser also leaves storage unchanged. Declaring a project moves all centrally
held sets referenced by the current viewer into `Assets/Cubes/`. A set already
held by another project remains there and is reused directly. Moving a complete
set preserves its ID and avoids partial copies for sparse/subset reuse.

Save As and Save Copy share PNG references and still copy the other managed
products. `viewer.saving.save_project` remains the supported scripted entry point.
Successful saves update dependencies. Save Copy and failed saves restore live
project state and resolve any already-completed relocation. Low-level Blender
save operations do not provide the same project-management guarantees.

Relocation uses an ordinary rename on the same filesystem. Cross-filesystem
moves copy to staging, validate, publish the destination, then remove the source.
SQLite transactions coordinate mutations. Journals identify the operating process
and reconcile abandoned operations without interfering with a live owner.
An interrupted move can retain an extra source copy. Recovery favours preserving
files and does not automatically delete a remaining source after a crash.

## Management controls

“FITS Management” replaces “FITS Developer”. “Project management” comes first,
above “Safety limits”. Standard directory fields headed “Central image repository”
and “Define project folder” replace the repository label and Analysis “Define
folder” action. Selecting or typing a project directory saves the viewer there
automatically, including an empty viewer. It uses the current viewer filename,
or a FITS-based name for a new viewer, and adds a numeric suffix to preserve an
unrelated existing file. The first-write folder chooser also saves automatically.
Failed saves restore the preceding live project and resolve retained image paths.

Central and project measurements describe PNG bytes stored
physically in each location. References outside the current project are counted
separately. Measurements begin as “Not checked” and are marked stale after changes.

“Inspect” starts a cancellable background scan and opens a populated scrollable
browser when finished. Each set shows its FITS source, size, export range,
projection coverage and slice count. A second scrollable list shows known saved
viewers and saved packing protection. Selection starts unchecked.

Deletion refreshes known dependencies and asks for confirmation. Other saved
viewers produce the stronger warning. The current viewer receives a separate
notice when it uses the selected images. The dialog explicitly says that original
FITS files are not deleted. Mutation rechecks dependency records under the
registry lock and refuses changed selections, escaping paths, linked children or
unrelated files. It removes only the selected managed PNG sets and metadata.
Dependency records survive deletion for later recovery. Failed sets are reported.

“Centralise data” moves complete local sets back and
updates references. Project folders holding PNG sets receive
`ReadThisWhenDeletingTheProject.txt`; existing user edits are retained. This button
and “Pack FITS images” share a row. Routine set/error counts and the threshold
explanation are omitted. Actual inspection errors remain visible after scanning
finishes (the initial implementation replaced them with a summary).

The image browser is 450 Blender UI units wide, reduced from 850, with wrapped
descriptions and a single “Close” button. Its deletion confirmation remains
separate. Both “Inspect” buttons, deletion, centralising and packing have the
requested tooltips. Changing either folder cancels an in-progress inspection.

“Pack FITS images” packs all referenced slices/projections for all loaded volumes,
including those normally loaded on demand. The action displays an estimate and
requires a subsequent save to make the copy durable. It does not delete external
images or include unused exports. Newly loaded/exported images require packing
again. Packed image bindings remain usable for slice, projection and mode changes
without external PNGs. Analysis/new exports still need FITS inputs; FRELLED code
is not bundled in the blend.

## Warnings and recovery

FRELLED counts one interactive activation per process, excluding background
checks. Every tenth opening checks central PNG size asynchronously. The warning
appears only above the threshold, initially 500 MB (500,000,000 bytes). It directs
users to the panel and provides “Don't show this message again”. The panel toggle
and the safety panel's Apply checkbox share the same global setting.

Settings live at `%LOCALAPPDATA%/FRELLED/management.json`, independently of
Blender preferences and project files. `FRELLED_MANAGEMENT_SETTINGS` isolates
checks or overrides this location. The threshold is a warning, never an export cap.
Its soft maximum is now 10,000 decimal MB (10 GB). Existing user thresholds are
retained, including values above that soft maximum. The default remains 500 MB.

Missing required sets prompt a single recovery dialog with a set selector and
Locate, Regenerate or Continue choices. Regeneration is explicit and cancellable,
with central/project destination selection. Locating validates the bundle ID and
coverage. Reconstruction uses the retained original export settings. Changed or
relocated FITS sources require confirmation and receive a new export identity.
For a volume assembled from multiple sets, changing the FITS source requires a
full reload to avoid mixing old and new exports. Generated analysis maps may
also need regeneration after data changes.

## Validation

The final focused run uses the maintained regression runner with isolated
repositories, settings, Blender configuration and disposable fixtures:

- [Storage checks](storage-checks.json): 17 assertions, including no-copy reuse,
  sparse compatibility, dependencies, cross-filesystem failure preservation,
  concurrent writers, exact byte counts, guarded deletion and warning cadence.
- [Blender checks](blender-checks.json): 33 assertions using actual export workers,
  Save As/Copy, relocation, external Locate, failed saves, packed slice/mode
  switching with PNGs and source FITS unavailable, cancelled and confirmed
  recovery, changed-source identity, registry repair and supplied sparse M33.
- [GUI checks](gui-checks.json): eight checks, including rendered panel/browser/
  confirmation dialogs, cancellation and asynchronous handling of 500 metadata
  rows. No artificial large PNG cube was generated.
- [Stage 26 safety regression](safety-checks.json): 53 assertions.
- [Runner result](run-results.json), Python syntax/inventory audit and scoped Git
  whitespace checks. The full suite was not rerun.

Screenshots were inspected: [panel](management-panel.png),
[browser](image-browser.png), [deletion](delete-warning.png),
[packing](packing-confirmation.png), [warning](storage-warning.png).
The maintained suite now has 142 entries from 136 maintained scripts, with
406 scripts inventoried. Existing `asset_store` and `phase3_projects` check IDs
now run the new contract. Their former scripts remain as superseded evidence.

The GUI work exposed an existing reentrant-startup timing problem: immediate
panel updates during trusted file loading could crash native Blender. Interactive
repeat registration now defers setup until windows are ready. The first popup
implementation also failed to repaint background scan results reliably; inspection
now completes before opening the browser, with progress/cancellation in the panel.
Both cases were corrected and rechecked. A changed-source test initially used a
Windows memory-mapped write without a timestamp change; it now explicitly advances
the fixture timestamp to test the existing identity contract deterministically.

## Refinement validation — 5 November 2026

- [45 Blender assertions](refinement-blender-checks.json), including the preceding
  integration checks, blank/populated automatic saves, saved dependencies,
  reopen, filename collisions, save failure, persistent repository selection,
  switching back after relocation, the soft maximum and retained scan errors.
- [17 storage assertions](refinement-storage-checks.json) passed again.
- [10 GUI checks](refinement-gui-checks.json) passed with no audited draw errors,
  including cancellation on folder change and the Analysis Files panel.
- Inspected [the panel](refinement-panel.png), [the browser](refinement-browser.png)
  and [Analysis Files](refinement-analysis-files.png). The browser has one Close
  button and the panel's shortened actions fit together.
- Changed Python files parsed successfully and scoped Git whitespace checks passed.
  Test outputs/configuration/settings were isolated under TEMP. No user data,
  normal preferences or management settings were changed. The full suite and
  large image workloads were not rerun. Native file-picker mouse interaction was
  not automated. The folder fields' setters and resulting operations were tested
  in Blender, and their standard picker icons were visually checked.

`User Stuff/Testing` is disposable when Rhys no longer needs its test projects.
The cleanup audit found one central registry entry pointing into `Testing/New M33`,
with no saved dependencies recorded. The durable repository is a separate sibling.
Code, supplied FITS inputs and retained reports/screenshots are outside Testing.
Closing its viewers/jobs before emptying it avoids deleting files in active use.
Scratch directories are recreated as needed. No deletion was performed.

## Explicit limits

Known dependency records cannot account for all externally copied/moved viewers.
Deletion/relocation by another instance during live use is not automatically
repaired. Previous testing viewers are not migrated. Source-content edits that
preserve path, size and timestamp are not detected by the existing identity check.
Packing/moving/deleting large real repositories has not been benchmarked; only
inspection is asynchronous. Cancellation of a recovery retains disposable job
evidence, with no incomplete set published centrally. The 500-row check tests
metadata responsiveness, not a massive image workload. Other GPU/hardware
configurations and the full regression suite remain untested in this task.

No existing testing projects, supplied FITS files, legacy source, maintained viewer
blend or normal Blender preferences were modified. No Git push is authorised.
