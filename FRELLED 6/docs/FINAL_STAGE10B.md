# Stage 10b — final axes, panel and slider adjustments, 13 October 2026

Rhys confirmed the preceding export progress, hidden selection/navigation, pixel
increments, Alt+B, internal-image prompt removal and axes-only Save As filename.
He identified the Toolbar chevron and collapse gesture himself. The roadmap is
unchanged. This final set is implemented and accepted by Rhys.

Rhys subsequently confirmed the Redraw exception, right-side layout and improved
mouse control. He clarified that a typed Min above Max must restrict **Min itself**,
without restricting Max. That correction and its current checks are included below.

Rhys accepted the corrected Min restriction and requested the final small layout
edit: opacity/colour Min/Max labels now appear above the numeric fields rather
than inside them. He declared Stage 10b complete and will start a new conversation
for Stage 10c, the final part of Phase 2. Neither roadmap was changed.

## First redraw after changing Analysis file

`analysis.redraw` compares the selected resolved path with the last successfully
drawn model. If it differs, an axes collection exists and its saved layout is XY,
`axes.commit(..., preserve_layout=True)` retains that layout for the replacement.
The replacement still uses the new FITS coordinates and bounds. The new model
records its source, so a subsequent redraw uses normal view-based reorientation.
Non-XY layouts, settings-only redraws and redraw during import retain their prior
behaviour. A failed redraw keeps the old collection and does not consume the
exception. This means the first redraw **after each new file selection**, rather
than a once-ever exception for the whole viewer session.

## Native panels on both sides

Coordinates and Navigation use the native VIEW_3D TOOLS region, flipped right.
Other panels remain in the UI region on the left. TOOLS does not accept panel
categories, so the two right panels appear together without tabs. The existing
panel styling and busy guards wrap their draws in the new location too.

N is mapped to a viewer-scoped operator toggling the right region. T retains its
left-region toggle. The operator poll leaves non-FRELLED scenes' native keys
available. Native TOOLS panels are filtered in FRELLED scenes using the same
reversible poll wrapper as UI panels. They return to their original registration
and poll state on unregister. The former graphical Toolbar region is consequently
used for these FRELLED controls rather than Blender's tool icons.

The empty `FRELLED_v6.0.0_dev.blend` template now stores a 400-pixel right region,
with its existing 509-pixel left region, workspace and timeline preserved. Its
previous copy is in `work/stage10b/final-2026-10-13/template-before.blend`.
No scientific objects or datasets were present or added. The replacement template
was saved through Blender and reopened to check its dimensions and startup text.
Its new default layout was inspected visually. Ordinary saved cube viewers may
still have the former narrow Toolbar width: drag the new right panel's left edge
out once and save the blend to retain the width. Startup does not inject pointer
events or write native region memory to resize existing viewers.

Blender's [5.2.1 viewport source](https://github.com/blender/blender/blob/v5.2.1/source/blender/editors/space_view3d/space_view3d.cc)
defines the separate regions used here. Their layouts remain native Blender UI.

## Adaptive live display ranges

`geometry.set_appearance` updates ID-property UI metadata when either endpoint
changes, or when the active dataset/volume/mode/export limits change. For both
opacity and colour ranges:

- Min normally has soft bounds from export minimum to current Max.
- Typing Min above Max sets a remembered Min floor at the typed value and gives
  that slider the export maximum as its soft upper bound. Dragging upward keeps
  the original floor. Typing below the floor relaxes it to the new typed value.
- Max always keeps the full exported soft range. Editing Min does not restrict it.
- Both retain the exported range as hard bounds for typed values.
- Typed reversed ranges remain allowed. For export 0–100, Min = 2 and Max = 1 give
  Min a drag range of 2–100 and Max a drag range of 0–100.

The scene stores remembered floors separately for opacity/colour and each
dataset/volume/mode/export-range scope. They survive save/reopen and a drag does
not ratchet the floor upward. Resetting the display range clears them. Merely
lowering Max below an unchanged Min does not declare a new Min floor. The original
implementation had applied the raised floor to Max instead, which Rhys corrected.

Float click steps are set to roughly one hundredth of the current soft span, capped
at 0.99 to retain six-decimal display, with a positive fallback for coincident endpoints.
Native slider dragging still uses the full soft span. Live shader values and
existing range reversal/logarithmic behaviour are otherwise unchanged. Per-volume
and 2D/3D appearance banks continue to use their existing persistence path.
Opacity and Clip alpha use RNA step 1, which means a numeric increment of 0.01.

