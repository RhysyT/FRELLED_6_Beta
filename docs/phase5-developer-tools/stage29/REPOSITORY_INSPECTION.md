# Stage 29 — repository inspection and deletion

9 November 2026. Implemented and accepted by Rhys. This follow-up does not change
the accepted automatic/manual encoding policies or image ownership contract.
Rhys reported broadly successful FITS loading tests and deferred advanced
display/encoding considerations until after release.

## Inspection and popup readiness

Inspection already runs a background filesystem/registry scan. It obtains file
sizes from metadata, rather than reading every image pixel. Elapsed time depends
on the number of files/sets, filesystem latency and registry contention. Large
total byte size alone does not imply reading that many bytes.

Explicit inspection was absent from FRELLED's busy state. Its completion timer
also invoked the browser using the ambient context instead of the requesting
window/scene. Popup redraws could repaint an existing layout without rebuilding
it, retaining outdated rows, disabled controls or progress text.

`project_management.py` now records the requesting scene/window/area. Completion
invokes the native browser with an explicit context override. It has no selected-
or loaded-FITS requirement for central inspection. A queued repeated click
retains the original request. Failures to raise the popup produce a visible
Project management error and release the busy state, rather than disappearing.
Startup no longer blindly clears an active scan's flag or replaces a scan with
an automatic periodic warning scan. Saved transient progress is cleared when no
corresponding operation is running after reopening.

While explicit inspection runs, `operations.py` disables FRELLED panel controls,
retaining “Cancel inspection”. Project management displays “Retrieving files...”.
The message is removed and the controls are restored when the completed browser
opens. Automatic periodic measurements and ordinary post-move refreshes retain
their nonblocking behaviour. Explicit inspection and deletion also prevent a
FRELLED save from racing the operation.

Popup layout updates use `region_popup.tag_refresh_ui()`, as in the maintained
catalogue dialog. The binding belongs to its operator and is cleared on Escape,
Close, execution, file loading and unregister. This avoids retaining a temporary
region beyond its owner's lifetime. Merely tagging the underlying editor for redraw
does not rebuild a property dialog's cached layout.

## Deletion

The existing confirmation and immutable selected-row snapshots remain. Confirmed
filesystem deletion now runs in a worker thread, with no Blender data access in
that thread. The original browser greys its list, actions and Close button while
leaving “Deleting files...” active. The normal event loop paints this state before
work starts. The same message remains during the post-delete rescan. Completion
refreshes the rows and restores controls. No extra progress popup is stacked.

Directory containment, ordinary-file checks, set identity, shared-viewer
dependencies and registry locks remain in `image_repository.delete`. Dependency
changes still refuse deletion. Failures remain visible after the rescan. Loading
another file waits for an already started confirmed filesystem worker before
replacing its management state. Pending work not yet started is discarded.

The confirmation now says:

> This deletes image sets created from FITS data (PNG, TIFF or EXR files). It does not delete your FITS files.

The title and confirmation button say “image sets” too. The PNG-specific wording
Rhys suggested was broadened to include the TIFF/EXR formats now supported.

## List completeness

The UI has an eight-row scrollable viewport, rather than an eight-set limit.
All 23 valid mixed PNG8/PNG16/TIFF32/EXR32 fixture sets appeared, including the last
entry after scrolling and the extra bundle created by automatic loading. After
deletion, the list matched the remaining physical bundles exactly. A new scan
resets the active row so an invalid index from a longer previous list cannot
carry over. The list layout and scrollbar were otherwise retained.

A separate malformed-metadata case was reproduced: an unexpected JSON container
type could raise TypeError/AttributeError outside the per-directory error handler
and stop the entire scan. A deterministic test put that directory before a valid
set and observed the later set missing. Inspection now reports that directory,
marks the measurement incomplete and continues listing the valid sets.

The tests do not establish whether Rhys's previously unseen entries were due to
scroll position, a stale drawing or damaged metadata in his own repository.
His actual central repository was not mutated by these checks.

## Validation and evidence

Maintained tools: `tools/check_stage29_repository.py` and
`tools/review_stage29_repository.py`. Fixture deletion is restricted to isolated
test repositories through `work_paths` and the regression runner's environment.
All supplied FITS files, user repositories/assets and normal preferences were
preserved. The master blend was read as a trusted input and was not saved.

- [27 background checks](repository-evidence/checks.json): empty viewer, repeated
  clicks, busy/cancel/save guards, originating context, visible popup failures,
  all 23 sets and exact sizes, asynchronous deletion, preserved FITS inputs,
  changed-dependency refusal, post-delete completeness, malformed metadata and
  timer cleanup.
- [Nine native groups](repository-evidence/gui.json): empty/loaded inspection,
  final-row access, progress/disabled controls, clarified confirmation, confirmed
  deletion and refresh, then repeated Escape/Close lifecycle checks. Native draw
  states verify that completion removes the progress message and restores the
  refreshed list before closing the browser. No Python draw errors occurred.
- [Stage 27 storage](repository-evidence/storage.json): 17 checks.
- [Stage 27 management](repository-evidence/management.json): 106 checks, including
  saved dependencies, packing, recovery, explicit movement and save behaviour.
- [Retrieving](repository-evidence/retrieving-empty-viewer.png),
  [empty browser](repository-evidence/central-empty-viewer.png),
  [last set](repository-evidence/central-last-set.png),
  [after loading](repository-evidence/central-after-load.png),
  [confirmation](repository-evidence/delete-confirmation.png),
  [deleting](repository-evidence/deleting-disabled-browser.png) and
  [refreshed browser](repository-evidence/deletion-finished-browser.png) were
  inspected. They show progress text clearing and the list's scrollbar/last row.

The full regression suite and real large-repository latency were not benchmarked.
Forced termination during deletion, disk failures and broader multi-window/
platform combinations remain outside these checks. The popup's requesting
window/scene was checked natively, and a changed ambient scene was tested in the
background. Rhys subsequently confirmed the improved behaviour with his actual
repository of over 1.4 GB and accepted this follow-up. The remaining small
Stage 29 issues will continue in a new conversation initiated by him.
