# Stage 10b — hidden regions, saving and clipping, 13 October 2026

Rhys confirmed the preceding console, data-level refresh, Display peak, 2D cursor
and region-centre button behaviour, then requested this refinement set. The current
changes are implemented and checked, pending user review. No roadmap was edited.

Rhys subsequently confirmed all requested behaviour in this set. The remaining
axes, panel placement and slider adjustments are in [the final set](FINAL_STAGE10B.md).

## Console and named selection

"Exporting slices" now uses the same carriage-return console path as projection
imports. Worker relay updates the panel status through that path rather than
printing every count as a separate line. Cached-only export requests print a final
count with "cached images reused". Imports without requested exports print 0/0
with "no export requested". Axes-only loads print 0/0 with "axes only" while
retaining their normal panel status. Worker logs keep their original detailed lines.

"(Un)select" uses a temporary visibility override when a named region is hidden
from the current 2D slice. It unhides and selects the real Blender object, so
existing selection-dependent operations and Navigation buttons can use it.
The override is recorded against mode, projection and frame. A frame/projection
change or deselection removes it and restores normal slice visibility. Prefix
counter 0 retains bulk-selection behaviour, including hidden matching regions.
Selection is checked against the scene's own view layers. No pseudo-selection
layer or independent modal selection operator was added.

## Axes-only saving and modified images

`saving.loaded_source` now recognises the successfully drawn axes model when no
display dataset exists. File-menu and keyboard Save routing therefore remain
active for axes-only viewers, and "Save As" uses the source FITS stem. A separate
axes source identity records successful saves without requiring a display dataset
UUID. Existing protection of the main `FRELLED_v6.0.0_dev.blend` name remains.
For viewers containing display images, the display source still takes precedence.

"Save 1 modified image" is Blender's own modified-image dialog. FRELLED's small
live shader-control texture can be dirty when Blender checks for that dialog,
because the existing save handler packed it only later. The Save wrapper now
packs FRELLED-owned generated or already-packed images before opening the native
save operation. It handles packed images whose Blender source changed from
"GENERATED" to "FILE" too. Those stored image pixels survive save/reopen.
Unrelated modified images retain the native warning. No global save-image
preference is changed, and no file-backed external image is silently overwritten.

## Material-view clipping

The native Blender 5.2.1 `view3d.clip_border` poll explicitly reports "Clipping
works in Wireframe and Solid viewport shading only". This explains why Alt+B
does not work in FRELLED's Material display.

`view_clipping.py` registers a viewer-scoped Alt+B operator. It briefly uses Solid
to pass the native poll, starts Blender's own rectangle gesture, then immediately
restores the previous shading. Native Invoke clears an existing clipping volume.
Execute always constructs a new one, so the wrapper uses Invoke for clearing in
both entry paths. The normal native clipping-plane and selection state remain.

A shared shader group applies those world-space planes to FRELLED-tagged material
surfaces. Its 7 × 1 float texture carries the enabled flag and six plane equations.
Signed coefficients use non-colour, channel-packed EXR storage. World positions
outside any plane become transparent. This supports 2D/3D data geometry and the
owned map/axes materials, without changing mesh coordinates or scientific arrays.
New materials acquire the group while clipping is active. Material tracking handles
replacement and removal without repeated wrapper insertion. Unregister restores
the original surface links and removes the private groups and images.

