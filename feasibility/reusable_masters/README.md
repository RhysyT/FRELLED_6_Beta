# Reusable 8,000-plane masters — Blender 5.2.1

This experiment builds blank reusable masters and populates isolated copies with the supplied M33 and NGC2903 cubes. No 8k image cube or synthetic giant image data was created. All real slices are loaded: M33 has 650 slice images; NGC2903 has 2,139.

The geometry proposal works and is fast to construct. However, this implementation imports substantially more slowly than the earlier direct-construction files. The additional time is primarily in Blender image setup, packing and assignment while the 24,000 placeholder materials remain resident. This is evidence against adopting the full material bank as the default without further work; it is not evidence that copying and trimming meshes is slow.

## Inspection files

Open `Open_Viewer.cmd` in the chosen folder. Each launcher uses the local Blender, enables automatic execution explicitly, and preserves saved user preferences/keymap. Material Preview and selection outlines are enabled. F3 or the View menu provides **Cube Start Switching** and **Cube Stop Switching**.

| Dataset | Three viewing objects, dynamic slot reversal | Six viewing objects, pre-reversed pairs |
| --- | --- | --- |
| M33 | [Open](M33_three_dynamic/Open_Viewer.cmd), [blend](M33_three_dynamic/Viewer.blend) | [Open](M33_six_static/Open_Viewer.cmd), [blend](M33_six_static/Viewer.blend) |
| NGC2903 | [Open](NGC2903_three_dynamic/Open_Viewer.cmd), [blend](NGC2903_three_dynamic/Viewer.blend) | [Open](NGC2903_six_static/Open_Viewer.cmd), [blend](NGC2903_six_static/Viewer.blend) |

The blank base files are [Base_8000_three.blend](Base_8000_three.blend) and [Base_8000_six.blend](Base_8000_six.blend). Their Viewer scenes are intentionally empty. The masters are stored in **Master Holding**. In populated files, use **Viewer** for normal inspection; switching to the holding scene stops the modal operator, so use Cube Start Switching after returning.

Every master mesh contains 8,000 quads and 32,000 vertices. Each projection has 8,000 separate materials with an unassigned Image Texture node. Reverse masters share the same materials but have independent meshes with reversed material-slot arrays and remapped face indices. Thus either base contains 24,000 unique blank materials, not 48,000.

Viewing copies have their own meshes and copies of only the used materials. Unused faces, vertices and material slots are removed. Positive/negative viewing pairs share populated materials and packed images; these are not shared with the blank masters. The three-object versions have six objects across both scenes; the six-object versions have twelve. Only one projection/side collection is displayed at a time. Test cameras and independent-plane references are never saved.

## Display settings

- M33: greyscale, logarithmic 0.001–1.0.
- NGC2903: greyscale, linear 1.0–5.0; no sparse sampling.
- 16-bit scalar PNGs, Non-Color, full texture precision requested, nearest sampling.
- Emission colour remains the scaled scalar `s`; opacity is now `0.1 × s`. The maximum is 0.1, not 1.0. This is a multiplier, not a hard clipping of every value above 0.1.
- Eevee Blended materials, overlap enabled, no lighting dependence or backface culling.

Opacity is a material setting and is not baked into the PNGs. The node is named **Maximum Slice Opacity**. Previous M33 and NGC2903 experiments are preserved.

## Build and load measurements

One fresh-process build/population per variant, on the current test laptop. These are diagnostic timings, not repeated statistical benchmarks. Blender executable startup is excluded. OS caches were not flushed.

The three-master build took **12.55 s before saving**: **0.178 s** for geometry and **11.78 s** for placeholder material creation/assignment, plus other setup. Saving took **1.27 s**. Adding three reversed masters took **0.135 s** and saving the six-master file took **1.15 s**. Compressed base sizes are approximately **19.05 MB** and **19.66 MB**, using decimal MB. See [master-build.json](master-build.json).

| Stage, seconds | M33 three | M33 six | NGC2903 three | NGC2903 six |
| --- | ---: | ---: | ---: | ---: |
| Open base | 2.54 | 2.54 | 2.47 | 2.50 |
| Copy objects/meshes + trim/resize | 0.069 | 0.127 | 0.067 | 0.134 |
| Isolate used materials and trim slots | 1.28 | 1.25 | 2.58 | 2.76 |
| Load/decode/pack images and bind textures | 21.75 | 22.10 | 85.11 | 92.01 |
| Complete cached-image population, before save | **26.24** | **27.19** | **90.82** | **98.59** |
| Save populated file, separately | 1.20 | 1.20 | 1.59 | 1.69 |

The complete time includes opening the base, checks that the masters remain blank and geometrically intact, view setup and dependency update. It excludes FITS-to-PNG generation and GPU preparation/first draw. It should not be read as double-click-to-ready time. Individual stage totals omit some setup/audit work.

FITS reading/scaling and PNG writing were performed once per dataset, separately: **1.36 s for M33** and **25.75 s for NGC2903**. Add those to population for a first import without cached PNGs. See `images/<dataset>/generation.json` and each viewer's `load-1.json`.

For NGC2903 three-object population, actual pixel decoding took **10.43 s**, image setup/configuration **23.46 s**, packing/path assignment **42.55 s**, and binding images to nodes **8.61 s**. For M33 six-object population, decoding took **0.66 s**, versus **21.42 s** for the remaining measured image operations. These timings identify expensive API calls, not their internal Blender cause.

