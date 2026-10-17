# Current handoff — 2026-10-14

## Current scope and next action

Stage 10, Stage 10a and Stage 10b remain complete and accepted. Stage 10c's
[first feature set](../FRELLED%206/docs/FIRST_STAGE10C.md) and
[region operation histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md) are accepted.
The final requested feature, [Analysis FITS header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md),
is checked and accepted. Rhys confirmed M33 unit edits, comment edits and protected-value
warnings. The final requested tooltip, description and button-colour refinements are
applied. Stage 10c is complete. Await Rhys's next bounded request. Neither roadmap was edited.
The [pre-header handoff](CURRENT_ARCHIVE_2026-10-13_PRE_HEADER.md) preserves displaced
context and links. Detailed validation remains in feature reports.

## FITS header editor

External source is `FRELLED 6/viewer/header_editor.py` with the science/I/O layer in
`fits_headers.py`. The right panel is now "Coordinate configuration", with "Setup
coordinate system" as its body heading. Adjacent "Edit FITS header" and "Save
modifications" controls sit below the sky/Redraw row.

The editor is a native separate Properties window with a scrolling card list and
editable Keyword, Value and Comment columns. "Add new" appends a row. Final buttons
are "Cancel", "Revert", "Accept", with Accept using the brighter primary-button green.
The introduction explains editing/protected warnings, requiring Accept, and how to
save changes to disk. Tooltips use Rhys's final wording. The cosmetic pass was visually
checked in an isolated native M33 window on 14 October, including the brighter Accept
button and visible bottom controls. Evidence is in `header-cosmetic-2026-10-14/` alongside
the original Stage 10c work folders. Drafts are isolated until Accept. Revert removes
both draft and accepted edits for the file, reloads its original header and stays
open. Cancel restores the file header and closes. Title-bar close discards only the
unaccepted draft. Values accept FITS quoted strings, numbers, logical T/F, complex
pairs and undefined values. Unchanged card images and duplicate commentary are
preserved. Invalid input and comments that would be truncated report an error.

Accepted edits are stored per source path and scene and survive saving/reopening
a viewer. File size/mtime guard against stale overrides. Revert reloads a changed
file. An unrelated unit/comment edit preserves a manually entered rest frequency.
Coordinate caches include header identity, and navigation refreshes after changes.
Existing axes need "Redraw". Existing maps/spectra need regeneration.

Analysis reads use a seekable virtual stream with replacement header bytes and the
original payload. Coordinates, spectra, maps and native FITS operations use it.
Display readers remain separate. Spectrum job/region requests retain header snapshots
for the external worker and reproduction. Map/query histories include accepted edits.
Ordinary, gzip and tiled compressed files are supported. Tiled files show the stored
binary-table header, with a note distinguishing image ZNAXIS from table NAXIS.

"Save modifications" offers a new filename/file browser or explicit overwrite of
the Analysis FITS. It streams the replacement header and original remaining bytes
to a neighbouring temporary file, flushes and publishes atomically. Data and other
extensions are retained. Obsolete CHECKSUM/ZHECKSUM values are removed. Saving a new
path retains the Analysis selection. Overwrite clears the redundant override, and
Revert thereafter uses the newly saved disk header, not a historical backup.

Structural/scaling edits require confirmation on Accept. This includes NAXIS,
BITPIX, extension/table/compression keywords and BSCALE/BZERO/BLANK. A dedicated
header writer bypasses Astropy's dimensional repairs: deliberately incorrect NAXIS
values were saved exactly while preserving payload bytes. Such headers can prevent
analysis or make a file unreadable. Ordinary derived maps still use their calculated
output dimensions. The exact-header bypass belongs to "Save modifications".

Validation: 62 background Blender assertions, 20 GUI assertions and syntax parsing
of 19 changed modules passed. Checks covered actual maps/FITS outputs, spectra in a
separate worker, source/payload/extension preservation, gzip/tiled files, bad dimensions,
scene isolation, saved-viewer reopening and registration cycles. M33 GUI checks used
isolated preferences and native mouse/keyboard cell entry. Editor, warning and panel
screenshots were inspected. Evidence is under
`FRELLED 6/work/stage10c/header-2026-10-13/`, with `latest-run.txt` locating the final
science/API run and `gui-final/` holding interactive evidence. File-browser overwrite
was not clicked through. Serialization/overwrite used disposable fixtures. The report
records corrected callback/layout issues and the nonfatal thumbnail-cache error.

## Retained Stage 10c behaviour

Region operation histories remain in `FRELLED 6/Regions/<region>_maps.json` and
`<region>_queries.json`, alongside Mbspect. They append UTC timestamps, descriptive
operations and settings snapshots. Synchronous maps record completion, remote jobs
record submission. Automatic previews and live appearance edits do not log. Renaming
or deleting a region does not remove earlier history. Writes use atomic replacement,
retain corrupt history with warnings, and do not cancel the primary operation on a
logging failure. Full coverage and earlier 141 assertions remain in the history report.

Main-axis "Line width" remains independent of region axes, beside "Label size".
"Sky coordinates" sits above its dropdown/Redraw row. Advanced import uses the external
"Sparse factor" label. Navigation's saved "Auto" defaults off and synchronises cursor,
sky, spectral and pixel fields when enabled, with slice locking taking precedence.
Help icons remain in panel bodies and open scrolling Properties windows. Fourteen
help templates remain under `FRELLED 6/docs/help/`, including newly documented header
editing. Other unfinished help sections retain PLACEHOLDER text.

## Retained architecture and limitations

External Python under `FRELLED 6/viewer/` is authoritative. Reopen Blender to import
changes. Launchers preserve preferences/keymaps and enable trusted project scripts.
Coordinates/Navigation use the right TOOLS region (N), other panels the left UI region
(T). The empty viewer stores 400-pixel right and 509-pixel left regions. Older viewers
may need manual widening. First redraw after changing Analysis FITS preserves an
existing XY layout. Later/settings-only redraws reorient normally. Selection outlines,
Display-based peak navigation, sparse-plane cursor locking, movable planar maps,
image packing and scoped Alt+B clipping remain accepted.

Long scientific operations remain synchronous after busy controls paint. Native
dialogs are outside the common busy styling. Split views cannot clip independently.
The 15-field region coordinate format remains. M33's disk BUNIT is "Data Value", now
editable through this feature. Warning-restoration developer controls are deferred.
Baseline masks do not exclude FITS voxels. Pre-Hanning records earlier smoothing
without resampling. Position fitting awaits reproducible unexplained failures.
Existing WCS/beam/library limits and Sum flux placeholder remain. Supplied FITS data,
legacy source/installations, previous viewers and normal preferences were preserved.
