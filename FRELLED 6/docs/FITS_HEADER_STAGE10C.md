# Stage 10c — Analysis FITS header editing

Implemented 13 October 2026 and accepted by Rhys on 14 October 2026. Rhys confirmed
M33 data-unit changes, comment editing and warnings for protected values. Final
cosmetic wording/styling refinements are applied. Stage 10c is complete.

## Controls and behaviour

The right-hand panel is now **Coordinate configuration**, with **Setup coordinate
system** as its body heading. Adjacent **Edit FITS header** and **Save modifications**
buttons sit below the sky-coordinate/Redraw row. Existing controls retain their order.

The editor opens a separate native Properties window. It lists the chosen analysis
image HDU's cards in their original order, including repeated COMMENT and HISTORY
cards. Keyword, Value and Comment are editable text fields. The list scrolls and its
initial visible row count fits the window height. **Add new** appends/selects a row.
The final row is **Cancel**, **Revert**, **Accept**, in that order. Controls have tooltips.
Accept uses the brighter green primary-button styling. The introduction above the
cards explains field editing and protected-value warnings, emphasises pressing
Accept, and directs users to Save modifications for disk changes. The opening,
saving, Cancel and Revert tooltips use Rhys's accepted final wording.

Values use FITS notation: quoted strings, unquoted integers/reals, T/F booleans,
complex pairs and blank undefined values. Plain unquoted nonnumeric text is also
accepted as a string. Double an apostrophe inside quoted text. Unchanged cards keep
their original card images, avoiding accidental conversion of string values to numbers.
New/changed cards are validated, including rejecting unterminated quoted strings and
comments that would be silently truncated. COMMENT/HISTORY text belongs in Value.

Edits are drafts until Accept. Accept applies them to subsequent analysis reads and
closes the window. Revert removes both draft and accepted edits and reloads the file's
header, leaving the editor open. Cancel removes accepted edits and closes the window.
The title-bar close button discards only the unaccepted draft, retaining any earlier
accepted version. Existing axes require Redraw, and existing maps/spectra must be
regenerated. An unrelated metadata edit preserves a manually chosen rest frequency.

Accepted headers are stored per absolute source path and per Blender scene in
`frelled_header_overrides`. They survive saving/reopening a viewer. Original size and
nanosecond modification time guard against silently applying edits to a changed file.
Revert resolves such stale overrides. Switching Analysis FITS does not transfer edits.

## Loading and saving

`viewer/fits_headers.py` contains the Blender-independent implementation. A seekable
virtual stream replaces one header and reads the remaining bytes directly from the
original file. Only the header is retained in memory. Astropy is not monkey-patched.
Ordinary, gzip and tiled compressed images are supported. Tiled images show their
actual stored binary-table header, with a UI note distinguishing image ZNAXIS cards
from the binary table's NAXIS cards. The primary cube is preferred, otherwise the
existing unambiguous image-selection rule is used. A fallback permits opening a
non-3D image header for repair when cube preflight is unavailable.

Analysis coordinate/WCS readers, spectra, moment/peak maps, contours, isosurfaces,
segmentation, and native Make/Mask FITS use the shared reader. Query, survey, region
and navigation coordinates inherit it through the coordinate layer. Display readers
and Display-based peak navigation continue using the disk header. Axes cache models
include an independent header token. Navigation sources are invalidated on changes.
Spectrum jobs carry an immutable header snapshot into their separate process, and
single-region diagnostic requests also carry it for reproducibility. Region map/query
history snapshots record the accepted header.

Save modifications opens a destination-choice dialog. New filename opens Blender's
file browser with its existing-file confirmation. Overwrite explicitly labels that
it replaces the Analysis FITS file. Both save accepted edits, not an open draft.
The writer streams the replacement header and original remaining bytes to a temporary
file beside the destination, flushes/fsyncs, checks source identity again, and publishes
atomically. New paths use exclusive publication in the core API. Source overwrite
clears its now-redundant override. Saving a new path retains the original selection
and accepted in-memory edits. Overwrite means subsequent Revert sees the newly saved
disk header, not a historical backup.

