# Stage 14 — figure cameras and image export

Initial functionality accepted by Rhys on 19 October 2026, followed by the compact
layout, export isolation, colour-bar typography and live camera clipping on
20 October. Stage 14 is accepted. Ordinary-view clipping is described separately.

[Stage 15](FIGURES_STAGE15.md) renames the panel to Figure setup and adds
perspective cameras and turntable recordings. This report retains Stage 14's
original behaviour and validation.

## Controls and ownership

`viewer/figure_export.py` provides the **Save image** panel below Region/figure
management in FITS Figures. **Image edit** comes before **Clear camera**, with the
standard brighter green emphasis. Select one region and press Image edit to
create its orthographic camera and enter camera view. A region can have one
managed camera. Re-entering an existing camera preserves its position,
orientation, field of view, dimensions and format. Switching cameras restores
the corresponding output dimensions. The camera preview fits the available
viewport beside the sidebar when entering the camera or changing dimensions.

Controls occupy four groups: Image edit / Clear camera / FOV / Auto, dimensions
and format, camera visibility / Side labels / Label size / Label gap, then Clip FITS
/ Hide others / Save image. Label size and Label gap captions sit above their fields
so their values remain readable at the maintained sidebar width.
Save image shares Image edit's brighter green emphasis.

The association is an object reference, independent of region names. FRELLED
region deletion removes its camera and unused camera data. Native deletion hides
an orphan camera without discarding it, allowing Blender Undo to restore the
owner. Clear camera affects only that region. Camera deletion supports native
Undo/Redo. Selecting a revealed managed camera also allows access to its image
controls without keeping the region selected.

Cameras start hidden. Their initial centre is the region centre, looking along
world +Y (the usual front/XY figure orientation), at a distance equal to the
region's longest world dimension. The Show camera / Hide camera button exposes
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

Label size and Label gap are scene settings for **all region axes and generated
colour bars**, including subsequently generated ones. Size scales titles such as
RA [J2000] and Integrated flux relative to their usual size, independently of
numbers. Gap scales the measured separation from numerical labels. Colour bars
use measured font bounds and the same half-tick-length default gap as region
axes. Font changes recalculate this spacing. Side labels restricts numerical
region labels to bottom/left while retaining tick marks around the frame.

Region mapping > Axes > Text size controls both region axes and colour-bar text
for selected regions. This works with a labelled colour bar even when that
region has no axes. The region stores its shared text size. Existing axes supply
the initial value when opening an older project, otherwise the current Text size
value is used. Map, renzogram and isosurface bars share this behaviour through
`viewer/legend_typography.py`. Main cube axes retain their existing controls.

Camera near/far clipping is maintained internally from the camera-to-region
distance, region bounds and orthographic FOV. It is refreshed during normal
runtime and before export. No camera near/far controls are exposed.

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
not depend on window size. Clip FITS and Hide others default on and are saved per
camera. Scene values supply defaults before creating a camera.

`viewer/figure_capture.py` temporarily adds a shader mask to visible FITS slice
materials, using the evaluated region's local bounding box transformed into
world space. This includes non-box regions by Rhys's explicit choice. The mask
clips in all three dimensions, including depth, for opaque and translucent FITS
materials. It does not clip maps, axes, colour bars or annotations. It intersects
any existing Alt+B clipping. One viewport capture is sufficient, with no composite.
Hidden FITS objects do not acquire temporary material nodes.

Hide others temporarily hides other regions and their associated components in
every view layer. It restores prior viewport/render visibility, selections and
active objects, including mixed visibility across view layers. Region visibility
reconciliation is suspended while applying/restoring these temporary states.
Hide others is an export-only restriction. Clip FITS also applies in camera view,
as described below. Disable either option to remove its restriction.

Display state, selection, render/output settings, camera references, overlays
and temporary material nodes are restored on return, including on an export
exception. The live preview mask is restored according to the current camera
view and Clip FITS setting. PNG/JPEG are RGB against the figure background.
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

## Refinement verification — 19 October 2026

`tools/check_stage14_refinements.py` passed 11 assertions: all three bar families
without region axes, independent title scaling, measured gap changes, font
replacement, selection-scoped text sizing, enabled defaults, multi-view-layer
isolation, exception restoration, unchanged material graphs and disabled options.
`tools/review_stage14_refinements.py` passed nine GPU/image assertions using an
M33 slice through the maintained FITS material builder. Comparisons verify the
box boundary, unchanged central pixels, an external annotation, other-region map
isolation/restoration, and a translucent FITS slice beyond the box's depth. The
diagnostic slice is red and the other region's map yellow for pixel comparisons.
Its normal loader timer is suspended because this small material fixture has no
loaded-cube manifest. It does not benchmark a complete 3D cube.

The original Stage 14 checks were rerun (18 integration and 21 GUI assertions),
as were Stage 11 and 13 checks (33 each). The final compact panel, enlarged titles,
isolated image and depth comparison were visually inspected. Retained refinement
screenshots, JSON results and logs are in
[refinements](../../docs/figures-stage14/refinements/). Large-cube export cost and
non-default camera orientations were not benchmarked.

## Live camera clipping — 20 October 2026

`viewer/figure_preview.py` uses the same full 3D bounding-box mask in a managed
camera's Material Preview or Rendered view. Moving, scaling, rotating or editing
the region updates its evaluated bounds. Camera FOV does not change the clipping
box. All six planes apply, including near/far depth boundaries. Non-box regions
continue to use their bounding box. Other scene products retain their visibility.

The normal runtime tick synchronises the preview to the largest 3D area. Switching
cameras uses the new camera's region and checkbox. Hiding
FITS, disabling Clip FITS or removing the owner clears the preview mask. Existing
Alt+B masks remain composable. This shares the existing material-based clipping
limitation: other panes/windows sharing these materials can reflect the same
mask. Independent clipping per split view is not implemented.

Leaving camera view clears camera clipping. The independent
[Region clip](REGION_CLIP.md) option in Display controls can instead apply the
same bounding-box mask to a single active region during ordinary viewing.

Export suspends the preview mask before applying the requested camera's capture
mask, then restores the actual live preview, including after failed image writes.
Save-pre removes preview resources so they cannot be baked into project materials.
The next runtime tick recreates the preview if camera view still requires it.
File loading and unregister also clear session resources. Stable previews reuse
their group and skip material-node scans until attachments change.
Preview box coefficients use a tiny float texture, allowing region transforms
to update clipping without rewriting shader constants. The parameter image is
removed with the transient group and excluded from saved projects.
Masks remain attached to previously visited projections while clipping stays
active, preserving cached materials for return visits. See the
[projection cache refinement](REGION_CLIP.md#projection-cache-refinement--20-october-2026).

`tools/check_stage14_camera_preview.py` passed 16 assertions covering mask reuse,
transforms, camera/visibility changes, Alt+B composition, capture suspension,
owner removal, project save/reopen and registration. The initial Stage 14 checks
were rerun (18 integration and 21 GUI assertions), along with the prior refinement integration checks
(11) and GPU/export checks (nine).

`tools/review_stage14_camera_preview.py` passed 12 native viewport/image checks:
FITS-only spatial and depth clipping, annotation visibility, pixel agreement with
saved images, restoration after successful/failed export, moving region bounds,
leaving/re-entering camera view, and disabling the checkbox. The compact panel
and clipped/unclipped images were visually inspected. This uses the existing M33
diagnostic material fixture with its loader timer suspended, not a complete cube
benchmark. Evidence is in
[camera-preview](../../docs/figures-stage14/camera-preview/).
