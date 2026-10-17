# Display refinements and live-control responsiveness

Implemented 2026-09-11 in the external `viewer/` source. Restart through `Open_FRELLED_v6.0.0_dev.cmd`. The master blend and supplied data were not edited. This report supersedes the panel layout, companion-export option and shader implementation described in [Advanced file options](ADVANCED_FILE_OPTIONS.md).

## Behaviour

- Main data controls retains brief loading/completion/failure status. Instructional messages and output-folder fields have been removed. Source, export/import progress, worker output, skipped projections and PNG validation errors go to Blender's system console. Repeated identical diagnostics are suppressed, but different errors with the same brief status are printed.
- The Windows launcher uses Blender's native `--start-console`, alongside the existing trusted-project startup flag. No user preference changes are required.
- Display controls has the palette, tint, Clip Alpha and overall opacity; Independent colours; a single row of four range sliders under Opacity/Colour Min/Max labels; Log opacity, Log colours and Show FITS on one row; and native viewport Shading. Colour controls remain visible but disabled while linked. In 2D, linked range/log still govern colour; independent opacity-only controls are disabled.
- Brightness, contrast and Affect transparency are in the new, initially collapsed Advanced display controls panel. They retain their existing behaviour and mode snapshots.
- Show FITS defaults on, affects only the loaded FITS collections in viewport and render, and remains in effect through orbiting, playback, mode switches, importing and save/reopen. It is a global visibility choice, independent of the separate mode appearances.
- Advanced import options contains the requested optimisation label, independent Export/Import projection toggles and Sparse factor. It remains initially open during development. Coloured-PNG output and its worker path have been removed; scalar export-only remains available. Previously generated files are preserved.
- Live Min greater than Max reverses that branch's range mapping. Linked controls reverse both colour and opacity; independent ranges reverse separately. The export range still requires Min less than Max. Equal live endpoints give zero normalized transfer, with the existing downstream brightness/contrast/alpha rules.

The original export-zero mask remains: invalid samples and values quantized/clipped to encoded zero are still transparent in 3D and use the palette minimum in 2D, including with reversed ranges. Inversion therefore operates on the recoverable stored values. Fixed export-derived logarithmic offsets, clipped export bounds and 16-bit scalar quantization are unchanged. Range tooltips retain the wider-export advice and now describe crossing Min/Max.

## Responsiveness implementation

`geometry.py` upgrades shared appearance groups to version 4. Each mode's group reads live numeric settings from one **4 × 1 RGBA float image**, implemented by `display_parameters.py`. Its 16 channels hold normalized range endpoints, opacity/clipping, brightness/contrast, tint and linking factors. It is a Non-Color, full-precision, channel-packed parameter image, not a new FITS encoding. Four nearest texture samples replace frequently changed shader defaults. Pixel changes update the shared texture without invalidating every slice material's graph. Log routing and palette changes still update the graph only when required.

`runtime.py` coalesces live edits on a 50 ms timer. It checks projection/orientation only when the dataset, mode, viewing quaternion or visibility changes. Actual view-side changes still perform necessary material sorting; stationary missing-image recovery remains active. Slider changes do not export images or rebuild meshes. Background checks apply immediately, and save/render handlers flush pending appearance edits. Parameter images are packed before saving, with separate images for each mode.

Unchanged node constants are compared in Blender's float32 precision before assignment (`shader_transfer.py`). Slider metadata is refreshed only when dataset/mode/bounds change. No GPU rendering defaults or saved user preferences were changed by this implementation.

Removing the companion dispatcher changed the exporter source hash without changing scalar output. `cache.py` explicitly recognizes the preceding version-2 scalar exporter, alongside the existing version-1 compatibility entry, so the user's existing scalar caches remain reusable. Source identity, coverage and PNG validation remain required.

## Completed validation

Evidence directory: [`work/viewer-checks/display-refinements/`](../work/viewer-checks/display-refinements/). Scripts are in `tools/check_refined_{sliders,render,parameter_extremes,lifecycle,gui}.py`; pre-edit source is preserved under the evidence directory's `baseline/`.

### Matched M33 redraw measurement