For context, earlier fresh direct construction took about **3.58 s for M33** and **39.14 s for NGC2903**, including PNG creation. Those tests used opacity 1.0 and a slightly different import pipeline, so this is not a controlled single-variable comparison. Nevertheless, the current reusable-bank implementation is clearly slower overall. Geometry itself is already sufficiently cheap that pre-generation offers little absolute saving on these cubes.

A separate in-memory control loads the same 80 real M33 XY images with the blank bank retained and removed, in yes/no/no/yes order. It takes **2.70–2.95 s with the bank**, versus **0.217–0.225 s without it**. Decoding stays around 0.15–0.17 s; the extra cost is in image setup, packing and binding. Only unused master objects, meshes and materials are removed for the control; the base files are never saved or changed. This confirms overhead from the resident bank, although it does not identify the internal Blender mechanism. See [material-overhead-probe.json](material-overhead-probe.json) and [probe_master_material_overhead.py](../../tools/probe_master_material_overhead.py). This is an 80-slice diagnostic, not another full import method benchmark.

## Validation and switching

All **24** direction checks pass against independent planes, with **zero pixel difference** in the exported 8-bit RGB images. Both modes therefore preserve the tested transparency ordering at opacity 0.1. The reloaded files also pass the master isolation, face count, slice identity, packed image and material-setting assertions. Protected reference verification passes: 49 reference files, four inspection copies and 154 exported texts are unchanged.

The ideal float64 compositor comparison is not exact: some views exceed the previous 0.002 mean / 0.01 maximum sRGB error limits. The largest observed maximum error is approximately 0.0123, and the largest mean is approximately 0.0032. Independent planes have exactly the same differences. These are retained in the reports rather than hidden by relaxing the ideal-reference tolerance. Their exact renderer-internal cause is not established; the display should not be treated as an exact float64 integration.

Verification reports are stored as `check-XY.json`, `check-XZ.json`, `check-ZY.json`, and `viewport-check.json` in each viewer folder. The render checker verifies master isolation, slice/image identity, geometry, packed images and opacity, then compares forward/reverse Eevee results both with ideal numerical alpha compositing and with temporary independent planes using the same materials. Numerical ideal-reference errors are retained even when the independent reference matches; this separates ordering correctness from precision differences in the renderer.

The GUI check uses embedded startup, visits all six axis directions, checks collection visibility/material order and selection outlines, and then measures repeated sign changes in an actual Material Preview window. Timings include redraw/swap overhead but exclude the modal poll interval. No steady-state FPS benchmark is repeated. The modal still polls every 150 ms with 6% projection hysteresis; removing slot reversal does not remove that polling latency or texture upload/first-use preparation.

All four GUI startup checks pass: automatic execution succeeds, the embedded operator is active, all six directions choose the expected collection/order, and overlays/selection outlines are enabled. Test windows close themselves without saving. Each measured viewport is 900 × 729 pixels. Six warmed sign changes per projection are measured after two untimed changes, in one session per variant.

| Dataset / projection | Three: update + first redraw, median ms | Six: update + first redraw, median ms |
| --- | ---: | ---: |
| M33 XY | 18.2 | 17.1 |
| M33 XZ | 24.2 | 22.1 |
| M33 ZY | 25.4 | 23.8 |
| NGC2903 XY | 23.3 | 23.8 |
| NGC2903 XZ | 73.0 | 72.2 |
| NGC2903 ZY | 57.8 | 59.6 |

The six-object Python visibility update takes about 0.06 ms, versus 0.4–4.6 ms for three-object visibility/order updates. The complete redraw dominates, so avoiding reversal does **not** demonstrate a substantial overall responsiveness improvement. These are small-sample synchronous redraw measurements, not input-to-display latency or steady FPS. See [summary.json](summary.json) and the per-viewer raw reports.

## Recommended direction

Keep direct construction of only the required meshes/materials as the current default, with three meshes and dynamic slot reversal. The reusable master capacity works, but its material bank imposes more cost than it saves here. Six pre-reversed meshes are valid but do not show a compelling end-to-end switching advantage on these datasets. The present evidence does not justify extra complexity solely to remove a few milliseconds of Python reversal.

Possible future alternatives, not implemented as new full import methods in this experiment: retain geometry-only masters; keep the master library outside the active file and append only needed resources; or batch/defer image-related updates. None should be presumed faster without measurement. In particular, no real 8k cube performance or measured Blender 2.79 speedup is claimed.

## Scripts and reproduction

The new FITS-to-PNG converter is [prepare_cube_images.py](../../tools/prepare_cube_images.py). Earlier comparisons performed the same work inside [benchmark_ngc2903_build.py](../../tools/benchmark_ngc2903_build.py) and [benchmark_m33_build.py](../../tools/benchmark_m33_build.py). In legacy FRELLED, the corresponding converter is [External_RenderImages.py](../../FRELLED_v5.0.2_reference/FRELLEDScripts/External_RenderImages.py), whose `export()` function prepares and writes the image slices.

From the project root:

```powershell
& './blender-5.2.1-windows-x64/blender.exe' --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/build_cube_masters.py
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' tools/prepare_cube_images.py M33
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' tools/prepare_cube_images.py NGC2903
& './blender-5.2.1-windows-x64/blender.exe' --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/populate_cube_masters.py -- --dataset M33 --mode three_dynamic
```

Use either dataset and `three_dynamic` or `six_static` for population. These builder commands recreate the corresponding new test artifacts; they do not modify the reference or earlier prototypes. The converter accepts only the two known datasets and checks their exact shapes. The 8,000-plane capacity is a geometry/material allocation demonstration, not evidence of practical 8k FITS rendering support.
