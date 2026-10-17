# Phase 2 UX refinements — 17 October 2026

## Changes

Empty viewers use Material Preview ("Full data") before any data is loaded.
`runtime.configure_view()` applies this to empty scenes, and the maintained
`FRELLED_v6.0.0_dev.blend` stores it. Existing data viewers retain their saved
shading choice. The previous template is preserved in
`work/phase2-ux/template-before.blend`, with the existing `.blend1` untouched.

Analysis → Files puts "Project folder" and "Define folder" on one row. The
button opens the existing setup dialog, offering "Choose / create folder" and
"Use FITS file location". A defined path is wrapped as ordinary text. The unset
message, separate FITS-location button, disabled directory widget and its folder
buttons have been removed. The disabled widget's "Accept" control had no usable
action in the panel. Error/status messages remain available.

Coordinate configuration, Query external databases, FITS operations and Spectral
analysis have `DEFAULT_CLOSED`. The template's previously-expanded coordinate
panel was also collapsed and saved. Other saved viewers can retain their own
panel expansion states.

Isosurfaces use a separate settings RNA type with the existing properties and
aliases, giving `display` a native Transparent default, including reset-to-default.
Explicit saved Opaque choices remain valid. Other products retain their defaults.

The maintained launcher executes `viewer/launch_keymap.py` after loading the
viewer. It selects Blender's bundled `Blender_27x` preset and disables preference
autosaving first. Generated reopen launchers delegate to this maintained launcher.
This is a session choice and does not save normal user preferences.

