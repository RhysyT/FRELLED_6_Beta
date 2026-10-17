# Region mapping GUI shell — Stage 8

17 September 2026. Implements the accepted [panel plan](REGION_MAPPING_PLAN.md) with Rhys's refinements. **GUI only; scientific features and real product actions remain placeholders.**

## Native colour pickers restored — 18 September 2026

**Accepted by Rhys:** the complete native colour pickers are preferred even with an HSV startup default. The GUI is ready for subsequent mapping implementation. No further RGB-default workaround is requested.

Supersedes the custom RGB popup below. Rhys wants Blender's complete native picker, matching Display options, with RGB/HSV, Linear/Perceptual, Hex and the eyedropper. Axes now has **Text size / Line width / solid-colour swatch** in three equal-width cells on one row. Region setup uses a fully coloured native swatch in its existing four-cell bottom row. Custom RGB-only panels and icon-preview machinery were removed. Existing colour properties and callbacks are unchanged.

**RGB default limitation:** a fresh Blender process still starts the native picker in HSV. Selecting RGB once is remembered across both pickers during that process, and HSV remains selectable. This was verified with actual simulated mouse events in installed Blender 5.2.1. Python exposes the picker shape preference, but not the RGB/HSV tab state. Blender's [native implementation](https://github.com/blender/blender/blob/main/source/blender/editors/interface/regions/interface_region_color_picker.cc) stores this choice in a private session-wide variable initially set to HSV. RGB-at-startup is not implemented. No binary patch, global preference edit or automatic input injection is used in the viewer.

Validation: 123 existing shell checks passed. `tools/check_native_colour_gui.py` captured actual swatch layouts, the initial full region HSV popup, switching to RGB, axes opening in RGB, axes switching to HSV and back, and region reopening in RGB. Evidence: `work/viewer-checks/native-colour/gui/`. Config was isolated and preference autosave disabled. An initial test-queue read collided with a file write and exited; the harness now retries incomplete JSON reads and the subsequent run completed. Prior GUI harnesses no longer call removed custom panels. Master blend, FITS sources and normal preferences are unchanged.

## Accepted GUI and wording refinement — 18 September 2026

Rhys accepts the layout, grouping and workflow. The mapping panel now says **Colour scheme** and uses **Linear** for contour/surface step spacing. Tooltips use the requested concise wording, quoted references to other controls and full sentences instead of semicolons. All remain marked PLACEHOLDER. These preferences are now standing instructions in the root `AGENTS.md`.

Minimum/maximum, step and factor descriptions distinguish maps, contours and surfaces. Contour/surface UI aliases read and write the original saved properties, preserving saved settings and backend-facing names. Enum tooltips supply the requested general descriptions and option-specific text, including an explicit newline in the colour-transfer option descriptions. Brightness/contrast, opaque/transparent, survey, cutout width, generation/selection/deletion and text-size wording were simplified as requested. User-facing descriptions generally call generated objects maps.

Axes colour opens a dedicated wheel with explicit R/G/B fields, matching Region setup, without changing the session's native colour-picker preference. It has its own preview icon and unregister cleanup. The longer Colour scheme label exposed truncation beside the single-colour swatch during visual inspection. A compact swatch now leaves more room for the label and selected scheme.

Validation: **123 bounded shell checks passed**, including shared-value writes/reads and save/reopen through the context-specific fields, tooltip markers and registration cleanup. Five targeted layouts and the explicit axes RGB popup were captured with isolated preferences under `work/viewer-checks/mapping-wording/gui/`. RGB fields were visually confirmed. The attempted numeric/transfer hover captures did not display tooltips, so their wording was checked through registered RNA rather than those screenshots. The final compact-swatch adjustment passed background panel drawing but has not had another screenshot pass. No scientific features or existing map behaviours were added.

## Trying the panel

Restart the maintained development launcher and open **FITS Analysis → Region mapping**, below Region setup. No master-blend rebuild is required; external Python remains authoritative.

