# Stage 12 — region annotations

Implemented 19 October 2026 on the local `phase3-project-assets` branch.
Accepted by Rhys, including a final brighter green Add button using the standard
primary-action style. Stages 11 and 12 are complete. No changes were pushed.

## Behaviour

The **Region annotations** panel follows **Main display options** in the left
**FITS Figures** tab. It offers Arrow, Plus, Cross, Box, Circle/torus, Beam line,
Beam and Text. The text entry appears only for Text, initially containing
`Space Monkeys !`. Help has a routed PLACEHOLDER for Rhys to fill in.

Add requires exactly one selected analysis region. It creates a mesh or editable
Blender text object at the 3D cursor, initially facing the cube's XY view (Blender
Front). Existing selection is preserved. Each annotation has an object reference
to its owning region, like maps. Ownership survives region renaming and blend
save/reopen. There is no transform parenting: moving a region does not move its
annotations. Annotations remain manually selectable and editable.

The colour and Scale fields specify new annotations. Editing either also changes
all existing annotations of the chosen type belonging to the single selected
region, including hidden annotations. Other types and owners retain their values.
No appearance changes are applied to existing annotations with zero or multiple
regions selected. Changing the type alone does not apply colour or scale.
Scale is a uniform size multiplier, with 1.0 representing the native mesh/text
size, or the FITS beam size. Users can still transform objects manually.

The text entry affects new annotations only. Existing text is edited directly in
Blender. The packed font from Stage 11 applies to new and existing labels.
Meshes have emission materials, so their colours do not require scene lighting.
Open shapes are tubes with finite thickness, while filled symbols are extruded.

Hide activates on selected annotation objects, hiding them in both the viewport
and renders. Deactivating it requires a single selected region and reveals every
annotation of that region, regardless of type. The pressed state follows the
selected region's hidden annotations when switching regions. Delete removes
selected annotation objects. Hide activation and Delete can work with just the
annotations selected. They do not infer a region to edit appearance or add objects.

FRELLED region deletion removes associated annotations and unused generated
meshes/text and materials within the same operation. Native region deletion is
handled by the runtime timer, which removes annotations whose owner is absent.
Native and FRELLED deletion both restored annotations in the GUI Undo checks.

## Beam dimensions

Beam metadata comes from the Analysis FITS header, including accepted header
edits through the existing `coordinates.Source` reader. Positive finite BMAJ and
BMIN are full angular diameters in degrees. A missing or unusable axis falls back
to the available axis, producing a circular sky beam. Missing or unusable BPA
defaults to zero. If neither size is available, creation fails before any object,
mesh or material is allocated. Unusable celestial WCS also produces an error.
No arbitrary default beam size is substituted.

BPA is interpreted north through east in the header's celestial frame. A local
two-dimensional sky Jacobian at the cursor converts angular vectors to spatial
pixels, accounting for unequal, reversed and rotated pixel axes. The ellipse's
open centreline represents the requested diameters and angle. Beam line uses the
full major-axis vector, falling back to BMIN if BMAJ is unavailable. Its tube
thickness depends on this vector, independently of the minor-axis size.

This is a local linear beam representation, not a curved footprint across a
wide field. A circular sky beam can appear elliptical when pixel scales differ.
Changing the header or moving a beam does not regenerate its geometry. Add a new
beam to use the header and local WCS at a different cursor position. Native
Scale 1.0 retains the header dimensions. No per-channel BEAMS table is consulted.

## Implementation and validation

`viewer/region_annotations.py` owns settings, mesh construction, beam conversion,
appearance, operators, panel and cleanup. Registration is in `viewer/__init__.py`.
`regions.remove` calls owner cleanup, and `runtime.tick` handles native deletion
and preserves mouse selectability. `panel_help.py` routes the placeholder page.
Existing project storage and Stage 11 display-file formats are unchanged.

Blender 5.2.1 checks ran with an asserted isolated configuration and preference
autosaving disabled. Disposable fixtures, synthetic FITS files and saved projects
were created through `viewer.work_paths` under a task-owned working directory.
Supplied FITS data, normal preferences and the maintained template were not saved.

- `tools/check_stage12_annotations.py`: **43 assertions passed**, covering
  all eight types, geometry thickness, cursor placement, preserved selection,
  numerical beam vectors and centreline diameters, unequal/reversed/rotated WCS,
  missing sizes/angle, rejected WCS, type and owner isolation, text independence,
  region switching with hidden annotations, Hide/reveal/Delete, packed fonts,
  rename, save/reopen, owner cleanup and unregister/register.
- `tools/review_stage12_annotations.py`: **8 GUI assertions passed**, covering
  panel placement, actual viewport picking of mesh and text, native deletion
  cleanup, native Undo/Redo and FRELLED region deletion Undo. Screenshots of Text
  and Beam layouts and the restored scene were inspected.
- `tools/check_stage11_figures.py`: **33 regression assertions passed** using
  supplied M33, including packed fonts, display files and saved project reopening.
- Eevee rendered all annotation types. The final render and panel screenshots
  were inspected. Box thickness was increased after an initial small render
  sampled away its thin outline. A first Redo test lacked the explicit undo
  snapshot needed after scripted deletion. Corrected GUI tests passed without
  changing the deletion implementation.

Retained [checks and screenshots](../../docs/figures-stage12/):
[integration results](../../docs/figures-stage12/checks.json),
[GUI results](../../docs/figures-stage12/gui-checks.json),
[Stage 11 regression](../../docs/figures-stage12/stage11-regression.json),
[Text panel](../../docs/figures-stage12/panel-text.png),
[Beam panel](../../docs/figures-stage12/panel-beam.png) and
[rendered types](../../docs/figures-stage12/annotation-types.png).

These checks do not establish all wide-field/distorted-WCS cases, complex native
text edits or every viewport orientation. Rhys accepted Stage 12 on 19 October
2026. The final Add emphasis was visually checked in the isolated Blender panel:
[final button](../../docs/figures-stage12/add-emphasis.png).
