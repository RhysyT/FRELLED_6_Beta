# Stage 10c — first feature set, 13 October 2026

Implemented the four changes requested at the start of Stage 10c. Rhys accepted
the axes width, Coordinates layout, automatic Navigation and Sparse factor label.
Rhys accepted full help windows and icon-only buttons, then accepted placing every
help icon inside its panel body so it hides when collapsed. This first set is accepted.
Stage 10c continues with separately assigned features.

## Main axes and panel layouts

`viewer/analysis.py` adds a saved `line_width` setting, default 0.1, matching the
region-axis scale. `viewer/axes.py` includes it in the main-axis appearance cache
and passes it to the shared renderer. The default retains the previous thickness.
The control updates the bounding lines and both sets of tick marks immediately.
Region-axis appearance remains independent.

Coordinates now has internally labelled "Label size" and "Line width" sliders
on one row. "Sky coordinates" is above its dropdown. The dropdown and "Redraw"
share the next row. The dropdown retains its existing Pixels-mode disabling.
The rest of the Coordinates panel is retained, apart from the requested help icon.
Advanced import options now draws "Sparse factor" outside its slider on the same row.

## Automatic Navigation

`viewer/navigation.py` adds the saved "Auto" checkbox alongside the existing
"Set and display cursor coordinates" label. It defaults off, including in older
saved viewers. Off preserves the existing manual behaviour: pixel edits still
move the cursor, sky/spectral edits await "Take me there !", and direct cursor
placement awaits "Where Am I ?".

On immediately reads the cursor. Subsequent cursor placements refresh decimal
and sexagesimal sky coordinates, the spectral value/title and pixel coordinates.
Decimal, triplet, sign, spectral and pixel edits move the cursor. Changing between
Equatorial and Galactic refreshes the readout while retaining cursor position.
Source lookup applies its coordinate results as a guarded batch before moving.
Centre/peak actions also refresh readouts through the common placement path.

Existing WCS forward/inverse routines remain authoritative. A guarded read prevents
property-update recursion. `runtime.tick` polls a cached cursor/context signature
through the existing 0.05-second viewport timer, after the existing slice lock.
Coordinate edits use immediate callbacks. Loading or unregistering clears the
cache. Analysis file and spectral-scheme changes refresh from the cursor while
Auto is on. Existing 2D frame and sparse-slice rules retain precedence, so readouts
show the actual snapped cursor position. Zero stretch and unavailable WCS/source
produce a status message. Usable coordinates recover when that context changes.

## Editable help templates

Every top-level Display and Analysis panel now has an icon-only help button.
Fourteen Markdown templates under [docs/help](help/) supply full native windows through
`viewer/panel_help.py`. They have an overview and grouped `##` sections, all marked
`PLACEHOLDER`. Rhys can replace the text directly. Files are read whenever the
window redraws, so reopening help picks up edits without restarting Blender.
`###` subheadings are supported too. Missing files display a placeholder message.

The three existing disabled Display help icons now open these templates in their
original positions. All other icons now occupy the first row inside their panels.
Existing introductory labels share their row with the icon. Advanced display,
FITS operations and Spectral analysis gain short introductory labels for this row.
Navigation retains its full introductory label and "Auto" on the same row as help.
No help control is drawn in a panel header, so collapsing the panel hides its icon.
Region mapping uses the same full window. Its existing 15 guidance paragraphs were
preserved verbatim in `docs/help/analysis-mapping.md`, grouped under related headings.
Advanced-query files, help windows and operators were not edited. The Markdown
parser, Properties text wrapping and native sizing helpers are reused without modification.
`tools/prepare_stage10c_help.py` creates missing templates without overwriting
existing text, and is not part of viewer startup.

The first implementation used popovers, now superseded by full Properties windows
matching the query-help style. Windows have native vertical scrolling and a
"Close help" button at the end. Each page opens independently. Reopening the same
page raises its existing window and returns to the top. Button operators replace
popover controls, removing their dropdown arrows. The subsequent cosmetic pass
moved the header icons into panel bodies.
The native size follows query help (one third of monitor width, half its height).

Help windows use their own screen tags, poll filter, handles, timer and Ctrl+wheel
guard. The Scene panel filter is installed after query help's filter and removed
before it, preserving the original query behaviour and native panels. Normal Scene
panels and the other family's help panels stay hidden inside these windows. Viewer
unregistration restores native polls/keymaps and removes the timer. The new help
classes share the existing neutral UI style.

## Checks and evidence