- The first control is the grouped product dropdown. Each of the eleven product choices remembers its own settings, including through save/reopen.
- Data maps expose Actual/Normalised, Min/Max, Linear/Log, image palette, brightness/contrast and Opaque/Transparent. Transparent reveals Opacity.
- Integrated/peak contours expose Min/Step/Max/Thickness, Additive/Multiply, palette, spectral-position/contour-level colouring and the applicable Global/Local/Selected range. Multiply shows Factor instead of Step. Invalid spacing shows an explanatory line without rewriting the values.
- **Renzograms have exactly one Level and Thickness**. They have no multi-level or spacing controls. Single colour works for both ordinary contours and renzograms, exposing a colour swatch and hiding spectral colour controls.
- Isosurfaces expose level spacing, palette/single colour and transparency, without line thickness. Segmentation exposes the external file chooser, palette/single colour and transparency; it does not inspect the file.
- Survey image exposes SDSS, Legacy Survey, GALEX, Pan-STARRS or custom HiPS; an optional dataset/band/HiPS identifier; RGB/single-band display; brightness/contrast and transparency. Only single-band display exposes a palette. Collapsible Cutout options contains requested image width. No dataset availability is promised and no query is made.
- Axes expose text size, line width and colour, with Analysis coordinate conventions indicated.
- Generate/Select/Delete and Sum flux Cubes/Arbitrary/Recalculate report **PLACEHOLDER** with target information. They do not generate, select, delete, hide or calculate anything. They remain clickable without data or selection so the layout and tooltips can be reviewed.
- All new user-editable property and action tooltips carry **PLACEHOLDER**. The question-mark popup explains scope and intended future behaviour.
- The footer shows the actual selected-region count and active region name. Normalised mode reports that actual values become available after generation. Changing Actual/Normalised currently changes only the GUI setting: physical-range conversion requires scientific statistics that do not exist yet.

Appearance controls save intended settings only: no existing maps or FITS objects change. Step is disabled for equal contour endpoints. Image bounds may be reversed; generated levels must ascend. Numeric fields adapt to two columns at narrow widths, with Width as a compact caption for Thickness. The Sum flux label moves to its own line when narrow.

## Visibility and ownership boundary

The visibility area reads a minimal, read-only product-membership seam and shows **No generated products** in a fresh viewer. Existing entries would appear in fixed four-cell rows, in product order, with separate survey variants and visible/hidden/mixed icons. Buttons remain placeholders. GUI verification uses clearly named disposable fixture objects only; the user's viewer contains no invented map products.

The seam uses a direct region-object pointer (`frelled_mapping_region`), product identifier (`frelled_mapping_product`) and optional variant (`frelled_mapping_variant`), not names. Renaming the fixture owner does not break its lookup. This is not the complete product ownership/lifecycle implementation: persistence identity, duplication, real Select/Delete, region-delete cascading, regeneration and cleanup are still work for the first backend. Existing Region setup naming and deletion are unchanged. Rhys permits shorter/free-form product names provided individual region products remain independently manageable.

## Internal mesh limit

`mapping.MAX_PRODUCT_VERTICES = 1_000_000` and `check_mesh_budget()` define/check a cumulative budget for one region product across all member meshes/levels/components. Exactly one million is allowed; exceeding it raises a cancellation error. The limit is not exposed as a setting; user adjustment is deferred to Phase 5.

There is no mesh generator in this shell. Each future generator must check counts during staging and before commit, discard its entire oversized staged product, and retain any previous successful product. Checking each level independently is insufficient. The helper passing its boundary checks does not establish enforcement by backends that do not yet exist.

## Source and verification

Source: `viewer/mapping.py`; registration and Scene pointer in `viewer/__init__.py`. Existing display/scientific code, master blend, supplied FITS, legacy reference, launcher and normal preferences are unchanged.

`tools/check_mapping_shell.py` passed **112 checks** in installed Blender 5.2.1: all product/narrow layout paths, conditional controls, single-level renzograms, colour/opacity variants, relevant tooltips, invalid spacing, actual placeholder operators preserving objects/meshes/images/selection/visibility, name-independent fixture lookup and deletion, cumulative budget boundary/rejection, per-product settings, save/reopen and unregister/re-register. These are shell checks, not scientific validation. Evidence: `work/viewer-checks/mapping-shell/checks.json` and disposable `shell.blend`.

`tools/check_mapping_shell_gui.py` captured fourteen actual product/variant layouts, a narrow contour panel, a five-product visibility fixture, help and a real Generate hover tooltip using an asserted pre-created isolated config with preference autosave disabled. The inspected final layouts show labelled toggles, readable level fields, single-level renzograms, colour/opacity variants, custom survey options and four visibility buttons on the first row with one on the next. The hover tooltip visibly ends in PLACEHOLDER. Sidebar widths were 350 and 571 pixels at the isolated configuration's UI scale.

Initial screenshots exposed empty captions on expanded enums with empty RNA titles; explicit enum buttons corrected them. Initial visibility grid rebalanced five entries into three columns; explicit equal-width cells replace that layout. Narrow text wrapping and Sum flux spacing were refined; wide contour labels now sit above the four numeric fields to prevent truncation. A simulated product-menu click did not capture an open menu (`product-menu.png` is a closed panel); product variants were selected through RNA for layout inspection, not a successful mouse walkthrough of that menu. User workflow review remains next. Evidence: `work/viewer-checks/mapping-shell/gui/`.

No FITS science, network retrieval, large-data performance or scientific image generation was tested. Next: Rhys's layout/workflow/tooltip review, then one real product backend at a time.
