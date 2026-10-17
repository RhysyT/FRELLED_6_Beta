# 2D viewing — 2026-09-10

The approved same-scene, shared-image design is implemented in the external viewer source. Restart Blender with the existing launcher to load it. The empty development blend, exporter, PNG format, worker policy and user preferences were not changed by this stage.

## Using the modes

Select **2D** or **3D** in Main data controls before loading, or switch after loading. A switch reuses the current dataset's PNGs and Blender image datablocks. Export settings still take effect only on **Load data**.

2D displays one opaque plane from the projection selected by the viewing direction. Scrub or play the timeline to change the slice. Image and plane position update together before frame evaluation. Opposite viewing sides show the same physical slice from opposite sides, without reversing its channel number. Existing orbit behaviour and projection hysteresis remain in use.

| Projection | Timeline range | M33 first-use frame | Position axis |
| --- | --- | --- | --- |
| XY | 1…Nz | 40 of 80 | Z |
| XZ | 1…Ny | 135 of 270 | Y |
| ZY | 1…Nx | 150 of 300 | X |

Frame 1 selects PNG index 0. With N slices the perpendicular coordinate is `0.01 × (frame − 1 − (N − 1)/2)`, matching the existing 3D voxel centres. First use selects the lower middle slice for even dimensions. Every projection subsequently remembers its own frame. A one-slice axis uses frame 1 at coordinate zero.

2D owns the scene's start/end bounds, disables preview range and clamps out-of-range frame input. The timeline can still be panned and zoomed normally. A projection change during playback continues within the new axis's range, starting from its remembered frame. A mode switch pauses playback. Returning to 3D restores its prior frame, timeline/preview bounds and range-lock setting.

Each mode keeps its own colour scheme, tint, brightness, contrast and live data range. Transparency settings are retained separately too, but **Opacity**, **Clip alpha** and **Affect transparency** are disabled and have no effect in 2D. A newly prepared mode copies the current mode's appearance on first successful use. Later switches restore its own settings. Successful loading of another cube preserves these separate appearances and resets both live ranges to the new export bounds; per-axis frame memories reset to their middle slices.

## Construction and persistence

`viewer/modes.py` owns switching, appearance snapshots, frame memories, timeline restoration and persistent handlers. `geometry.py` constructs the planes/stacks and supplies the shared image lookup. `jobs.py` builds the selected initial mode; `runtime.py` connects orbit polling to the slice controller; `ui.py` supplies the buttons and mode-sensitive controls. Registration remains in `__init__.py`.

Modes are prepared on demand. Loading in 2D exports the complete three-projection image set, then constructs three single-quad objects and initially loads only three scalar images. Visiting more slices retains their image datablocks, including across saves. First switching to 3D constructs its three stacks and loads any remaining images, with progress and cancellation. After both modes are prepared there are six objects, six projection collections and two appearance groups. M33 still has **650 unique scalar image datablocks**, not two copies of 650. Palette lookup images are additional small shared resources.

The selected mode and projection determine collection visibility. The unused mode remains prepared but hidden. Switching prepared modes does not regenerate images or geometry. The frame handler swaps the image node's datablock directly, without native image-sequence offsets or duplicate sequence datablocks. External PNGs must remain available just as for 3D.

Construction records newly created resources so cancellation/failure removes only the staged mode, retaining shared resources used by the current view. Saving during mode preparation cancels that preparation before writing, preventing an incomplete mode from being saved as ready. Older viewers' untagged collections/materials are treated as 3D. Completed modes, appearances and frame memories survive save/reopen. Loading another file and unregistering clear handlers' transient state and cached references.

During 2D rendering the interface is locked and orbit polling cannot change projection. Frame handlers still update the texture and position for animation rendering. Returning to 3D restores the previous interface-lock setting. If a requested slice cannot load, the plane is hidden and the status identifies the failure; a subsequent successful slice update restores it.

## Checks actually run

All checks used **M33**, including a one-pixel fixture derived from its exported data. **No NGC2903 runs or FPS benchmarks** were performed.

- `tools/check_two_d.py`: 2D-first construction; first/middle/last and out-of-range frames on all axes; physical positions, visibility and frame memory; cancelled/failed preparation rollback; saving during preparation; lazy 3D construction; 650 unique images and unchanged PNG modification times; independent appearances/ranges; timeline restoration; 2D-only and both-mode save/reopen; replacement data and old 3D viewer migration. Passed.
- `tools/check_two_d_render.py`: actual Eevee first/middle/last renders in all projections, compared to the scalar PNGs and palette lookup. Maximum linear RGB error below **0.000489**; all plane pixels had alpha exactly 1, even with opacity 0.001 and clip alpha 1. Native animation rendering of frames 1, 40 and 79 matched the PNGs. The 3D render before and after the round trip was pixel-for-pixel identical. Passed.
- `tools/check_two_d_gui.py`: trusted saved-2D startup, real timeline playback, changing to XZ while playing, mode operators and automatic playback pause. XY/XZ screenshots were inspected; controls, slice labels and timeline bounds agreed. Passed. This was functional UI automation, not a responsiveness or FPS measurement.
- `tools/check_two_d_edges.py`: missing-image hiding/recovery, frozen render projection, single-voxel bounds/position and repeated registration/unregistration cleanup. Passed.

Results, logs, screenshots and disposable blends are in `work/viewer-checks/two-d/`: `checks.json`, `renders/checks.json`, `gui.json` and `edge-checks.json`. `M33-2D-viewer.blend` is a populated example with normal trusted startup. Initial viewer source is preserved in `baseline/`.

Two test assumptions were corrected: the initial render camera had a 180-degree roll, and the 2D-only save test compared raw paths despite Blender's relative-path remapping. Explicit camera orientation and resolved-path comparisons passed; these were test corrections, not data flips or exporter changes.

## Remaining limits

Invalid and below-export values share encoded zero, which 2D displays at the palette minimum. Live changes cannot recover clipped data, can expose 16-bit quantisation over narrow ranges, and retain the original logarithmic offset. See [colour/image reuse](COLOUR_IMAGE_REUSE.md).

First visits may load/decode another image; first switching from a 2D-only load to 3D incurs preparation. Larger-cube interaction remains for Rhys to assess. There are no new axes/WCS overlays, maps, regions, maximum-intensity projection or independent multiple-viewport controllers. The largest 3D viewport continues to select the scene projection. Existing native close-save routing and portable-cache limitations remain in [basic viewer usage](BASIC_VIEWER.md).
