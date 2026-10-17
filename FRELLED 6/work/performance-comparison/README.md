# NGC2903 viewer comparison — 2026-09-07

Rhys reported that the new viewer felt slower/stutterier than `feasibility/ngc2903_imports/edit_mesh/NGC2903.blend`. The measurements reproduce a periodic regression and support a small fix: avoid writing collection visibility and the projection property when their values have not changed. No shaders, textures, opacity semantics, geometry, ordering rules or polling interval were changed.

## Results

These are warmed synchronous viewport redraw rates with the runtime projection update exercised every 150 ms. The prototype column is the contemporaneous control from the **after** run at the same opacity. Before/after viewer figures come from their respective runs. Both viewing sides and both trials are pooled; raw per-frame data are retained.

| Opacity | Projection | Prototype FPS | Viewer before FPS | Viewer after FPS | Viewer before p95 frame ms | Viewer after p95 frame ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1.0 | XY | 142.5 | 135.5 | 143.3 | 11.8 | 7.5 |
| 1.0 | XZ | 78.2 | 62.8 | 79.9 | 44.4 | 13.6 |
| 1.0 | ZY | 95.9 | 79.6 | 95.2 | 34.1 | 11.6 |
| 0.1 | XY | 144.1 | 137.2 | 141.1 | 11.2 | 7.7 |
| 0.1 | XZ | 79.2 | 64.7 | 79.6 | 43.5 | 13.9 |
| 0.1 | ZY | 97.2 | 84.1 | 95.3 | 33.2 | 12.0 |

Lower frame times are better; p95 captures recurring slow frames rather than just the average rate. In XZ, the fix improves the measured viewer rate by about 27% at opacity 1 and 23% at opacity 0.1, and reduces the p95 frame time by about two thirds. The corrected viewer is close to the prototype; differences of a few percent in these short tests do not establish a meaningful speed advantage for either.

The **quiet** measurements (projection polling omitted, otherwise matching) already showed similar ordinary rendering rates before the fix. The large slow frames appeared with repeated runtime updates. The original prototype guarded unchanged assignments; the new viewer did not. Avoiding those writes removed the measured periodic stalls, consistent with avoiding unnecessary Blender scene/dependency-graph updates. This was not traced to the new material nodes or opacity choice.

Warmed actual side/order changes still cost a median roughly **47 ms** including update and first swapped redraw for both implementations, at both opacities. This measure excludes waiting for the next 150 ms poll; occasional projection-crossing pauses are separate from the fixed repeated-update regression.

## Method and limits

- Project-local Blender 5.2.1 LTS, RTX 2060; Rhys confirmed mains power. No other Blender process was running when the comparison began.
- Actual GUI viewport, 1100×850, maximised viewport area with panels hidden in both cases, identical orthographic centre/distance (19.285), orbit angles and 32 Eevee samples. Standard view transform, Non-Color nearest-sampled 16-bit slices, white base colour and no clipping.
- Both implementations tested at **1.0** (the old prototype's original opacity) and **0.1** (new viewer default). The prototype's alpha factor was adjusted only in the measurement process, never saved to the prototype.
- Two alternating-order trials: prototype/viewer/viewer/prototype. Six viewing directions; ten warm-up frames followed by sixty measured frames per direction and mode. Each frame changes the orbit and calls `wm.redraw_timer(DRAW_WIN_SWAP)` once. Polling mode explicitly calls the corresponding runtime update every >=150 ms; quiet mode isolates redraw cost.
- No automatic runtime timers run concurrently with those timed calls. The new runtime call includes its usual redraw request; the prototype call uses its existing conditional visibility/order update. This isolates the relevant update behaviour, not the two different timer dispatch mechanisms.
- Rates include Python, whole-window redraw and swap overhead and can be capped by display/vsync. They are **not** direct natural mouse-event FPS. The hidden control panels exclude UI drawing cost. Cold first draws and warmed side changes are recorded separately, not folded into steady FPS. No FITS export/load-speed or large-cube feasibility benchmark was repeated.
- The first prototype trial at opacity 1 changed viewport size during measurement. Its **entire trial** is excluded from the aggregate, leaving one full valid prototype trial in that initial file; all other comparison files have two valid trials per case at 1100×850. The after-run controls and opacity-0.1 before-run repeat the finding without that issue.
- Original prototypes were opened without automatic startup scripts and were never saved. `viewer-ngc.blend` is a separate measurement copy using the already exported NGC2903 PNGs.

## Evidence and code

- [Aggregate results](summary.json), including excluded-trial reason and side-change medians.
- [Opacity 1 before](opacity-1.json), [opacity 0.1 before](opacity-01-before.json), [opacity 1 after](opacity-1-after.json), [opacity 0.1 after](opacity-01-after.json). Each contains raw frame times, polling flags, direction/mode, first draw, viewport dimensions and GPU-memory snapshots. Corresponding `.log` files are retained for the latter three runs; the first run used streamed terminal output. Its protocol sentence originally says opacity .1; the explicit `opacity: 1.0` field and executed command/settings are correct.
- `before/geometry.py` and `before/runtime.py` preserve the pre-fix source.
- `../../tools/prepare_viewer_benchmark.py`, `../../tools/compare_viewer_performance.py` and `../../tools/summarize_performance.py` construct the measurement copy, run and aggregate the tests. The current harness imports the current viewer source; reproducing a before run requires its archived source in an isolated copy.
- Fixed function: `../../viewer/geometry.py::apply_projection`. Its collection visibility setters and scene projection setter now run only on change. Three meshes, material-slot reversal and alpha/clipping behaviour are retained.

After the fix and relocation, `check_viewer_blender.py` passed the six-direction/order, appearance-property, cleanup/rollback, external worker and cancellation checks; `check_viewer_reopen.py` passed on the relocated M33 blend and all 650 cached images. A fresh process also opened the relocated initial blend, imported the relocated source through its startup text and confirmed zero scene objects. Rhys's post-fix feel/navigation check is the next useful validation.
