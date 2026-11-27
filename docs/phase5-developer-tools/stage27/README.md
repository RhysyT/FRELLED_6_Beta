# Stage 27 — Project management and shared FITS images

Implemented 4 November 2026, refined and accepted by Rhys as complete on
6 November 2026. This supersedes the Phase 3 independent
copy contract for exported FITS PNGs. Other project products retain their previous
ownership/copy behaviour. Rhys prioritised disk space and waived migration of the
old testing viewers. The subsequent
[Blender controls](BLENDER_CONTROLS.md) assignment adds session developer controls
and console diagnostics, with its own validation record.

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

Casual viewing exports centrally without declaring a project. New exports with a
project already assigned go into its `Assets/Cubes/`. Declaring a project with
loaded central images now keeps them central without a placement popup
([27 November refinement](../../phase6-installation/beta-project-declaration/README.md)).
Casual reuse without a project never prompts. Declaring a folder afterwards offers
central/project/“Don't move” for borrowed images. Reuse with a project assigned still asks
before importing another project's images.
Moving a complete set preserves its ID and avoids partial copies for sparse reuse.
Saving, Save As and Save Copy never relocate existing cube PNGs.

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

Central and project measurements describe PNG bytes stored physically in each
location. Measurements begin as “Not checked” and are marked stale after changes.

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

Main “Centralise data” moves all complete local sets back. Project Inspect moves
only checked sets. Both inspectors disable movement and deletion without a
selection. Movement tooltips distinguish “all” from “selected”. Moving
updates references. Project folders holding PNG sets receive
`ReadThisWhenDeletingTheProject.txt`; existing user edits are retained. The main
movement button and “Pack FITS images” share a row. Routine set/error counts and the threshold
explanation are omitted. Actual inspection errors remain visible after scanning
finishes (the initial implementation replaced them with a summary).

The image browser is 450 Blender UI units wide, reduced from 850, with descriptions
measured against its actual width and a single “Close” button. Long path components
also wrap rather than truncate. Its deletion confirmation remains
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
Locate or Regenerate choices. Cancel dismisses without work. Regeneration is explicit and cancellable,
with central/project destination selection. Locating validates the bundle ID and
coverage. Reconstruction uses the retained original export settings. Changed or
relocated FITS sources receive a new export identity. The recovery dialog's
explicit Apply accepts these changes without a separate checkbox. The low-level
API still requires opt-in.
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

## Explicit move controls and redraw — 5 November 2026

Rhys confirmed centralising, deleting a disposable project directory and reloading
its data. Existing centrally stored exports reused after declaring an empty
project still remain central. This behaviour is retained, with explicit controls:

- Central “Inspect” places “Move to project” beside deletion. It moves only checked
  sets to the current project's `Assets/Cubes/`, preserving bundle IDs and registry
  dependencies. A confirmation warning names any selected sets not currently used
  by the viewer. Moving unused sets does not load them into the viewer.
- Project “Inspect” places “Centralise data” beside deletion. Like the main action,
  it moves all local image sets, regardless of the inspector's selection.
- With a project assigned, the main action becomes “Move to project” if the viewer
  references central sets. It moves those required sets. Once none remain central,
  the action returns to “Centralise data”. For mixed central/local storage, moving
  the central references into the project takes priority. Sets in another project
  remain shared there. Packing remains the neighbouring action.

`shared_images.move_to_project` validates central paths and selected identities
before moving anything. It uses the existing guarded relocation and preserves
usable references to completed moves if a later set fails. It writes the existing
project deletion notice. Movement invalidates inspection results and refreshes the
open inspector. Folder declaration explicitly redraws the editors after saving,
including empty projects and failure messages, without requiring mouse movement.

Validation uses fresh TEMP fixtures and isolated configuration/settings:

- [55 Blender assertions](moves-blender-checks.json), including central reuse
  after defining an empty project, both main actions, selected-only moves, unused
  confirmation preparation and execution, the project inspector's all-local move,
  changed-identity refusal and partial-failure reference preservation.
- [13 GUI checks](moves-gui-checks.json), including folder redraw after the deferred
  save without mouse movement, both inspector action rows, a real unused-set
  warning, cancellation, confirmation and main-action switching.
- Inspected [the updated folder](moves-panel.png),
  [project inspector](moves-project-browser.png),
  [central inspector and main action](moves-central-browser.png),
  [unused-set warning](moves-unused-warning.png) and
  [the panel after moving](moves-panel-after.png). The heading now fits on one line
  where space permits and paths wrap by measured width.
- Changed Python syntax and scoped Git whitespace checks passed. The full suite,
  large PNG moves and native file-picker mouse interaction were not rerun.