Ordinary camera rendering temporarily disables the shader mask and restores it
after completion/cancellation. Alt+B is viewport clipping, not a change to camera
rendering. The periodic update follows the largest 3D viewport for each scene.
Independent clipping across several split viewports with shared materials is not
implemented. Untagged native materials are outside the shader adaptation.
First use can require native shader compilation. No large-cube performance claim
is made. Native clipping semantics are described in the
[Blender View Regions manual](https://docs.blender.org/manual/en/latest/editors/3dview/navigate/regions.html).

## Small checks and explanations

The pixel vector retains floating-point coordinates and three-digit precision,
with RNA step 100 giving an actual increment of 1 (Blender divides float steps by
100). Fractional positions are retained. Blender may omit trailing zero decimals
for exact integers with this step. No physical length unit was assigned to pixels.

The map units code was checked without alteration. In the supplied legacy M33,
`BUNIT` is literally `Data Value`. Peak map units are `Data Value`, integrated
flux units are `Data Value km/s`, and both moment maps use `km/s`. The colour-bar
title takes those units from the map metadata. A Jy/beam × km/s unit product was
also checked. No suggested 10c unit reinterpretation was implemented.

Region Import reads full 15-field BlenderMask/WCSMask records: name, shape,
coordinate space, centre and three full-width vectors. Header comments are
optional. It does not accept coordinates-only rows with an optional line width.
QuickCat is an export catalogue, not that region-mask format. No import formats
were added.

The screenshot's red-marked strip is Blender's standard Toolbar. An edge handle
or normal shortcut could have exposed it. FRELLED's T shortcut toggles the sidebar.
To hide the Toolbar through the native menus, reveal the viewport header using its
top-right chevron, then disable "View" > "Toolbar". No extra suppression was added.
See [Blender's region controls](https://docs.blender.org/manual/en/3.4/interface/window_system/regions.html)
for the header/Toolbar distinction.

## Validation and remaining limits

Evidence is under `work/stage10b/refinements-2026-10-13/`.

- [29 refinement checks](../work/stage10b/refinements-2026-10-13/checks.json) passed
  in Blender 5.2.1, after rebuilding the preceding 32-check tiny-cube fixture into
  a separate evidence folder. Covers named hidden selection, navigation, expiry,
  bulk selection, export overwrite/counts, cached/no-export paths, axes-only load
  and Save routing, unrelated-image warnings, packed-pixel save/reopen, fractional
  pixels, units and clipping registration cleanup.
- [20 GUI assertions](../work/stage10b/refinements-2026-10-13/gui-checks.json) passed
  in an asserted isolated config. A simulated native rectangle drag set the clip
  while Material shading stayed selected. Pixel comparisons confirm inside
  retention, outside removal and restoration. Actual 3D orthographic and
  perspective cube views passed the same checks. Camera render restoration,
  axes-only native Save As filename, absence of an internal-image popup and
  shader-resource cleanup passed.
- Inspected [2D crop](../work/stage10b/refinements-2026-10-13/cube-clipped.png),
  [3D orthographic crop](../work/stage10b/refinements-2026-10-13/3d-ortho-clipped.png),
  [3D perspective crop](../work/stage10b/refinements-2026-10-13/3d-perspective-clipped.png),
  restored views, the full camera render and the
  [native Save As window](../work/stage10b/refinements-2026-10-13/axes-save-as.png).
- Syntax parsing passed for nine affected viewer modules. Task-owned GUI processes
  exited. The final GUI stderr log is empty.

Test corrections are retained in the scripts/logs: the native clipping probe first
established the poll restriction. The first texture sampler used an unlinked
vector, which Blender replaced with generated coordinates; explicit constant UV
links fixed that. The first toggle-off test used native Execute rather than Invoke.
The packed save fixture needed a fake user because its test image was otherwise
unused. A script-disabled popup obscured early screenshots, so final GUI runs use
trusted startup for the known test blend. Projected sample coordinates were moved
after the first draw because view matrices update asynchronously.

Background blend saves again logged inability to write Blender's external thumbnail
cache. Their saves and checks passed. Automated GUI shutdown also reported seven
small unfreed Blender memory blocks (832 bytes). The explicit private shader-group
cleanup assertion passed. This shutdown accounting message was not investigated
beyond the requested scope. No supplied FITS data, old evidence blends, legacy
installation or user preferences were rewritten. All changes still need Rhys's
verification before this refinement set or Stage 10b is marked complete.
