# Stage 28 — component visibility and selection

Implemented on 6 November 2026. Rhys accepted the functionality and cosmetic
refinements. His completed help entry has been reviewed against the implementation.
No push is authorised.

## Panel and scope

“Visibility and selection” follows “Blender controls” in “FITS Management”.
FITS images and main axes have direct “Visible” and “Selectable” checkboxes.
“Individual components” has an “Open controls...” button spanning the two checkbox
columns. It opens an immediate pop-up with eight groups:

| Group | Included components |
| --- | --- |
| FITS images | All generated FITS projection/mode objects |
| Main axes | Main cube axes, ticks and labels |
| Regions | Region meshes, including WholeCube |
| Generated maps | All region mapping products, region axes, colour bars, survey maps and regional vector maps |
| Region annotations | Region annotation objects |
| Cameras | Every camera in the scene, including native cameras |
| Catalogue markers | Catalogue markers and labels, including combined meshes |
| Particles | Native particle objects and GPU particle/vector displays |

Eight useful groups exceed the requested approximate six-row threshold, so the
full list is in a pop-up. The two explicit controls remain in the panel as requested.
The usual heading helper places the same question-mark button at the right of
the first content row. It opens Rhys's reviewed `management-components.md`.

The two centring buttons share one row. FITS is capitalised in both FITS checkbox
tooltips, and the individual-object tooltips refer to its “component type”.

The visibility controls affect the viewport and rendered outputs. Group visibility
is a master permission: restoring a group preserves its individual display choices,
slice/projection rules, orphan handling and unused-label suppression. It does not
reveal every locally hidden map or camera. The FITS visibility checkbox proxies
“Show FITS”, and main-axis visibility proxies Analysis “Hide”. Both remain in sync
with their original controls. Hiding maps restores main-axis labels normally
replaced by colour bars.

Group selection applies a mouse-selection choice to all objects in that group,
including future objects. A fresh viewer retains the existing selection defaults
until a group is explicitly changed. With no saved group choice, the checkbox is
checked only when all existing group members are selectable. Mixed selection is
therefore initially unchecked. A new group selection choice clears earlier
individual selection overrides for that group. GPU particle displays have no
native selectable object, which the particle-selection tooltip explains.

“Object” accepts/searches for an exact, case-sensitive name in the current scene.
Its controls also work for unrelated user objects. Individual visibility explicitly
overrides the object's local visibility choice, while the component master still
applies. Individual selection cannot bypass a locked component. Renaming an object
invalidates the typed name without changing its component ownership.

“Centre view on object” frames its evaluated world bounds, preserving viewing
direction and selection, including for hidden objects. It leaves camera view for
a perspective inspection. Hidden geometry is briefly enabled for evaluation and
restored. This is necessary because disabled objects can have stale transforms.
Objects excluded from the active view layer give a warning to enable their
collection first. “Centre view on cursor” uses Blender's native cursor-centring
operator. Neither action moves the object or cursor.

## Implementation

`viewer/component_controls.py` owns the panel, pop-up, properties and operators.
`component_visibility.py` classifies objects by ownership tags rather than names.
No collections are rearranged. Scene custom properties save group choices;
object properties save individual choices and temporary native visibility bases.
The scene's property group saves the typed object name. The existing
`frelled_components` multi-component FITS setting/operator remains separate.

Viewport gates use object `hide_viewport`, independent of the automatic
`hide_set` choices. Render visibility writers call a shared helper to retain
their current local choice while a master gate is active. Local viewport writers
honour explicit single-object choices. FITS projection updates, annotation
synchronisation and region-axis selection honour selection overrides. The
particle draw callback checks its master before drawing GPU particles/vectors.

Guarded dependency-graph, render-pre and load-post callbacks apply saved choices
to new or reopened objects. Existing defaults are not replaced by an all-group
startup policy. Registration/unregistration installs/removes the property group
and handlers. Standard Blender collection exclusions and visibility restrictions
can still prevent an object from being shown. Blender's object-level restriction
properties also remain shared for objects linked into several scenes.

## Checks actually run

- `tools/check_stage28_components.py`: **64 assertions passed** in Blender 5.2.1.
  Supplied `AGESM33_Smaller.fits`, sparse XY display, both duplicated visibility
  controls, ownership/renaming, every group, selection after projection/redraw,
  local map settings, newly created maps, arbitrary exact-name objects, save/reopen,
  hidden-object centring, excluded collection warning, GPU draw suppression,
  actual 64 × 64 Eevee images and repeat registration/cleanup.
- `tools/review_stage28_components.py`: **six native GUI check groups passed**.
  Inspected panel/pop-up/help screenshots, three off/on cycles each for region
  visibility and selection, hidden-object centring, cursor centring and normal help.
  The first click simulations missed the selection column until a hover pause
  was added between moving the simulated mouse and pressing. No application-code
  change was needed for that test timing issue.
- Seven maintained regressions passed: `regions`, `region_axes`,
  `stage12_annotations`, `stage13_region_figures`, `scientific_maps`,
  `particle_appearance` and `renzogram_legend`.
- Regression-inventory audit passed with both new scripts classified as explicit
  manual validation. They are not added to automatic scientific/GPU profiles.

The FITS export worker needed an approved run outside the restricted sandbox.
All disposable outputs used the isolated temporary `FRELLED-stage28` working
folder, project and image repository. GUI preferences used its asserted `config`
directory with preference autosaving disabled. The supplied FITS file and normal
preferences were not edited. The maintained save route was used for the fixture.

Retained evidence: [integration checks](checks.json), [GUI checks](gui-checks.json),
[regression results](regression-results.json), [panel](screenshots/panel.png),
[pop-up](screenshots/components-popup.png), [help](screenshots/placeholder-help.png),
[visible render](screenshots/regions-shown.png) and
[hidden render](screenshots/regions-hidden.png).

Cosmetic follow-up: the six native GUI check groups passed again, the revised
panel screenshot was inspected, and Blender's registered tooltip descriptions
were checked for the requested wording. See the
[revised panel](screenshots/panel-refinements.png) and
[follow-up GUI log](cosmetics-gui.log). The functional/scientific suite was not
repeated for these wording and layout changes.

Help review: the completed entry agrees with the controls. A targeted Blender
check hid an unrelated native cube with all three object visibility flags, then
confirmed that “Object” → “Visible” clears its viewport and render hiding. The
help loader read all five body paragraphs. The integration check now expects a
completed help entry instead of `PLACEHOLDER`. No application behaviour changed.

The full suite, a complete exported animation, large scenes, multiple linked
scenes, and every individual mapping-product generation path were not rerun.
The new integration checks exercise the shared gates and relevant existing
regressions cover the affected baseline behaviour. The assigned Stage 28 scope
is complete. Await Rhys's next instruction.