The first GUI attempt exposed a native crash when asynchronous redraw retained a
dismissed popup region. The crash backtrace identified `redraw_browser`. Keeping
the owning editor region avoids retaining freed popup memory. The full GUI
sequence passed after that correction. A rerun of the mutated crash fixture also
logged transient GPU texture warnings at startup, so final screenshots/checks use
a fresh integration fixture rather than that previously relocated viewer.

The user-modified development template was compared read-only with the committed
template. [The RNA/ID-property differences](moves-template-differences.json) include
saved layout dimensions, the startup code-root path, empty shared-image metadata
and the World colour changing from `(0.05, 0.05, 0.05)` to black. The 500 MB warning
threshold lives in global management settings, not the blend. Rhys authorised
including the blend only if its sole change was that limit. That condition is not
met, so the template is preserved and excluded from this checkpoint.

## Placement choices and save routing — 5 November 2026

This supersedes the initial automatic adoption-on-save contract and the earlier
unconditional adoption during folder declaration. The user's placement decision
is authoritative:

- New images are generated centrally without a declared project and in that
  project's `Assets/Cubes/` when one is assigned. Partial exports remain scratch
  work until validated and published.
- Declaring a folder with existing loaded central images asks “Move existing
  images to the project folder ? You can always change this later.” The two buttons
  perform the chosen move or keep-central action and save the viewer in the folder.
  Esc dismisses the choice without declaring or saving. The first-write chooser
  uses the same deferred path and resumes its pending operation after the choice.
- `project_assets.preserve` no longer adopts PNGs. Ordinary Save, Save As and Save
  Copy retain their locations. Save As may change the project/output root and copy
  non-cube products, while cube sets remain shared at their existing locations.
- Loading from another project's image folder pauses the export/import job before
  construction. The popup offers “Centralise data”, “Move to project” and “Keep here”
  with the requested existing-project reassurance. The project option is disabled
  without a project folder. The selected movement uses the guarded relocation and
  registry. Import resumes using the resulting paths. Esc cancels the pending load
  without moving images or replacing the previous viewer. Changed FITS identity is
  rechecked before completing a paused choice. Scripted/headless callers may pass
  `reuse_location` to `jobs.start_job`; their default is nonmoving reuse. The
  low-level `define_and_save` defaults to KEEP, with MOVE requiring an explicit arg.

Ordinary Save no longer routes through Save As merely because the loaded dataset
identity changed. `wm.save_mainfile` receives `check_existing=False`. Save As keeps
the browser's existing-target indication and adds an explicit Overwrite/Cancel
confirmation before replacing a file. It is deferred until the browser window has
closed, so it does not retain a freed browser/window. Low-level scripted overwrites
use `save_project`; a headless UI Save As refuses an unconfirmed existing target.
The File menu and shortcut routing cover empty viewers as well as loaded data.
Saving the actual development template opens Save As even when empty. Copies
outside the installation are ordinary working files, regardless of their names.

Management action and deletion confirmations now use 450 UI units, matching
Inspect. Text, paths and warning paragraphs use measured wrapping. The current-
viewer deletion notice gives the requested “Pack FITS images”/regeneration advice.

Validation:

- [76 integration assertions](placement-blender-checks.json), including earlier
  checks, both declaration decisions, publication after project declaration,
  central/project placement through all save modes, all three foreign-project
  choices and reopening the original saved owner. Pausing, cancellation and
  source-change refusal preserve locations and viewer state.
- [12 native GUI checks](placement-gui-checks.json) passed with no audited draw
  errors. Actual simulated button clicks exercised both declaration buttons and
  all three foreign-reuse buttons. Checks cover ordinary Save after identity
  changes, cancelled and accepted Save As overwrite, and the empty-template guard.
- Inspected [declaration](placement-declaration.png),
  [foreign reuse](placement-foreign.png), [management](placement-management.png),
  [deletion](placement-deletion.png) and [overwrite](placement-overwrite.png).
  Popups have matching widths and paths fill the available text width.
- Python syntax and scoped whitespace checks passed. Fixtures, repositories,
  settings and preferences were isolated under TEMP. The final integration run
  used fresh fixtures. GUI fixture diagnostics remain under TEMP. The full suite,
  large image workloads and native directory-picker mouse interaction were not
  rerun. The UI test logged a small native shutdown allocation diagnostic (about
  2 kB), with successful assertions and no draw errors.

During UI-test development, screenshotting a file-browser window after execution
closed it exposed a native use-after-free crash in the test harness. Screenshots
now use the surviving editor after the browser closes. Earlier click attempts
also found that popup bounds are zero during Python layout measurement; the
native button tests use the retained rendered positions with a fixed test window.

