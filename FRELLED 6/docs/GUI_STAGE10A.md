# Stage 10a cosmetic GUI refinement — 12 October 2026

Rhys requested only the specific cosmetic adjustments below. Both roadmaps remain
unchanged. Restart a normal viewer launcher to load the new external source.
The original pale-green implementation below is superseded by the
[final colour pass](GUI_COLOURS.md). Layout and timeline decisions remain accepted.

## Changes

- Heightfield controls: function/scale first, vertex controls second, lock/generate
  third. "Generate / enable" is on the right, aligned with the controls above.
- Velocity colour controls: dropdown on the left, "Enable" on the right, with
  the same column gap as the Opacity/Colour Min/Max controls.
- Analysis: "Sky coordinates" label and dropdown share a row. The dropdown and
  "Label size" entry above start at the same horizontal position.
- Ordinary operator buttons use a pale-green background and dark text. Selected
  toggles remain blue. "Load data", "Load selected file", import buttons and
  Analysis actions share the green. Blender exposes operator colours through its
  session-wide theme, so inactive operator mode choices, file chooser icons and
  other ordinary Blender operators also use it. This is not a per-button theme.
- Default sidebar panels are hidden in FRELLED scenes using the existing scoped
  filter, now installed through native panel re-registration. Panels and original
  polls are restored on unregister. This fixes the requested default-tab visibility,
  without changing standard scenes' intended visibility.
- Advanced query has one lower-right "Close" button, using the same column
  proportions as the "Query FOV" field. Its tooltip is exactly "Closes the window
  without altering any settings". Blender's `template_popup_confirm` suppresses
  the automatic two-button footer and supplies native closure. Help is unchanged.
- Viewer setup grows an undersized timeline body to about 1.8 times its header
  height, matching Rhys's modified screenshot (58 body pixels with a 32-pixel
  header). Larger timelines are retained. The previous 20-UI-pixel minimum was
  below the saved viewer's existing timeline height, so did not enlarge it.

Source files: `viewer/ui.py`, `viewer/analysis.py`, `viewer/__init__.py`,
`viewer/runtime.py`, `viewer/catalogue_queries.py`. Science and action callbacks are
unchanged, apart from the new no-op operator used to label/describe query closure.

## Validation

Background Blender 5.2.1 registered/unregistered the viewer, checked all 82 native
sidebar polls return false in FRELLED, and verified restoration of operator theme
colours and preference autosave. The original selected-toggle theme remains intact.

The first-pass isolated GUI lifecycle check passed. A header-only timeline had 2 pixels
of usable area before adjustment and 28 afterwards at the test UI scale. Mouse click,
Enter and Escape closed the query. FOV remained 12.5 through closure and reopening,
and the popup tracking dictionary was empty after closure.
Screenshots of the affected controls were visually inspected. Heightfield controls
were disabled because the cosmetic fixture has no loaded cube. Their row order is
visible. "Load selected file" is also disabled without an additional file, retaining
the normal dimming of its new green background. The exact Close tooltip was displayed.

Rhys's subsequent alignment/timeline refinements passed a separate isolated GUI
check. The saved viewer's body grew from 40 to 58 physical pixels, with its 32-pixel
header retained, at UI scale 1.25. Repeated setup retained 58 pixels. An intentionally
larger body remained 88 pixels. Final screenshots show the velocity gap, heightfield
checkbox alignment, and matching left edges of "Sky coordinates" and "Label size".
Colours were left unchanged for the requested next pass.

### Normal-startup correction after Rhys's further review

Rhys accepted the three alignments but again observed an unchanged timeline.
A normal trusted embedded startup (without factory startup or manually calling
setup) reproduced the issue: Blender's `screen.area_move` poll rejects a cached
active screen region. Python window/area/region context overrides cannot clear
that native screen cache. The earlier manual setup check therefore did not validate
the user's launch path, despite reaching the intended size in that test.