The native [numeric slider handler](https://github.com/blender/blender/blob/v5.2.1/source/blender/editors/interface/interface_handlers.cc)
maps linear dragging across the soft span. Rhys confirmed improved fine control
in normal use and subsequently accepted the corrected minimum restriction.

## Validation

Evidence and isolated configuration are under `work/stage10b/final-2026-10-13/`.

The current minimum correction has separate evidence under
`work/stage10b/minimum-range-2026-10-13/`:

- [53 background assertions](../work/stage10b/minimum-range-2026-10-13/checks.json)
  passed for ordinary fine control, typed floors, stable floors while dragging,
  unchanged Max ranges/values, typing below a floor, independent colours/modes,
  Max crossing Min, save/reopen and reset.
- [Six GUI assertions](../work/stage10b/minimum-range-2026-10-13/gui-checks.json)
  passed. A native mouse drag moved Min from 2 to 15.6111 while its soft floor
  stayed at 2 and its ceiling stayed at 100. Max stayed at 1 with soft bounds
  0–100. Inspected the [drag screenshot](../work/stage10b/minimum-range-2026-10-13/minimum-drag.png).
  GUI stderr is empty and the task-owned process exited.
- The UI-only save/reopen fixture disables scientific load-post reconstruction
  because it intentionally has no exported-image manifest. The earlier probe
  produced an unsupported-manifest handler error; the corrected final run does
  not. Saving still logged the known external thumbnail-cache diagnostic.

The earlier set's checks below retain evidence for the user-confirmed axes/layout
behaviour and initial slider implementation. Its raised-Max-floor expectation is
superseded by the correction above.

- [43 background assertions](../work/stage10b/final-2026-10-13/checks.json) passed
  in Blender 5.2.1. Covers changed-file XY preservation, subsequent/non-XY/settings
  reorientation, failed-redraw retry, normal import reorientation, adaptive bounds
  and steps for both ranges including typed reversal/clamping/equal endpoints,
  RNA opacity/alpha steps, panel registration/scoping and native poll restoration.
- Saved/reopened the empty template copy and verified its right/left widths,
  empty scientific scene and trusted startup text. Inspected
  [template layout](../work/stage10b/final-2026-10-13/template-panels.png).
- [Eight GUI assertions](../work/stage10b/final-2026-10-13/gui-checks.json) passed:
  right/left placement and width, independent N/T hiding and restoration, adaptive
  native dragging and a fine Min staying below Max. The same 30-pixel gesture gave
  a delta of 220588.234375 across 0–1000000 and 0.220588237 across 0–1. Inspected
  [final controls](../work/stage10b/final-2026-10-13/panels-final.png) and
  [busy controls on both sides](../work/stage10b/final-2026-10-13/panels-busy.png).
  The final GUI stderr log is empty and its task-owned process exited.
- Syntax parsing passed for seven affected viewer modules. Rhys accepted this set.
  No full-size performance regression suite was required.
- The final label edit passed UI syntax parsing and was inspected in a fresh
  isolated viewer: [labels above sliders](../work/stage10b/minimum-range-2026-10-13/labels-above.png).
  Its GUI stderr is empty and the task-owned process exited.

### Screenshot-based panel refinement

Rhys requested a compact two-column arrangement after the initial above-field
label edit. Each range now has its heading, Log options, and labelled Min/Max fields.
"Different" sits beside the Colour Log checkbox and remains usable while the
linked colour controls are disabled. Shading shares the bottom row with "Display
FITS file". Mode/component/velocity disabling is preserved.

Blender hides fractional digits for whole values when the float click step is an
integer ([native formatting](https://github.com/blender/blender/blob/v5.2.1/source/blender/editors/interface/interface.cc#L662)).
Capping the range controls' RNA step at 99 (actual click increment 0.99) retains
six decimals without changing adaptive drag bounds or stored values.

Inspected [linked](../work/stage10b/display-layout-2026-10-13/linked.png),
[different colours](../work/stage10b/display-layout-2026-10-13/different.png) and
[fine-range](../work/stage10b/display-layout-2026-10-13/fine-range.png) previews:
0, 1 and 100 display six decimals, alongside fractional 23.148148. GUI stderr was
empty and the temporary viewer exited. Both edited modules passed syntax checks.
All 53 existing range assertions passed again, including save/reopen and remembered
Min floors. The UI-only fixture was copied into this evidence directory with an
empty source path to avoid an unrelated save-handler error in its incomplete
manifest. The known external thumbnail-cache diagnostic remains in the final log.
Rhys confirmed this panel refinement as perfect and explicitly accepted Stage 10b
in full on 13 October 2026. The handoff is ready for his Stage 10c conversation.

The initial TOOLS registration probe showed that categories are not allowed;
the two right panels now have an empty category. The first background fixture
needed an explicit axes draw, a separate 0–100 range scene, and an assertion of
the original absence of a native toolbar poll method. Early single-motion numeric
drag probes entered text editing without changing values. The final script
separates hover from press so Blender activates the intended button, then uses
two motion samples to cross its drag threshold and change the value. Pointer
warping was removed from the final check. These are test/registration corrections,
not additional user features.
The known external thumbnail-cache diagnostic remains possible during GUI saves.
No supplied FITS, earlier evidence blends, legacy source, system preferences or
roadmap was modified.
