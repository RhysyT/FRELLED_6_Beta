# Stage 10a colour pass — 12 October 2026

Rhys accepted the alignment and timeline changes, then requested darker green actions
with white text, two importance levels, and neutral state controls, help/file icons
and native header controls. Both roadmaps remain unchanged. Restart a viewer launcher
to load this drawing layer. Rhys accepted the colour hierarchy and then requested
slightly brighter shades and restored backgrounds for neutral controls.

## Palette and roles

`runtime.configure_action_colours` now uses these native operator theme values:

| Role | RGB | Text |
| --- | --- | --- |
| Ordinary action | (0.141, 0.341, 0.204), approximately #245734 | White |
| Important action | (0.220, 0.533, 0.325), approximately #388853 | White |

These are Rhys's requested values. Blender stores theme colours in 8-bit channels,
so reading them back gives the nearest multiples of 1/255.

Important actions are "Load data" (and its "Reload selected" variant), "Load selected
file", "Redraw", "Resolve source", "Where Am I ?", "Take me there !", region "Add",
map "Generate" and spectrum "Full". All other ordinary actions use darker green.
Blender still dims disabled controls. Caption matching is paired with the operator
identifier, so other buttons named Add or Generate are not promoted accidentally.

Operator-based state controls with an explicit `depress` argument use the native
grey/blue menu drawing style. This covers 2D/3D, multi-component/multi-volume,
Wire/Solid and map visibility. Property toggles, enums and sliders use their original
theme groups. The inactive Display Min/Max controls were disabled operator placeholders,
not numeric sliders. Those placeholders now use neutral drawing rather than green.

Help, information and file-folder icons use neutral drawing. The topbar scene/view-layer
selectors, timeline header buttons and file-browser header also receive neutral native
draw styles in FRELLED contexts. The refinement replaces the first pass's flat icons
and transparent unselected states with filled native grey menu drawing. Its normal
background is copied from the original operator grey before applying the greens.
This restores visible shapes for 2D, Wire, disabled Min/Max placeholders and file
icons. Selected states retain native blue. The original menus and operators remain.
The advanced query Close footer uses its native blue confirmation style and still
supplies one Close button with the same tooltip, positioning and Enter behaviour.

## Implementation and scope

New `viewer/ui_style.py` supplies a thin native-layout facade to existing draw methods.
Native operator properties are returned directly, so callers still assign the same
action, target, save mode and other parameters. The facade unwraps its draw owner for
native property controls and forwards other attributes/methods. Existing callbacks,
polls, tooltips and invocation contexts remain authoritative. Important actions use
the native selected draw flag solely for colour emphasis. No saved action state is
changed, and no default-Enter action is added.

`viewer/__init__.py` installs/removes these draw wrappers. Built-in header wrapping is
scoped to FRELLED scenes. `viewer/runtime.py` saves and restores normal/selected operator
backgrounds and text colours, the menu-item normal background, and preference autosave.
No user preferences file is
saved. Blender exposes widget colours globally rather than per operator. The native
styles provide exclusions in the current FRELLED interface; unrelated editors are not
fully custom-styled. Wider standard-Blender workspace support remains deferred.

The ordinary Blender slider, property-toggle, radio and error colours are untouched.
The session's menu-item normal background also becomes filled grey, so open native
menus share that base. Selected/hover colours and menu callbacks are unchanged.
No scientific code, UI ordering, FITS data, source blend or launcher changed.

## Validation and evidence

Background Blender 5.2.1 passed role checks for the entire important-action list,
default operator captions, state controls, help/info/file icons and placeholders.
Registration/unregistration verified restoration of all four edited theme arrays and
the original preference-autosave value. All 28 draw wrappers installed successfully.
Syntax checks passed for `ui_style.py`, `runtime.py` and `__init__.py`.

Isolated GUI screenshots were inspected. Both 2D/3D directions invoked the original
operator with targets 2D then 3D. Advanced query Enter closure cleared popup tracking.
Wire/Solid also switched both ways through the original controls. The multi-volume
panel showed "Load selected file" in the important role. A final normal trusted
embedded startup loaded the styles without errors and retained the 58-pixel body.
A temporary `Colour_001` region exposed region/map controls. No scientific mapping,
spectrum calculation, catalogue query or data import was performed for this colour pass.
Some actions are therefore shown disabled, with their normal dimming.

- [Display actions, states and placeholders](../work/stage10a/colours/display.png)
- [Navigation and coordinates](../work/stage10a/colours/analysis-top.png)
- [Region and map actions](../work/stage10a/colours/regions-maps.png)
- [Spectral controls](../work/stage10a/colours/analysis-lower.png)
- [Query action/neutral styles](../work/stage10a/colours/query.png)
- [Multi-volume load and state controls](../work/stage10a/colours/multi-volume.png)
- [Normal-startup log](../work/stage10a/colours/normal-startup.log)
- [GUI checks](../work/stage10a/colours/checks.json)
- [GUI check script](../work/stage10a/colours/check_gui.py)

Test incidents: the first probe attempted category selection before its first sidebar
draw, then succeeded after allowing the draw. The test script initially used the wrong
nested source path and panel name, and its first region name did not meet Prefix_001
validation. Task-owned windows left by initialisation errors were explicitly closed.
The pointer was centred on controls and allowed to hover after state redraws before
return clicks. Failed attempts remain beside final evidence. These corrections were
to the test harness, not science or user controls.

The native [Blender 5.2.1 widget renderer](https://github.com/blender/blender/blob/v5.2.1/source/blender/editors/interface/interface_widgets.cc)
selects separate styles for operator, menu, property-radio and slider drawing. The
installed Blender RNA and GUI probes established the drawing choices used here.

## Accepted-colour refinement

The new evidence is under `work/stage10a/colour_refinement/`. GUI inspection verified
visible grey unselected states, disabled placeholders and file-folder controls in
Display and Analysis, plus the requested greens. Native property sliders, including
disabled spectral controls, retain their normal colours and visible backgrounds.
2D/3D and Wire/Solid switched both ways through their original callbacks, and query
Enter closure passed again. Background checks verified both requested colours within
8-bit rounding, unchanged slider/property-toggle backgrounds, and full restoration
of edited theme values, autosave and header drawing after unregister. Syntax passed.
No FITS import or scientific action was needed for these cosmetic checks.

- [Refined Display controls](../work/stage10a/colour_refinement/display.png)
- [Refined region states and map actions](../work/stage10a/colour_refinement/regions-maps.png)
- [Refined navigation and file icon](../work/stage10a/colour_refinement/analysis-top.png)
- [Query and disabled spectral controls](../work/stage10a/colour_refinement/query.png)
- [GUI checks](../work/stage10a/colour_refinement/checks.json)
- [Theme restoration checks](../work/stage10a/colour_refinement/background.json)