Spectral analysis omits the initial "Select regions..." status, including that
exact string in older saved viewers. Actual job statuses still display. Its new
"Manual" button is immediately left of help and uses Blender's URL opener for
the [ATNF MIRIAD User Guide](https://www.atnf.csiro.au/computing/software/miriad/userguide/).
The header gives the link controls a bounded share of the row.

At this initial refinement, the object-type picker was unchanged: it showed the first twelve matching type
choices. "19 more matches. Narrow the search." means nineteen additional type
choices match the current search. These are not catalogue query results. Search
matches classification codes and labels, case-insensitively.
The subsequent object-type grid follow-up below supersedes that display limit.

Integrated and peak flux contours support descending multiplicative levels when
Minimum > Maximum, both endpoints are positive, and 0 < Factor < 1. Example:
8 → 4 → 2 → 1 with Factor 0.5. Zero/negative endpoints, a factor pointing away
from the endpoint, nonfinite factors and the existing 4,096-level limit remain
guarded. Actual and Normalised settings both work. The shared level generator
enables descending order only for contours. Isosurface and linear level rules
are unchanged. Colour fractions and colour-bar endpoints support the descending
order instead of collapsing every colour to the midpoint.

## Validation

`tools/check_phase2_ux.py` passed **53 assertions** in Blender 5.2.1. These cover
the defaults, retained choices, save/reopen, real generated transparent surface
materials, both contour products through their operators, expected descending
levels on a synthetic ramp, logarithmic colours/legends, Normalised conversion,
invalid inputs, the level budget, ascending/single-level compatibility, bundled
keymap activation and the empty saved master. Evidence:
`work/phase2-ux/checks.json` and `work/phase2-ux-check.log`.
The optional Blender thumbnail write was denied by the filesystem sandbox. The
blend save/reopen assertions passed.

Native GUI checks used an asserted isolated configuration directory. Screenshots
under `work/phase2-ux/gui/` were inspected for Files before/after setup, the setup
dialog, default panel closures and the normal-width Spectral analysis panel.
The FITS-location button in the manually-invoked setup dialog was clicked and
verified to set the folder without a pending operation. `gui/checks.json` also
records Material shading and the active Blender_27x keymap. Native source-check
scripts are `tools/review_phase2_ux.py` and `tools/update_phase2_template.py`.
The latter's `--review-only` mode never saves the template.

The manual URL was verified against the ATNF website. The browser was not opened
by the button during testing. Earlier complete project-folder resumption and
scientific validation suites were not rerun because their operation lifecycle
was unchanged. Reopen the viewer to import the external source changes.

## Object-type grid follow-up — 17 October 2026

`queries.FRELLED_OT_query_types.draw()` now displays all matching choices, reading
down columns: three columns for the 31 available NED types, two for the 20 SIMBAD
types and one for the nine Basic categories. The native dialog retains its
440-unit width. Both native type lists fit without a scrollbar or truncated
labels in the isolated 1500×1000 review window.

The twelve-choice cutoff and "more matches. Narrow the search." message are
removed. Search remains optional and its field now says "Search by name or code".
The selected-type summary retains its count, first five removal buttons and
"Clear all". Its additional-count message no longer tells users to search to
remove selections, since the complete type grids are available. Catalogue type
identifiers, selection storage and query behaviour are unchanged.

`tools/review_object_type_grid.py` uses an asserted isolated configuration and
records six focused native/API checks in `work/object-type-grid/checks.json`.
These exercise selection of the last NED and SIMBAD choices via their visible
buttons, selections retained across tabs, name filtering, unmatched searches,
all NED choices selected together and clearing selections. Screenshots in the
same folder show both complete grids, their selected states, filtered/empty
results and Basic categories. No scientific or network suite was rerun for this
layout change. Reopen Blender to import the external source.

## Timeline framing follow-up — 17 October 2026

The XY/XZ/ZY navigation operators now frame every visible Timeline associated
with the current scene after choosing a 2D viewing plane. The requested visible
interval is −0.1N to 1.1N, where N is the number of available slices in the actual
active projection. The playback bounds remain 1 to N. Sparse data use the number
of retained images, matching their existing frame numbering. Heightfield slice
locking frames the plane that remains active. Current/remembered slice selection
is handled by the existing navigation code before Timeline framing.

Implementation is `navigation.frame_slice_timeline()`, called only by the plane
buttons. It uses native View2D border zoom to request the padded interval. Pixel
coordinate rounding gives small sub-frame differences. Blender's native
"Frame Scene Range" was tried first but only added about 3% padding per side,
so it was replaced. This does not continually reset a manually panned Timeline.
The Ortho toggle, 3D navigation and scenes without prepared 2D slices are unchanged.
No timeline editor is required to be present.

`tools/check_timeline_views.py` passed **27 native assertions** in an asserted
isolated configuration. A 100-channel, 250-Dec, 64-RA fixture used only three
tiny images and three slice planes. No full image cube was generated. Measured
visible intervals were:

| Plane | Slices | Visible interval |
| --- | ---: | ---: |
| XY | 100 | −9.90 to 110.02 |
| XZ | 250 | −24.97 to 275.18 |
| ZY | 64 | −6.51 to 70.38 |

The checks also cover returning to a remembered slice, the Ortho toggle,
heightfield slice locking, a ten-image sparse timeline and preservation of the
3D timeline/frame bounds. XY/XZ/ZY screenshots were inspected. Evidence is in
`work/timeline-views/checks.json`, with the unsuccessful native-fit attempt
retained separately as `native-fit-ranges.json` and `native-fit-failure.txt`.
No saved user viewers or the empty template were modified for this change.

## Wire-region selection follow-up — 17 October 2026

`viewer/region_selection.py`, registered by the viewer package, adds a viewport
draw handler over selected wire regions. All evaluated mesh edges are highlighted,
using the current theme's selected orange at 2 UI pixels and active orange at
3 UI pixels. The standard theme makes the active region brighter. Widths scale
with the interface. Deselected regions retain their normal object wire colours.
Materials, meshes, saved colour settings and global theme thickness are untouched.
No duplicate scene objects are created. Camera rendering is unaffected.

The handler operates only in FRELLED scenes in Object mode, for visible selected
mesh regions in Wire display. Native Edit-mode and Solid-region selection stay
in place. It respects both overlay visibility and selection-outline visibility,
the current view layer/local view, transforms and evaluated modifiers. In-front
drawing follows the region's existing Wire setting. Alt+B planes clip line
segments, including crossing edges. Geometry changes, undo/redo and file loading
invalidate cached GPU batches; unregister removes handlers and batches.

Native alternatives were compared in `tools/probe_wire_selection.py`: increasing
theme outline width to 3 only thickened the silhouette; `show_wire` did not change
the result; theme-coloured wires highlighted all edges but made unselected regions
black; changing selected object colours left pale native selection wires. The
new overlay preserves the existing unselected appearance while making selection
explicit across the whole mesh.

`tools/check_wire_selection.py` passed **25 assertions** in an isolated native
Blender window. These cover ordinary viewport selection, selected/active filtering,
hidden regions, Wire/Solid, overlays, non-FRELLED scenes, Edit mode, transforms,
undo/redo, Alt+B, deselection, colour/topology preservation, save/reopen and handler
cleanup. Material Preview and Solid viewport screenshots were captured. The
highlight clips correctly in Alt+B; Blender's underlying native in-front wires
can remain visible outside that clip, as seen in the comparison screenshot.

`tools/review_wire_shapes.py` also checked and visually captured all six default
region primitives, a transformed Monkey with an evaluated subdivision modifier,
and deletion/cache cleanup. Its initial fixture used invalid region names; the
fixture was corrected to the required numbered names and rerun successfully.
Both final GUI logs contain no Python errors. Evidence, screenshots and the
disposable saved viewer are under `work/wire-selection/`, including `checks.json`
and `shape-checks.json`. No normal user preferences, existing viewers or input
FITS files were changed. Rhys accepted the result on 17 October, confirming that
it improves clarity, and will begin final phase 2 completion in a new conversation.