Rhys requested restoration of the unintentionally modified development blend.
`git restore --source=HEAD --worktree` restored that specific file. A byte/hash
comparison ([result](placement-template-check.json)) verifies it matches the committed template after all checks. The
global management settings and warning threshold were not reset or edited.
A cold Blender CLI startup of that restored template also imported the maintained
viewer directly from this checkout, with no FITS source or project folder assigned.

## Casual reuse, movement feedback and save cost — 5 November 2026

This supersedes the preceding unconditional foreign-reuse prompt. Without a
declared project, compatible images load in place from either central storage or
another project, without prompting or relocating them. `declaration_storage`
classifies loaded sets when a folder is subsequently declared. Borrowed sets
receive the three-choice popup with their locations. Central sets receive the
two-choice popup without repeating the repository path. Mixed storage uses the
three-choice popup. The selected placement applies to the loaded sets and the
viewer is saved in the declared folder. Choosing “Don't move” preserves references
to the original owner. Existing assigned projects retain the load-time choice.
Explicit scripted `reuse_location` directives still take precedence.

Both popup variants use Rhys's revised wording. The foreign popup offers
“Centralise data”, “Move to project” and “Don't move”. The central popup offers
“Keep central” and “Move to project”. Tooltips use the supplied text, including the
different keep-in-place descriptions. Inspectors now say “Known projects using
this data:”. No help-file content was added.

Movement uses the existing synchronous busy mechanism, with a short deferred
handoff after popup dismissal. A pre-move UI frame allocates and paints the active
“Moving files, please wait...” message at the panel bottom. FRELLED controls are
disabled across panels. A counter keeps that state until queued movement completes,
and cleanup clears it on exceptions or file load. Directory moves and cross-drive
copies still use the existing guarded relocation. Large moves remain synchronous,
not background/cancellable transfers.

The native checks exposed two redraw hazards during implementation. Drawing the
busy interface while a popup was closing could re-enter native popup teardown.
Movement now executes from the surviving editor after dismissal, using copied
operator properties rather than a retained operator/popup. A forced redraw alone
also painted before the new status row had space. Allowing a normal UI frame
before file I/O makes the message visible, as verified in the retained screenshot.

Save profiling confirmed metadata work rather than automatic PNG relocation:

- [Before](casual-save-before.json) and [after](casual-save-after.json) profiles use
  the same 12-slice fixture, copied into independent TEMP viewers and warmed with
  one save. Reference capture ran three times before and once afterwards. Path
  resolution calls fell from 283 to 93 in these profiles.
- `preserve` classifies cube directories once per scene rather than repeatedly
  decoding references for each image. Capture indexes old directories and uses
  sets to deduplicate filenames. Save preparation/post-save registration reuse the
  captured references, while standalone entry points still capture by default.
  Empty relocation mappings no longer trigger an unnecessary asset rewrite.
- Recorded wall time was about 0.150 seconds before and 0.098 seconds afterwards.
  These are small local, profiled saves, not large-cube or packed-file guarantees.
  The [before](casual-save-before.txt) and [after](casual-save-after.txt) cumulative
  profiles retain detail. Blender still writes the blend and FRELLED updates its
  registry/README and path metadata. Non-cube asset preservation remains supported.

Validation:

- [97 integration assertions](casual-blender-checks.json) passed, including prior
  storage/save/recovery cases, prompt-free foreign/central reuse, delayed choices,
  original-owner reopening, one reference scan per save and busy cleanup on errors.
- [19 native GUI checks](casual-gui-checks.json) passed with no audited draw errors.
  Actual buttons exercise all delayed choices. The unchanged Save/Save As checks
  also pass. The development template remains byte-identical to Git.
- Inspected [foreign declaration](casual-foreign-choice.png),
  [central declaration](casual-central-choice.png),
  [movement feedback](casual-moving.png), [completion](casual-after-move.png) and
  [the inspector heading](casual-inspector.png). The busy message is visible during
  relocation and absent afterwards. Both navigation and management controls grey.
- Syntax and scoped whitespace checks passed. All new fixtures, settings, viewer
  saves and Blender configuration were isolated in TEMP. User projects, supplied
  FITS inputs and normal preferences/settings were not changed. The full suite,
  large real PNG workloads and native directory-picker clicks were not rerun.
  The small native shutdown allocation diagnostic noted above remains.

## Recovery cosmetic refinement — 5 November 2026

Recovery now uses the same 450 UI-unit width as Inspect. Missing-set and path
labels sit above full-width fields. The introduction states that regeneration
uses previous settings. The redundant Continue action, changed-source checkbox
and trailing explanations are removed. Native Cancel remains available.
Regeneration has Central repository/Project folder toggles with the requested
tooltips. Project is unavailable without a declared folder. A blank optional FITS
source uses the recorded source. Locate uses “Images directory” and its requested
tooltip.

