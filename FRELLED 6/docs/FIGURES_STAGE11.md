# Stage 11 — main figure display options

18 October 2026. Implemented locally on `phase3-project-assets`, continuing the
functional Phase 3 project storage at Rhys's corrected request. `main` and the
preceding storage milestone remain unchanged. Rhys accepted the panel and layout
on 19 October, subject to the two final cosmetic corrections recorded below.
Stage 11 is complete with those corrections applied and visually checked.

## Behaviour

The left sidebar has a **FITS Figures** tab below **FITS Analysis**, containing
**Main display options** and native help. `viewer/figures.py` owns the scene
settings, callbacks, operators and panel. Existing viewers acquire defaults
through registration and runtime setup. The empty template was not rebuilt.

The 19 October layout revision puts Save, Load and the settings file on one row,
using three equal columns. Selectable is now beside the Axes map dropdown in
Region mapping, with a small gap and the width of Generate. Other map types
retain the full-width dropdown. The main axes colour is beside Hide in Coordinate
configuration. Convention takes half that row, Hide and colour a quarter each.
The font entry and browser end at the same horizontal position as the background
colour picker, followed by a small gap and the font label. Tooltips use Rhys's
requested wording. The preset tooltip always shows its header and uses Blender's
native description for the selected option only.

**Screen** selects black background and white main cube axes and labels.
**Print** selects white background and black main axes and labels. **Custom**
restores the most recent user colours. Editing any colour picker or loading
display settings selects Custom. The blend retains both the selected preset and
the independent custom colours. Presets do not change grid visibility, region
colours, selectability or the font.

Background updates every 3D viewport for the scene and the camera background.
A managed world shader mixes the chosen background on camera rays with the
existing world shader on other rays. White backgrounds therefore retain the
previous illumination, avoiding the legacy concern about saturating shaded
maps. Worlds shared by two scenes are copied before modification. Main axes
materials change directly and retain the chosen colour when regenerated.
Region axes keep the existing Region mapping colour controls.

**Grid** starts off and enables the native floor and orthographic grids.
The adjacent picker controls its colour. Native coloured origin-axis lines
stay hidden. Blender's theme stores grid colours in sRGB bytes, so the scene's
linear colour is converted before applying it. The native grid is a viewport
guide and does not render in a camera image. Its theme colour is session-wide,
so simultaneous Blender windows share that native colour. It is restored on
file loading and viewer unregister, and ordinary user preferences are not saved.
Split viewports receive the current scene settings through runtime polling.

**Selectable** starts off and locks region axes and labels against mouse
selection. Modern Blender's `hide_select` also prevents `select_set` and clears
an existing selection. Consequently **Select** in **Region mapping** explicitly
unlocks and selects the chosen region's visible axes. Those objects remain
available for editing until deselected, then runtime polling reapplies the mouse
lock (normally within 0.05 seconds). Main axes keep their pre-existing lock.
Regenerating regional axes uses the current Selectable setting.

The second folder button loads a TTF/OTF/TTC font, applies it to all text objects
in the scene, and packs it into the blend. Entering a path in the new font field
also applies the font. Invalid paths retain the active font and show a message.
The hidden applied-source path and editable path remap together during project
saves so an already packed font does not need its original file. Existing
viewers populate the entry from their current font. Main and region axes redraw to account
for the new text bounds. Axes construction and a dependency-graph handler apply
the chosen font to future text objects too. The saved project retains the packed
font without depending on its original file location. No new annotation UI is
included in this stage.

## Display settings text files and legacy evidence

The first folder button chooses the text-file path without saving or loading it.
**Save** writes the current background colour, grid visibility, grid colour,
region-axes selectability and main axes colour. Existing files prompt before
replacement through the UI. Without a project folder or full path, Save opens a
file browser. Relative filenames resolve against the project folder.

**Load** validates all five fields before applying any of them, rejecting missing,
duplicate or invalid values, nonfinite colours and values outside 0–1. It selects
Custom. The five `Label = value` rows match the beginning of the legacy format.
Later annotation rows in old files are ignored. Fonts, dropdown selection and
the saved custom snapshot are blend settings, outside this text format.

Relevant protected exports read for this task:

- [`FRELLEDFigures.py`](../../inventory/exports/FRELLEDFigures.py): preset callback,
  grid/background/axes controls, font browser and first panel.
