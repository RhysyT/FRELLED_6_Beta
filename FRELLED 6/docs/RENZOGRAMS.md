# Renzograms — 22 September 2026

Contours accepted by Rhys, who reports nearly instantaneous generation compared with FRELLED 5. Spectral colour bars are implemented for interactive review. Select regions, choose **FITS Analysis → Region mapping → Renzogram**, set **Level**, then **Generate**. Keep the owners selected to adjust **Thickness**, **Colour scheme** and **Spectral colour range** live. Contours now display opaquely. Generation sets owners to wire display. Select, Delete and the Renzo visibility button are functional and scoped to selected owners.

## Scientific and display contract

- Like reference `MakeMap_Renzo.py`, extraction uses each region's world-aligned bounding box, including rotated/non-cuboid regions. This is not an arbitrary-shape mask. Active modifiers are rejected. Bounds are clipped to the Analysis FITS cube, so negative indices never wrap. Regenerate after source, bounds or level changes.
- Pixel centres follow the modern XY viewer: `(x+.5, channel*stretch, y+.5)`. Centres on region boundaries are included. At least two spatial pixels per direction and one channel are required. Spectral stretching changes plane positions, including through zero, without stretching contour thickness. Generation needs positive stretch to recover the region bounds.
- One actual threshold is used across all channels of each region. **Actual** uses FITS physical values. **Normalised** uses `minimum + Level*(maximum-minimum)` over finite data in the entire extracted region. This follows the accepted GUI definition and the requested single data level, superseding legacy per-channel fraction-of-maximum normalisation. Fractions outside 0–1 are rejected. NaN/Inf form holes, not zero padding. Constant/all-invalid/empty-crossing results report errors and retain previous maps.
- The footer identifies generated levels, finite ranges and FITS units per selected owner. Switching Actual/Normalised uses saved statistics for the active selected region (or the only selected region) to preserve the entered physical level. Without an unambiguous owner/statistics it retains the numeric entry. The footer describes the last generated result, not pending edits.
- Colours follow increasing channel coordinate, matching legacy behaviour rather than reversing colours when a spectral WCS axis decreases. **Global** spans 0 to the Analysis cube channel count. **Local** spans the original region spectral bounds. **Selected** spans all owners selected at generation. These ranges are retained with the generated maps, so changing the selection later does not silently redefine their colour scale. Single colour and all existing schemes are supported.
- One 3D poly curve per populated channel, with separate open/cyclic splines for disconnected contours. Emission materials use existing linear colour tables. Blender curve bevel depth supplies live thickness (the legacy thickness value was also a radius). No contour joins across gaps or channels. The internal 1,000,000-vertex budget is cumulative per region, counting the four bevel vertices per control point. Any failure discards all staged maps for that Generate operation and retains previous maps.
- Ownership uses object pointers, not names. Rename, save/reopen and live appearance are supported. Region setup deletion cleans resources. Native owner removal hides orphan maps and restoring the owner reveals them with their prior visibility.
- Each newly generated renzogram includes a spectral colour bar (see below). Generation is synchronous and does two bounded FITS section passes for each region. Large-cube generation time, many-region responsiveness and interactive undo/redo were not tested in this task.

## Main cube axes

`axes.commit` gives an initial collection the saved XY/front layout regardless of the current projection or camera direction. It does not move the viewport. Existing-axis generation and explicit Redraw retain the prior view-recalculation behaviour. Saved earlier axes retain their orientation until Redraw.

## Implementation and checks

Authoritative code: `viewer/renzogram_science.py`, `renzograms.py`, with controls in `mapping.py` and lifecycle integration in `regions.py`, `ui.py`, `analysis.py`, `runtime.py`. `axes.py` contains the initial-layout change. No exporter, development master, supplied FITS, reference source or normal preferences edits.

Evidence: `work/viewer-checks/renzograms/`.

- Initial implementation checks: `tools/check_renzograms.py` passed **72** analytic, M33, lifecycle, appearance and initial-axis checks before the later opaque-contour refinement. `tools/check_renzogram_ui.py` passed **15** background panel and lifecycle checks at that stage. Their transparency expectations describe the earlier implementation; the current controls and material upgrade are checked below.
- Reused **348 region axes**, **64 survey**, and **29 cube axes regression assertions** passed, with evidence redirected beneath the renzogram directory to preserve earlier results.
- Inspected `xy.png` and `oblique.png` Eevee renders of M33 at Level 0.2 and Thickness 0.4. They show closed/disconnected channel contours and spectral separation. The saved `renzograms.blend` is a disposable review fixture.

Test corrections: the Whole Cube fixture initially used an invalid name, corrected to `WholeCube_001`. The first render hid the region object but its visibility handler restored it, obscuring the maps. The final render hides the region collection. A fixed absolute interpolation tolerance was too strict near large M33 pixel gradients after Blender float32 coordinate storage. The final check bounds the interpolation error using local pixel gradients and coordinate precision. No scientific extraction change was needed for these test corrections.

The initial contour implementation was subsequently accepted by Rhys. The colour-bar follow-up and performance sanity check are described below.

## Spectral colour bars — follow-up on 22 September

