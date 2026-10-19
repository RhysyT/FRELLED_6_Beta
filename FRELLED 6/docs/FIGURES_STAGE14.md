# Stage 14 — figure cameras and image export

Implemented on 19 October 2026. Awaiting Rhys's visual acceptance.

## Controls and ownership

`viewer/figure_export.py` provides the **Save image** panel below Region/figure
management in FITS Figures. **Image edit** comes before **Clear camera**, with the
standard brighter green emphasis. Select one region and press Image edit to
create its orthographic camera and enter camera view. A region can have one
managed camera. Re-entering an existing camera preserves its position,
orientation, field of view, dimensions and format. Switching cameras restores
the corresponding output dimensions. The camera preview fits the available
viewport beside the sidebar when entering the camera or changing dimensions.

The association is an object reference, independent of region names. FRELLED
region deletion removes its camera and unused camera data. Native deletion hides
an orphan camera without discarding it, allowing Blender Undo to restore the
owner. Clear camera affects only that region. Camera deletion supports native
Undo/Redo. Selecting a revealed managed camera also allows access to its image
controls without keeping the region selected.

Cameras start hidden. Their initial centre is the region centre, looking along
world +Y (the usual front/XY figure orientation), at a distance equal to the
region's longest world dimension. The Reveal camera / Hide camera button exposes
the ordinary Blender object for expert editing. Camera object colour is yellow.
Modern Blender also uses its camera-wire theme colour and the Extras overlay, so
the module temporarily enables those when revealing a camera. Previous Extras
states are restored when all managed cameras are hidden. The session camera
theme is restored on unregister. No normal preference file is saved.

## Framing and axes

FOV is the extent of the longer image side in Blender units, matching Blender's
orthographic scale with automatic sensor fit. Zero fits the region bounds around
the existing camera centre. Positive values give explicit framing. X/px and Y/px
specify the saved dimensions and update the active camera preview aspect ratio.
Each camera stores these settings independently. Scene settings provide defaults
before a camera exists.

Auto measures the selected region and its visible region axes and colour bars
(scientific maps, renzograms and isosurfaces). It uses transformed object bounds,
recentres the frame to include asymmetric labels/bars, and adds 4% overall
padding. Hidden/suppressed objects, annotations, maps and unrelated regions do
not enlarge that footprint. Annotations remain visible inside the chosen frame.
Auto is an explicit action, not a continuously running framing constraint.
Regenerate/resize axes or change the font, then use Auto again if needed.

Axes label size, Axes label gap and Numbers at bottom and left only are scene
settings for **all region axes**, including subsequently generated axes. Size
scales titles such as RA [J2000] relative to the existing size. Gap scales the
existing measured separation from numerical labels. Defaults preserve the
previous appearance. Numerical label sizes retain their Region mapping control.
Bottom/left restricts numerical labels while retaining tick marks around the
frame. Main cube axes and colour-bar typography retain their existing settings.
The shared axes renderer has optional parameters, with unchanged defaults for
the main axes.

Camera near/far clipping is maintained internally from the camera-to-region
distance, region bounds and orthographic FOV. It is refreshed during normal
runtime and before export. There is no clipping control in this panel.

## Image output

Save image opens Blender's native file browser with a format selector. PNG and
JPEG are native outputs. EPS / PostScript contains RGB raster pixels written
through the already installed Pillow library. The extension follows the format
(`.png`, `.jpg`, `.eps`). The default folder is the project's Figures folder,
with a filename based on the region. Without a project folder the browser starts
beside the saved blend, or in the home folder for an unsaved viewer. File-browser
overwrite confirmation remains native.

The implementation uses `bpy.ops.render.opengl`, the viewport-image operation,
in Material Preview mode at the exact requested pixel dimensions, 100% scale
and square pixels. It does not invoke the full scene render operator. Selection
outlines, cursor, viewport text, camera wires, grid overlays and gizmos are
excluded from the image. Scientific axes and annotations are ordinary scene
geometry and remain present. Export uses at least 64 Eevee samples automatically
for smooth edges, restoring both viewport and render sample counts afterwards.
Existing larger sample counts are respected. No OSA control is needed.

This is a fresh viewport capture, rather than a screen grab. Its dimensions do
not depend on window size. It captures all currently visible scene components.
Use Focus on selected first to isolate a region. Display state, selection,
render/output settings, camera references and overlays are restored on return,
including on an export exception. PNG/JPEG are RGB against the figure background.
There is no transparent-background or vector-export option in this stage.
The help route is a PLACEHOLDER for Rhys to fill in.

The relevant Blender interfaces are documented in the official
[Render Operators API](https://docs.blender.org/api/main/bpy.ops.render.html)
and [viewport-image manual](https://docs.blender.org/manual/en/5.1/editors/3dview/viewport_render.html).
Actual behaviour here was checked in the installed Blender 5.2.1.

## Verification

`tools/check_stage14_figure_export.py` builds real M33 region axes and a flux map
with a colour bar. It checks initial camera position/visibility, retained
selection and settings, zero framing, independent title sizing and gap,
bottom/left numbers, square/landscape/portrait Auto framing against Blender's
camera projection, annotation exclusion, distance-aware clipping, yellow wires,
region/camera deletion, project save/reopen and registration/unregistration.

`tools/review_stage14_figure_export.py` runs visible Blender with an asserted
isolated configuration and preference autosaving disabled. It checks camera
preview dimensions and sidebar clearance, actual PNG/JPEG/EPS files, smooth
annotation edges, temporary-state restoration, white Print background, camera
visibility, deletion Undo/Redo and a save confirmed through the native browser.
It also captures the enlarged/separated axes titles with bottom/left numbers.

All 18 integration and 21 GUI assertions passed. Stage 11, 12 and 13 regression
checks passed 33, 43 and 33 assertions respectively. The GUI log includes an
intentional failed write to a file used as a directory, verifying state recovery.
The enlarged titles, wider gap, bottom/left labels, saved images, yellow camera,
panel and native file browser were visually inspected.

Selected evidence is retained in [docs/figures-stage14](../../docs/figures-stage14/).
Outputs use `viewer/work_paths.py` with a temporary FRELLED_WORK_DIR outside the
installation. Existing Stage 11, 12 and 13 background checks were rerun. No
network, full scientific/performance or animation suite was run. EPS was inspected
for its header, raster operator and dimensions. An external PostScript viewer
was not exercised. Very large output dimensions and complex 3D cube captures
were not benchmarked. Camera roll, shift, parenting and custom sensor fit remain
native expert edits outside this panel's tested default-camera workflow.