Stale CHECKSUM/ZHECKSUM cards on the edited HDU are removed. Data checksums and untouched
extensions are retained because their bytes do not change. Header growth is padded to
FITS blocks and does not overwrite data. The writer bypasses HDU serialization, which
would otherwise reconstruct structural keywords from array shape. See Astropy's
[structural-keyword behaviour](https://docs.astropy.org/en/stable/io/fits/) and
[Header serialization API](https://docs.astropy.org/en/stable/io/fits/api/headers.html).

Changes to structural/scaling keyword names or values trigger a confirmation on
Accept. This covers NAXIS/NAXISn, BITPIX, extension/table/compression structure, and
BSCALE/BZERO/BLANK. The warning explains possible data misinterpretation or unreadable
files and offers Apply anyway/Cancel. Comment-only changes do not trigger it. Invalid
dimensions can be saved exactly. Such a file is not promised to remain scientifically
usable, and analysis still reports its normal errors if the edited header cannot be
interpreted. Ordinary derived FITS maps continue using their appropriate calculated
dimensions. The exact-header bypass is specifically Save modifications.

## Validation and evidence

The accepted cosmetic pass on 14 October was inspected in a native M33 editor
window with isolated preferences and FRELLED's green action theme. The introduction,
scrolling list and bottom controls all fit. Accept is visibly brighter than Cancel
and Revert. Registered tooltip text was recorded in
[`header-cosmetic-2026-10-14/review.json`](../work/stage10c/header-cosmetic-2026-10-14/review.json),
with the inspected [`editor.png`](../work/stage10c/header-cosmetic-2026-10-14/editor.png)
alongside it. Blender exited normally. An initial preview-script import-path error
was corrected, and its diagnostic is retained in `attempt1-stderr.log`.

Evidence root: [`work/stage10c/header-2026-10-13`](../work/stage10c/header-2026-10-13/).
`latest-run.txt` identifies the final numerical/API run, currently
`183450-425607/checks.json`. `syntax.json` lists the 19 changed Python modules parsed.

`tools/check_header_stage10c.py` at the workspace root passed **62 assertions** in
background Blender 5.2.1. Checks include byte-exact source/payload/extension preservation,
header-block growth, duplicate commentary, typed values, invalid input, protected cards,
deliberately inconsistent dimensions, physical scaling, gzip/tiled images, extension
selection, exclusive saves, source replacement and stale-source rejection. It actually
generated peak maps, renzograms, isosurfaces, Make FITS and Mask FITS outputs with corrected
units, extracted spectra in-process and in a separate worker, and verified coordinate
and navigation integration. Scene isolation, rest-frequency preservation, blend
save/reopen and registration cleanup passed. All scientific output writes used fixtures.

`tools/review_header_stage10c.py` passed **20 GUI assertions** with isolated preferences
and M33 read-only, using the saved empty viewer layout. Evidence is in `gui-final/`.
Native mouse/keyboard entry into a cell passed, as did draft isolation, accepting units,
reopening, reverting, cancellation, protected confirmation/cancellation, save-dialog
opening, panel filtering, window closing and registration cycles. `editor.png` verifies
visible bottom buttons and `protected-warning.png` records the warning. The coordinate
panel is visible in `coordinate-panel.png`, although the deliberate `--disable-autoexec`
test launch also left Blender's startup-script warning in the centre. Normal launchers
already use trusted project autoexec. The final image was inspected, not presented as
a clean full-viewer screenshot. File-browser overwrite interaction was not driven with
native clicks. Save serialization/new-path/source-replacement paths were tested on
disposable fixtures instead.

The first GUI run exposed clipped bottom buttons. The visible-row calculation corrected
this and the final screenshot was inspected. One intermediate background run rejected
a three-argument RNA update callback. A two-argument callback now delegates to an internal
refresh helper, and subsequent registration checks passed. Save/reopen checks emitted
a nonfatal Blender thumbnail-cache write error outside the workspace. The blend itself
saved and reopened successfully, and Blender exited normally. Original FITS data,
legacy source, supplied viewers and normal preferences were not edited.
