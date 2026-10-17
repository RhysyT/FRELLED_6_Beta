# Current handoff — 2026-10-12

## Current scope and next action

Stage 10 is complete and accepted. Rhys accepted Stage 10a's three alignment
refinements, corrected timeline enlargement and action-colour hierarchy. The latest
refinement sets his requested brighter greens and restores filled grey backgrounds
for neutral controls that had blended into the panels. Rhys accepted this refinement
and marked Stage 10a complete in the roadmap. **Stage 10b will begin in a new,
user-initiated conversation.**
Neither roadmap was edited, and other roadmap notes do not authorise further work.

See [colour implementation and screenshots](../FRELLED%206/docs/GUI_COLOURS.md)
and the [Stage 10a report](../FRELLED%206/docs/GUI_STAGE10A.md). The
[pre-colour handoff](CURRENT_ARCHIVE_2026-10-12_PRE_COLOURS.md) preserves displaced
detail. The [M7 report](../FRELLED%206/docs/SPECTRAL_M7.md) and
[Miriad Roadmap](MIRIAD_ROADMAP.md) remain the detailed spectrum references.

## Current GUI implementation

Authoritative source remains under the inner `FRELLED 6/viewer/` directory.
`ui_style.py` wraps native layout drawing, retaining original operator callbacks,
properties, polls, tooltips and invocation contexts. Important actions draw using
the selected operator theme shade. Other actions use its normal shade. These draw
flags do not alter the action's stored settings or make it a scientific toggle.

The brighter green applies to "Load data" (also "Reload selected"), "Load selected
file", "Redraw", "Resolve source", "Where Am I ?", "Take me there !", region "Add",
map "Generate" and spectrum "Full". Other actions use darker green. Both use white
text, with Blender's usual dimming when disabled. The requested RGB values are
(0.141, 0.341, 0.204) for ordinary actions and (0.220, 0.533, 0.325) for important
actions, stored by Blender with 8-bit rounding. Operator-based state choices,
including 2D/3D, Wire/Solid and map visibility, use the native menu widget's
grey/blue style. Regular property toggles, radios and sliders retain their own
standard theme groups.

Help, information and file-folder icons use filled neutral grey drawing. The disabled
Min/Max placeholders in the empty Display panel are also neutral. They were operator
placeholders rather than real sliders, which explained their former green tint.
Scene/view-layer controls, timeline header actions and the file-browser header
use neutral drawing in FRELLED contexts. Normal menu-item backgrounds now use the
original operator grey, restoring visible shapes for unselected 2D/Wire, unavailable
Min/Max controls and folder icons. Query Close retains the native blue confirmation
style and Enter behaviour. No interface ordering, tooltips or science functions
were changed in the colour pass.

`runtime.py` stores/restores the operator theme's normal/selected backgrounds and
text colours, the normal menu-item background, and the original preference-autosave
flag. Colours are session-only,
with autosave disabled while installed. `__init__.py` installs/removes draw wrappers
alongside registration. The widget theme itself is global to the Blender process.
The current FRELLED panels and headers supply the exclusions. Other editors are
not custom-styled; open native menu items also share the filled grey background.
Wider standard-Blender integration remains a later task.

Previously accepted layout remains: heightfield vertex controls precede the aligned
lock/generate row, with "Generate / enable" on the right. Velocity "Enable" has
the same column gap as Opacity/Colour. "Sky coordinates" aligns with "Label size".
Default "View", "Animation" and "Tool" panels remain filtered in FRELLED scenes.
Advanced query still has one lower-right Close button with its exact requested
tooltip. Existing help windows retain their closure behaviour.

The timeline body target is 1.8 times its header (58 pixels with the reviewed
32-pixel header). Normal startup's cached active region initially rejected boundary
resizing. Two native editor swaps restore contents before redraw and clear that
cache when needed. This permits resizing without mouse warping or source-blend
rewrites. The prior normal-launch check verified 40 to 58 pixels, preserved viewport
settings and selected frame 53 in the lower band. Larger timelines remain as they are.

## Checks and limits

Background Blender 5.2.1 passed colour-role checks for every important caption,
neutral icons/placeholders and state controls. Registration/unregistration restored
all edited colour arrays and preference autosave. All 28 draw wrappers were
installed successfully, including the original header draw methods' restoration.
Syntax checks passed for the three colour source files.

Isolated GUI screenshots were inspected for Display, Navigation, region/map controls,
spectral controls and advanced query. Both 2D/3D directions reached their original
callbacks with the expected targets. Wire/Solid also switched both ways through
their original controls. Query Enter closure retained popup cleanup. Normal trusted
startup loaded the styles without errors and retained the 58-pixel timeline body.
Scientific actions were not executed for cosmetic validation. Temporary region
fixtures and screenshots are under `FRELLED 6/work/stage10a/colours/`. No source
blends, FITS data or scientific products were rewritten. Test setup errors and
corrected input targeting are recorded in the colour report. The latest refinement
repeated the toggle and query closure checks and visually verified the restored
neutral backgrounds. Palette readback, untouched native slider/property-toggle
backgrounds, unregister restoration and syntax checks passed. New evidence is under
`FRELLED 6/work/stage10a/colour_refinement/`.

## Accepted science

M0–M7 and Stage 9 remain accepted. Position-fitting improvements are deferred until
reproducible unexplained failures are available. Point extraction retains its original
rectangle after fitting. Masks exclude baseline samples, not FITS voxels. Mask Auto
requires a clipped footprint spanning three pixels in both spatial directions.
Pre-Hanning remains a saved declaration of one prior binomial pass without resampling.
Use 3 for the usual already-smoothed AGES cubes. The default is 0. It does not smooth
data. Existing WCS/beam/historical-library limits and the Sum flux placeholder remain.
User launchers preserve keymaps and enable trusted project startup.