Rhys confirmed **one bar per renzogram region**, replacing that region's right-hand declination labels. The bar is fixed vertically along Blender Z and faces the FRELLED XY/front view. Other viewing projections do not reorient it. It remains visible at zero spectral stretch.

`viewer/renzogram_legend.py` owns the saved bar, packed colour image, ticks and text. The bar spans the region's sky-Y extent and labels its spectral bounds. Its colours show the corresponding portion of Global/Local/Selected colour space, using the same saved ranges as the contours. Thus a Global bar for a subregion need not show the whole colour scheme. Single colour is supported.

Labels, minor/major tick choices, values, signs, precision and units come directly from the existing `coordinates.build_model` spectral edge. The new optional `axes_to_build` argument computes only spectral edges for legends, leaving ordinary axes unchanged. Frequency and native optical velocity were checked. Regenerate to change the source, geometry or coordinate conventions, just as for region axes. Existing saved renzograms acquire their bars on **Generate**.

The **Label size** slider under **Coordinates** updates every colour-bar label live. It does not reuse the region-axes Text size setting. While a bar is visible, `axes.draw_collection` suppresses its owner's right-hand region-axis labels and the right-hand main cube declination labels. Hiding or deleting the renzogram restores both. Bar/contour selection, visibility, deletion and transactional replacement share ownership. Packed colours and text survive save/reopen without a FITS read. Colour changes update the bar, whereas thickness-only changes avoid rewriting its image.

Validation: `tools/check_renzogram_legend.py`, **40 assertions** plus a recorded rounding-write count, in `work/viewer-checks/renzogram-legend/checks.json`. Checks cover identical spectral-axis models, numerical WCS tick values, unit titles, live text size, static orientation, zero stretch, label replacement/restoration, colour endpoints, single colour, transactional rollback, owner rename, packed save/reopen, re-registration and resource cleanup. Inspected the final M33 XY Eevee render `xy.png`. The single-colour image initially used a float64 buffer, rejected by Blender's image setter, and was corrected to float32 before the passing run. **72 contour regression checks** and **348 region-axis checks** also passed. No mouse-driven GUI or undo/redo test in this follow-up.

## 3D orbit performance sanity check

Rhys noticed a possible XZ/ZY slowdown in both M33 and NGC2903, **before generating renzograms**. That report remains unresolved at the GPU/frame-rate level. The test below checks CPU update work, not rendered frames or natural mouse responsiveness, and does not establish historical FPS parity.

`tools/check_orbit_update_cost.py` opens existing disposable cube copies without saving them and simulates 100 small within-projection orbit changes per XY/XZ/ZY. It calls the current runtime tick and updates the dependency graph. Both cubes were checked with no maps, then with main and Whole Cube region axes. No renzograms or survey images were present.

| Case | M33 median XY / XZ / ZY (ms) | NGC2903 median XY / XZ / ZY (ms) |
| --- | --- | --- |
| Cube only | 0.151 / 0.153 / 0.164 | 0.143 / 0.231 / 0.150 |
| Main and region axes | 0.297 / 0.245 / 0.245 | 0.239 / 0.239 / 0.255 |

All sampled steady orbits recorded **zero dependency-graph updates**. Map polling accounted for approximately 0.015–0.022 ms without axes and 0.061–0.080 ms with axes. Evidence: `orbit-cpu.json`, `orbit-cpu-axes.json`. These short CPU timings can vary with other processes. No cube rendering change was justified by these results. A matched actual-GUI frame-time comparison is still needed to confirm or reject the reported slowdown.

A separate contour bug was found and corrected: `renzograms.update` compared float64 computed depths with Blender float32 locations. At stretch 3.1 the M33 fixture would rewrite 31 contour positions every timer tick, despite no meaningful movement. Comparing at float32 storage precision removes those repeated updates. The passing idle test records no contour dependency-graph updates after the correction. **This cannot explain a slowdown before generating contours.**

## Right-hand label and opaque-contour correction

Rhys observed that the bar clashed with declination labels. The prior suppression covered generated region axes only. The main cube axes remained visible. `axes.draw_collection` now suppresses right-hand main cube declination labels whenever a renzogram bar is visible, as well as the corresponding right-hand region-axis labels when those axes exist. `renzogram_legend.refresh_axes` redraws both axis collections after renzogram Generate, Hide/Show or Delete. Other axes labels and the axis lines remain. This also works when there are no generated region axes.

The mapping panel no longer offers **Opaque/Transparent** or **Opacity** for renzograms, integrated-flux contours or peak-flux contours. Isosurface transparency remains available. New renzogram materials use direct emission. Saved renzogram materials with the former transparent mix are converted to opaque in place when the viewer updates them; curve geometry is retained. The former contour opacity setting may remain saved but is ignored.

`tools/check_renzogram_labels_light.py` passed **20 checks** using only a 4×10×10 synthetic FITS cube. It created no volumetric display import and ran no viewport render. The checks reproduce main and region right-hand labels, verify both sets disappear and return through the actual visibility operator, cover main axes without region axes, confirm old-material conversion, and inspect UI draw paths with previously Transparent settings. Contour toggles are absent while isosurface toggles and opacity remain. Evidence: `work/viewer-checks/renzogram-label-fix/checks.json`. Rhys asked to leave the earlier perceived orbit slowdown alone, so no further performance benchmark was run.