`runtime.configure_timeline` now refreshes the cache using two native editor swaps
across the same boundary when the resize poll fails. They restore editor contents
before redraw. Blender's native swap implementation explicitly clears cached active
regions. The boundary resize then runs without mouse warping or rewriting a source
blend. The normal-startup test grew the body from 40 to 58 pixels and retained view
rotation, location, distance, perspective, shading, sidebar width/alignment, editor
types and the current frame. Reproduction errors are preserved in `before-fix.json`
and `before-fix-errors.log`. The accepted alignments and colours were untouched.

An input check selected frame 53 by clicking the lower grid area, 22 pixels above
the body bottom. It used the existing Dopesheet frame-change binding (Shift + right
mouse in the isolated config), without altering keymaps. Earlier attempts clicked
the horizontal scrollbar or used ordinary selection instead of frame change. They
are preserved as `scrollbar-click-attempt.json` and `select-click-attempt.json`.

The optional larger-body test initially attempted to call Blender's boundary resize
operator after mouse interaction. Its screen-edge poll rejected that context. The
test was corrected to perform editor-boundary setup before interaction, just as
startup does. Final results passed. Failed attempts are preserved in the refinement
folder. The timeline helper now explicitly supplies its own window region context.

Evidence:

- [Lifecycle results](../work/stage10a/checks.json)
- [GUI log](../work/stage10a/gui.log)
- [Display controls](../work/stage10a/display-3d.png)
- [Analysis coordinates](../work/stage10a/analysis.png)
- [Single query Close button](../work/stage10a/query.png)
- [Heightfield row order](../work/stage10a/heightfield-rows.png)
- [Load selected file colour](../work/stage10a/load-selected-file.png)
- [Displayed Close tooltip](../work/stage10a/close-tooltip-final.png)
- [GUI check script](../work/stage10a/check_gui.py)
- [Detail capture script](../work/stage10a/capture_details.py)
- [Refined Display alignments](../work/stage10a/refinement/display-alignments.png)
- [Refined Analysis and timeline](../work/stage10a/refinement/analysis-alignments.png)
- [Refinement results](../work/stage10a/refinement/checks.json)
- [Normal-launch result](../work/stage10a/startup/normal-launch-passed.json)
- [Normal-launch screenshot](../work/stage10a/startup/normal-startup.png)
- [Normal-startup and input check](../work/stage10a/startup/check_startup.py)
- [Frame-change result](../work/stage10a/startup/checks.json)
- [Frame selection in the enlarged body](../work/stage10a/startup/frame-click.png)

Config was asserted isolated before importing the viewer, with preference autosave
disabled. Source blends were opened read-only for checks, and only the disposable
`work/stage10a/review.blend` was saved. No FITS files or cached scientific products
were altered. Test windows were closed by their own timer scripts.

The first-pass captures included Blender's disabled-startup notice. Final captures
used a copy with embedded Text auto-start disabled, loading authoritative external
source explicitly after isolating preferences. Saving this copy reported the known
external-thumbnail-write warning but completed. Earlier evidence remains in
`work/stage10a/first-pass/`.

No new functionality, spectral regression suite, network catalogue query or cube
benchmark was required for this cosmetic scope. No unrelated bug was changed.
Rhys's visual review remains the acceptance step, especially colour and timeline size.

Blender's [popup implementation](https://github.com/blender/blender/blob/main/source/blender/windowmanager/intern/wm_operators.cc)
supports custom confirmation footers. Its
[widget implementation](https://github.com/blender/blender/blob/main/source/blender/editors/interface/interface_widgets.cc)
defines separate operator and toggle theme groups. The installed 5.2.1 RNA and GUI
were used to verify the APIs and actual behaviour here.
The [Blender 5.2.1 area swap implementation](https://github.com/blender/blender/blob/v5.2.1/source/blender/editors/screen/area.cc)
explicitly clears the active-region cache. The
[5.2.1 screen operator poll](https://github.com/blender/blender/blob/v5.2.1/source/blender/editors/screen/screen_ops.cc)
rejects that cache when moving area edges.