Popup text is measured proportionally against the configured dialog width.
Invoking-popup dimensions were unreliable for nested deletion confirmation.
Sidebar status uses the actual panel width and zoom instead of a fixed character
count. This addresses both clipping and premature regular-font line breaks.
Successful Locate also clears a stale missing-image status once all required sets
are available, a small related bug found during these checks.

Validation used isolated TEMP fixtures and Blender configuration:

- [97 integration assertions](recovery-refinement-blender-checks.json) passed.
- [Five native UI/recovery checks](recovery-refinement-gui-checks.json) passed with
  no audited draw errors. Actual controls exercised nested deletion, Cancel,
  Locate, both regeneration destinations and an optional replacement FITS file.
  Both regeneration workers retained previous export settings. The replacement
  was assigned a new export identity. See the [native log](recovery-refinement-gui.log).
- Final regular-font screenshots were inspected: [deletion](recovery-refinement-delete-nested.png),
  [Locate](recovery-refinement-recover-locate.png),
  [project default](recovery-refinement-recover-regenerate-project-default.png),
  [central toggle](recovery-refinement-recover-regenerate-central.png),
  [replacement source](recovery-refinement-recover-replacement.png),
  [central status](recovery-refinement-recovered-central-status.png),
  [project status](recovery-refinement-recovered-project-status.png) and
  [initial status](recovery-refinement-recovered-status.png). Text remains inside
  the popup and uses the available width. Labels and controls are readable.
- Scoped syntax and whitespace checks passed. The development blend remains
  byte-identical to Git. Supplied FITS files, user projects and normal preferences
  were unchanged. The full suite and large PNG workloads were not rerun.

Earlier larger-font testing was isolated stress testing. The final screenshots
and native checks above use the regular font. The [shutdown handoff](RECOVERY_HANDOFF_2026-11-05.md)
preserves the pause before final visual review.

## Selected Inspect actions and regeneration feedback — 6 November 2026

Both Inspect windows now operate only on checked image sets. Their Delete and
movement buttons are grey-disabled until at least one set is checked and scanning
has finished. Central Inspect still requires a declared project for moving.
Project Inspect captures its selection in the confirmation payload and validates
the project/repository locations, managed paths and permanent set IDs before
relocation. Changing a checkbox after confirmation cannot change its payload.
The main Centralise action still covers all managed sets in Assets/Cubes. Main
Move to project covers all centrally stored sets referenced by the viewer,
including those not currently visible. The main movement tooltips explicitly say
“all”, while the Inspect tooltips say “selected”.

Regeneration now participates in the shared FRELLED busy state. FRELLED controls
grey while its external worker runs. Cancel image recovery remains available.
The Project management panel shows “Regenerating images, please wait...” instead
of stale recovery status until completion, failure or cancellation. Starting and
clearing the job redraws the interface. One follow-up redraw paints the taller
panel after its initial layout, avoiding transient overlap with Safety limits.

A related failure-handling correction remaps completed centralisation moves even
if a later set fails. This mirrors the existing Move to project behaviour and
preserves usable references after partial failure.

Validation used fresh TEMP fixtures and isolated Blender preferences/settings:

- [106 integration assertions](selection-blender-checks.json) passed, including
  selected-only moves, frozen confirmation selections, identity refusal, main
  whole-folder centralisation, partial move failures and recovery busy cleanup
  after success, cancellation and a simulated failure.
- [Eight native UI/recovery checks](selection-gui-checks.json) passed with no
  audited draw errors. Actual popup actions confirmed a selected-only project
  move and unchanged unselected images. Both recovery destinations, previous
  settings and an optional replacement FITS file remain covered. See the
  [native log](selection-gui.log).
- Inspected regular-font screenshots of [Central Inspect with no selection](selection-central-disabled.png),
  [Project Inspect with no selection](selection-project-disabled.png),
  [selected actions](selection-project-enabled.png),
  [one-set confirmation](selection-project-confirmation.png),
  [regeneration feedback](selection-regenerating.png) and
  [completion](selection-recovered.png). Controls and the temporary message
  display within their panels. Completion removes the message and restores controls.
- Syntax and scoped whitespace checks passed. The development blend remains
  byte-identical to Git. Normal preferences, user projects and supplied FITS files
  were unchanged. The full suite and large real PNG workloads were not rerun.

The first sandboxed check was blocked by Windows multiprocessing-pipe permissions.
The unsandboxed integration run passed. Early native attempts needed test-driver
corrections for popup coordinates and prepared-selection redraws. The retained
final run uses freshly drawn popups and includes the one-time status redraw fix.
Rhys's help revisions are included unchanged for his continued editorial review.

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