Blender 5.2.1, RTX 2060, 1250 × 950 window, verified existing M33 sampled cache: 135 scalar images total, 40 XY slices visible. Same fixed orientation and linked appearance in each comparison. Each phase made 14 synchronous update/redraw calls, discarding the first two. These are controlled redraw timings, not a natural mouse-drag or full-cube FPS benchmark.

| Median update plus redraw | Previous implementation | Guarded writes only | Final parameter texture |
| --- | ---: | ---: | ---: |
| Unchanged settings | 99.62 ms | 19.13 ms | 7.59 ms |
| Moving range, no orbit check | 99.00 ms | 85.36 ms | 5.83 ms |
| Moving range, runtime tick included | 115.72 ms | 86.45 ms | 6.72 ms |

The final moving-range CPU update alone was about 0.86 ms. GUI scheduling still adds up to the 50 ms polling interval, and results vary with cube, view and hardware. This check supports retaining live updates instead of applying only when the user releases a slider. No repeat of the settled FPS benchmark suite or NGC2903 loading benchmark was performed.

An initial comparison used an old saved blend with unavailable historical image paths and GPU errors; it is excluded (`excluded-old-paths-slider.json`). The reported comparison used `advanced/M33-advanced.blend` and asserted every scalar PNG existed. Final data: `baseline-slider.json`, `guarded-slider.json`, `current-slider.json`.

### Rendering and lifecycle

- **27 Eevee ramp renders passed** (`renders/checks.json`): neutral output was pixel-identical to the previous shader; seven cases covered reversed linear/log linked ranges, negative export bounds, stored/live transform conversions, independently reversed colour or opacity, mixed transforms and equal endpoints. Grey RGB/alpha errors against float64 quantized references were below 0.000489. Palette/tint changes left alpha exactly unchanged; opaque output checks passed. Four additional renders checked negative/positive brightness at contrast 4 with Affect transparency both on and off, including raw parameter alpha channels outside 0–1 (`renders/parameter-extremes.json`).
- **Lifecycle checks passed** (`lifecycle.json`): import-only from the preceding scalar cache launched no worker; Show FITS affected viewport/render through mode and save/reopen changes while leaving an unrelated object alone; reversed per-mode values and packed parameter images survived reopen; live changes created no scalar or mesh resources; unchanged updates were no-ops.
- Cancelling staged construction removed its parameter image and retained all prior resources. Stationary 2D recovery after an injected missing image passed. Missing-cache and PNG diagnostics appeared in the console with brief panel status. Actual tiny FITS export-only produced scalar output and retained the active dataset/appearance, even with the retired saved coloured-export property set true. Worker output reached the console (`console-check.log`).
- **Visible GUI checks passed** (`gui.json`): native console visible in an independently launched window; sampled M33 import; coalesced reversed-range update; hidden-data orbit switching; 2D preparation and actual timeline playback. Panel screenshots were inspected. Min/Max headings were added because Blender omitted the inline labels at the tested sidebar width. Advanced display is collapsed in normal startup.
- The first console assertion used Blender as a child of a redirected shell and saw its inherited hidden console. Repeating with a separate process/window, matching the launcher's `start` behaviour, verified a visible console. This was a test-launch issue, not a launcher change beyond the native flag.
- Compile and Blender registration checks passed. GUI tests used a disposable blend and isolated user resources. The real master remains unchanged.

## User evidence and remaining uncertainty

Rhys confirms partial-projection loading, live colour ranges, live log, sparse sampling and shading work well. His NGC2903 loading time fell from **35 s with sparse factor 0 to 11 s with factor 1**; these are user measurements, not new benchmark results. He also reports no noticeable adverse default-GUI changes from the previous preference-autosave incident and considers that development installation disposable. Its earlier incident record is retained in the preceding report; current GUI tests used isolated preferences.

Natural mouse dragging on a dense NGC2903 viewer has not been measured after this change. The bounded M33 redraw and GUI checks cannot establish identical responsiveness for every cube, palette toggle or display mode. The next useful check is Rhys's normal use of the revised sliders. Stretching, opacity compensation, full-range storage and later visualization features remain deferred.