- [`SaveFigureDisplay.py`](../../inventory/exports/SaveFigureDisplay.py) and
  [`LoadFigureDisplay.py`](../../inventory/exports/LoadFigureDisplay.py): five
  current display fields followed by four later annotation fields. The legacy
  format did not store the font or preset dropdown.
- [`BackColourFunc.py`](../../inventory/exports/BackColourFunc.py): background
  and world changes, with the warning against changing ambient illumination.
- [`ToggleAxesSelectFunc.py`](../../inventory/exports/ToggleAxesSelectFunc.py):
  region axes mouse locks. The old axes colour callback also changed shared
  wire colours and materials. The new colour control deliberately targets only
  the main cube axes and labels, as requested.

## Validation

Blender 5.2.1 LTS, supplied M33 header/axes, isolated configuration, disposable
outputs located using `viewer/work_paths.py`. No supplied FITS, legacy reference,
normal preferences or template blend was modified. No full science or
performance suite was needed or run for this panel.

- [`check_stage11_figures.py`](../../tools/check_stage11_figures.py): 33 integration
  assertions covering defaults, actual mapping selection, automatic relocking,
  main/region colour separation, presets and Custom, grid/background state,
  stable and shared worlds, relative paths, actual Save/Load operators, legacy
  and invalid files, existing/new text, packed fonts, axes regeneration, black
  and white Eevee background pixels, unchanged non-camera illumination,
  save/reopen via `saving.save_project`, help routing and unregister/register.
- [`review_stage11_figures.py`](../../tools/review_stage11_figures.py): 10 native
  GUI assertions covering tab position, runtime retention, font/region state,
  both file browsers, applying a Times New Roman font through the real browser,
  and default selectability. The GUI used trusted startup and the maintained
  session-only Blender 2.7 keymap.
- [Retained check results and inspected screenshots](../../docs/figures-stage11/).
  Screen, Print, Custom with grid, chosen font and both browser views were
  inspected. Camera renders independently verified black and white backgrounds.

Earlier test attempts exposed RGBA theme storage, native selection-lock semantics
and evaluated dependency-graph IDs. These were corrected before the passing
checks. The GUI fixture initially skipped its source-root bootstrap. The final
fixture executed the maintained startup before saving and reopened without
startup errors. An earlier sandboxed save also failed to write an optional OS
thumbnail. Final checks disable OS previews in the isolated test preferences.
These were implementation/test corrections, with no unrelated bug fixes.

The GUI review uses an axes-only M33 scene and larger wire regions for visibility.
Native mouse picking itself was not driven in these checks. Native mouse-lock
flags, real mapping Select, deselection and automatic relocking were exercised.
No camera/animation controls or later Figures panels are claimed complete.

## Layout revision checks — 19 October 2026

[`check_stage11_layout.py`](../../tools/check_stage11_layout.py) passed six focused
checks: existing-font migration to the entry, entering a new
font, invalid paths, browser selection updating the entry, and project Save As /
reopen after removing the copied font source. Fonts remain packed and the new
paths remap together. [`review_stage11_layout.py`](../../tools/review_stage11_layout.py)
checks four GUI conditions and captures the Figures panel, native preset tooltip,
expanded Coordinate configuration, Axes mapping with both Selectable states and
another map type. Unrelated Analysis panels were hidden only in the test session
to keep the affected controls visible. Their production defaults were unchanged.

[Results and inspected screenshots](../../docs/figures-stage11/layout-2026-10-19/)
retain this evidence separately from the original panel checks. No science,
rendering or broad storage suite was rerun for the layout revision. The earlier
reports and fixtures remain retained. No unrelated code bugs were changed.

## Final cosmetic corrections — 19 October 2026

The preset property's description now contains only the requested header.
Blender appends the selected option's existing description, without listing the
other options. The background and font rows use half-width groups, with a small
UI-scaled allowance for the native browser button's inset. This aligns its
visible right edge with the background colour picker.
The remaining font label can truncate naturally at the panel boundary.

[`review_stage11_final.py`](../../tools/review_stage11_final.py) captures the
Figures panel and selected Screen tooltip in isolated Blender. These were
visually inspected. The existing per-option RNA descriptions are unchanged.
[Final inspected screenshots](../../docs/figures-stage11/final-2026-10-19/)
record this cosmetic verification. Functional suites were not rerun for these
description and layout changes. Existing stage checks remain recorded above.
