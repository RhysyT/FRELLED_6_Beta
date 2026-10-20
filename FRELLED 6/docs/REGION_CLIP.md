# Ordinary-view region clipping

Implemented 20 October 2026. Awaiting Rhys's review.

Display controls now places **Show FITS** (previously Display FITS file) beside
**Region clip**. Region clip defaults off and retains the requested tooltip:
"Clip the visibility to show only the data inside the single active region."
The help files are left for Rhys to update.

## Behaviour

Outside camera view, Region clip uses the bounding box of the single selected
region, provided that region is also the active object. Selecting a different
single active region changes the box. Deselecting, selecting several regions,
or making a non-region object active removes the mask while leaving the checkbox
enabled. Ordinary orthographic and perspective Material Preview/Rendered views
use the same mask. Solid/Wireframe shading does not use the FITS materials.

The mask clips all three dimensions, including depth. It follows the evaluated
region geometry and transforms. Non-box regions use their bounding box, following
the accepted figure-clipping decision. Only displayed FITS materials are affected.
Axes, colour bars, annotations and generated maps retain their normal visibility.
Show FITS retains its previous visibility behaviour.

Camera views use their camera's Clip FITS setting and region. Region clip does
not override that setting. Leaving camera view resumes ordinary region clipping
if enabled and a suitable active region exists. Figure exports suspend the live
mask and use the export camera's settings. Thus an ordinary-view selection cannot
silently crop a saved figure to a different region.

The checkbox is saved on `Scene.frelled.region_clip`, independently of the camera
and 2D/3D appearance settings. Save-pre removes the transient shader mask. Runtime
recreates it after saving/reopening when appropriate. Existing Alt+B clipping
remains composable. The existing shared-material limitation applies: split views
cannot have independent clipping boxes, and the largest 3D area drives the mask.

## Implementation and checks

`viewer/ui.py` declares the checkbox, refresh callback and compact layout.
`viewer/figure_preview.py` selects the ordinary active region or camera owner,
reusing the existing shader, update, capture-suspension and save-cleanup paths.

`tools/check_region_clip.py` passed 15 integration assertions: disabled defaults,
single-region selection, edits, selection changes, orthographic/perspective target
selection, camera/ordinary state separation and project save/reopen.
`tools/review_region_clip.py` passed six native viewport/image comparisons:
orthographic and perspective clipping, annotation preservation, selection release,
and clipping/revealing a translucent slice beyond the region's depth. The fixture
uses an M33 slice through the maintained FITS material builder. Its loader timer
is suspended because this small material fixture has no complete cube manifest.
The final Display controls screenshot and clipped image were visually inspected.

The existing camera-preview integration check passed all 16 assertions in a fresh
temporary workspace. An initial run against the older test workspace reached its
save step but encountered a protected project-file collision. The retained fixture
was preserved and copied to the fresh workspace, where the check completed.

Evidence is retained in [docs/region-clip](../../docs/region-clip/). Outputs use
`viewer/work_paths.py` and an isolated Blender configuration with preference
autosaving disabled. No large-cube performance or independent split-view tests
were run.