Icon-placement evidence: [work/stage10c/help-icons-2026-10-13](../work/stage10c/help-icons-2026-10-13/).
`tools/review_stage10c_help_icons.py` ran in isolated Blender preferences. It checked
all 15 panels lack header help controls and passed a registration cycle. Inspected
expanded Advanced import/Coordinates/Navigation and upper/lower Analysis panels,
then collapsed Advanced import, Coordinates and Navigation. Their icons disappeared
as requested. Navigation's complete label, "Auto" and help icon fit the saved
400-pixel right panel. Nine changed viewer modules passed syntax parsing. GUI stderr
is empty and the task-owned process exited. The template and help text were not saved
or modified. Existing window behaviour was retained, without repeating scientific
or full help-window checks for this placement-only change.

Help revision evidence: [work/stage10c/help-windows-2026-10-13](../work/stage10c/help-windows-2026-10-13/).

- `tools/check_stage10c_help.py`: 60 background assertions covering all 15 pages,
  icon-only operator controls, grouped editable files, the preserved mapping text,
  independent query/new help polls, registration cycles, restored native Scene
  polls and resource cleanup. Query-help file hashes remained unchanged.
- `tools/review_stage10c_help.py`: 64 interactive assertions. Native click on the
  Navigation help icon, independent windows for every page, vertical mouse-wheel
  scrolling through the long mapping guide, page reuse and scroll-to-top, native
  sizing/titles, hidden Scene panels/sidebar, coexistence with query help and both
  kinds of "Close help". Every help window closed, with the main viewer preserved.
  Final GUI stderr is empty and the task-owned Blender process exited.
- Inspected `icon-buttons.png`, `navigation-help.png`, `mapping-top.png`,
  `mapping-bottom.png` (scrollbar and "Close help" visible) and
  `mapping-reopened.png`. Four changed modules passed syntax parsing. GUI config
  was created and asserted in the new evidence directory. The empty template and
  normal user preferences were not saved.

The initial help-window check found that `view2d.scroll_up(deltay=10000)` only
scrolls one increment. The new windows now use public page scrolling until View2D
stops changing. Two failed inspection attempts are retained in the evidence folder.
The final attempt verified return to the original top position. Query-help source
was left unchanged, as requested. No scientific controls were changed in this revision.

The initial feature checks below predate the replacement of popovers with windows.

Evidence folder: [work/stage10c/first-2026-10-13](../work/stage10c/first-2026-10-13/).

- `tools/check_stage10c_first.py`: 178 assertions in background Blender 5.2.1.
  M33 WCS roundtrips, manual/off behaviour, both sky systems, decimal/triplet and
  spectral/pixel callbacks, all three projections, Analysis spectral conventions,
  lookup, centre, live width/redraw, independent region geometry, grouped templates,
  save/reopen, unregister/re-register and cache cleanup.
- `tools/check_stage10c_slices.py`: 42 assertions using the existing small Stage 10b
  saved fixture without saving over it. XY/XZ/ZY frame locks, coordinate edits,
  stretch changes, sparse original indices, nearest-slice snapping, missing-source
  and zero-stretch messages, and recovery.
- `tools/review_stage10c_first.py`: six interactive assertions. Native Shift+right
  mouse cursor placement, full timer readout, immediate coordinate edits, and
  disabled Auto retaining entered values. Inspected Coordinates, Navigation,
  expanded Advanced import, upper/lower Analysis help icons and the Navigation
  template popover. Screenshots are in the evidence folder. Final GUI stderr is
  empty, and the task-owned Blender process exited.
- Seven changed viewer modules passed syntax parsing. Isolated GUI preferences
  were created and asserted within the evidence folder. Normal preferences and
  the empty development template were not saved or modified.

During checks, the first seconds-field assertion used a tolerance tighter than
Blender's stored float precision. The test now allows 0.03 arcseconds for seconds
fields, retaining tighter degree/pixel checks. The first GUI harness tried an
unsupported `location` operator argument and was corrected to native mouse events.
Its failure is retained as `gui-attempt1.txt`. The first popover inspection showed
that the query-help wrapper assumes a Properties View2D region. New popovers now
measure their own text width without changing query help. The first Auto-row
inspection also prompted a wider label column. Final screenshots were rechecked.
The background save reported a blocked external thumbnail-cache write, but the
new workspace blend saved and reopened with both settings intact.

No large-cube benchmark or remote catalogue lookup was run for this set. Lookup
batch behaviour used a deterministic result. Native mouse placement and the live
timer were verified interactively, while 2D scenarios were checked in background
Blender. Rhys's usual interactive review remains the acceptance step.
