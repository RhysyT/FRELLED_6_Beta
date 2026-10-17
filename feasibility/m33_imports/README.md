# M33 import comparison — Blender 5.2.1

Three requested variants have been built and measured. Direct mesh construction avoids the joining cost, but **both three-object variants display incorrect transparency ordering from reverse directions**. The independent-plane baseline passes all six axis-direction checks. These experimental files deliberately retain that result for inspection; no sorting workaround or alternative material strategy has been introduced.

## Open the files

Use the `Open_M33.cmd` inside each folder:

| Folder | Blend file | Construction | Objects / meshes |
| --- | --- | --- | --- |
| `independent` | `independent/M33.blend` | Create every slice as an independent plane | 650 / 650 |
| `joined` | `joined/M33.blend` | Create independent planes, then join each projection | 3 / 3 |
| `edit_mesh` | `edit_mesh/M33.blend` | Create four vertices and one face per slice directly in Edit Mode | 3 / 3 |

All have the same 650 materials, 650 packed 16-bit greyscale images, 650 quad faces, and 2,600 vertices. No cameras or lights are stored: the combined variants really contain only three objects. Verification cameras were added temporarily in memory without saving. Each file is about 8 MB.

The launchers use the project-local Blender and explicitly execute the existing switcher. F3 → **M33 Start Switching / M33 Stop Switching** also appear in the View menu. The embedded script matches the working external script. No global auto-execution preference is needed. As in the original prototype launcher, factory startup is used; the future 2.7 keymap default is not implemented here.

Use Material Preview, orbit with the middle mouse button, and check Numpad 7 / 1 / 3 and Ctrl plus each key. In particular, inspect the bright central emission from the reverse side. The two combined variants can look convincing from the initial view while being wrong from the other side. The original `feasibility/m33_materials` prototype is preserved.

## Import and opening times

Medians of three fresh-process imports, in seconds:

| Stage | Independent | Joined | Direct Edit Mode mesh |
| --- | ---: | ---: | ---: |
| Total import, including Python imports | 3.594 | 6.240 | 3.580 |
| Total import range | 3.562–3.894 | 6.135–6.434 | 3.388–3.612 |
| PNG generation | 1.213 | 1.233 | 1.232 |
| Image load, decode and packing | 1.253 | 1.278 | 1.275 |
| Material/node creation | 0.304 | 0.309 | 0.309 |
| Geometry and material assignment | 0.070 | 0.067 | 0.092 |
| Joining and unused-mesh cleanup | — | 2.678 | — |
| Saving the packed blend, separately | 0.059 | 0.048 | 0.051 |

Total import includes scientific Python imports, FITS reading, log scaling, 16-bit quantisation, PNG writing, image decoding/packing, node materials, geometry and the final dependency update. It excludes Blender executable startup, saving and the first GPU draw. Individual stage medians need not sum to the total median. There is no reuse of pre-generated images or materials during these timed imports. OS file caches were not cleared, so these are not guaranteed cold-disk measurements.

The independent baseline uses the same direct Blender data API approach as the accepted material prototype, rather than invoking an interactive Add Plane operator 650 times. The third method uses BMesh in one actual Edit Mode session per projection, with material indices and UV coordinates assigned to individual faces. A separate bulk Object Mode mesh-array approach has not been tested.

At this size, direct mesh construction is effectively tied with independent planes for total import time; a 0.014-second difference is smaller than run-to-run variation. Its Edit Mode transitions mean its small geometry stage is actually slightly slower. Joining introduces a substantial additional cost. The large differences seen in Blender 2.79 should not be assumed to recur with these modern API calls or extrapolated to larger cubes.

Opening an already packed file in the running benchmark process:

| Measurement, median seconds | Independent | Joined | Direct mesh |
| --- | ---: | ---: | ---: |
| `open_mainfile` returns | 0.160 | 0.145 | 0.131 |
| Load begins → first completed forced viewport draw | 0.425 | 0.390 | 0.378 |

The latter includes viewport setup and event scheduling. These measurements use a running Blender process and warmed system/driver caches; they are not double-click-to-ready launch times. Texture preparation, first draw and saving are kept distinct to avoid reporting a partial load as the full import cost.

## Real-time viewport redraw measurements

Hardware reported by Blender: **NVIDIA GeForce RTX 2060**, driver **576.88**, OpenGL 4.6. Blender **5.2.1 LTS**, build `9e2066aef7ef`. Actual Material Preview viewport: **1100 × 850**, orthographic, overlays off, 32 viewport samples, original emission/transparency materials, one projection visible at a time.

| Median redraw FPS | Independent | Joined | Direct mesh |
| --- | ---: | ---: | ---: |
| XY — 80 slices | 144.0 | 144.3 | 144.3 |
| XZ — 270 slices | 139.7 | 143.5 | 144.1 |
| ZY — 300 slices | 132.9 | 140.1 | 143.5 |

For each method and projection, each of three trials contains 180 changed-view frames from each side, after eight warm-up frames per side. Each frame changes the view orientation, draws the actual viewport and swaps the window through `wm.redraw_timer(type='DRAW_WIN_SWAP')`. Method order changes across trials. FPS is frames divided by elapsed time, pooled across the two sides; the table takes the median of the three trial values. No background rendering ran concurrently with this pass.

This is **synchronous viewport redraw throughput**, including Python and swap overhead, rather than measured human mouse-input FPS or offline camera-render FPS. The tight clustering near 144 FPS strongly suggests a display/swap ceiling; that limit was not disabled. The rotating trajectories stay within each projection to isolate rendering cost: modal polling, projection-transition stalls and unrestricted orbit behaviour are not timed here. The standard switcher remains available in the delivered files for manual inspection.

Trial ranges in FPS were: independent XY 141.7–144.3, XZ 130.6–142.6, ZY 132.2–135.2; joined XY 144.26–144.28, XZ 142.6–144.3, ZY 139.7–143.5; direct mesh XY 144.26–144.28, XZ 141.8–144.7, ZY 143.2–143.7. ZY shows a modest repeatable improvement in this pass, while the ceiling and variability limit conclusions elsewhere. The combined methods' incorrect reverse rendering prevents treating these figures as an accepted replacement. The earlier short 30-frame pilot is retained separately and is not used for the table.

## Correctness

All three variants use the accepted log greyscale mapping from 0.001 to 1.0 and identical packed PNG contents. Geometry, UVs and slice-to-material assignments agree, checked after reopening the files. Differences therefore are not missing slices, different transfer functions or incorrect texture assignments.

Six native-resolution axis renders per method were compared with CPU back-to-front alpha compositing of the same encoded textures. Antialias filtering was minimised for this check, matching the earlier material test. The comparison tolerance was mean sRGB error below 0.002 and maximum below 0.01, based on that established baseline.

| Direction | Independent | Joined | Direct mesh |
| --- | --- | --- | --- |
| +X, +Y, +Z | Pass | Pass | Pass |
| −X, −Y, −Z | Pass | Fail | Fail |

Independent-plane mean errors are about 0.0013–0.0015. Combined-mesh reverse-direction mean errors are 0.0302 (XY), 0.0308 (XZ), and 0.0615 (ZY), with maximum differences up to 0.612 on a 0–1 scale. The combined variants have identical axis-render pixels; their oblique renders differ only by one output quantisation step in a few pixels. The reverse oblique images visibly obscure the central brightness compared with the independent baseline.

This agrees with [Blender's documented Blended sorting limitation](https://docs.blender.org/manual/de/5.0/render/eevee/material_settings.html): sorting is per object, based on its origin, rather than per face. The accepted single-plane approach lets Eevee reorder individual slices. Combining them removes that opportunity. This is not evidence that combined meshes are unusable, but their ordering needs another solution.

`review/` in each method folder contains six axis images and two oblique images. The assistant inspected both reverse oblique examples. Native mouse-orbit verification is left to Rhys; programmatically changed-view FPS measurements and camera render checks are identified separately. All 49 legacy reference files still pass the existing hash verification.

## Shared materials and further options — investigated, not tested

**One material can supply different textures to different faces.** The useful mechanisms here are UV texture atlases or UDIM tiles. Each face's UV coordinates select its slice's atlas region or tile, while the material uses a single image-texture node. [Blender's UDIM documentation](https://docs.blender.org/manual/id/5.0/modeling/meshes/uv/workflows/udims.html) describes mapping UV islands across different images. This could reduce material count to one per projection. It does not automatically reduce the total pixel data or fix transparency ordering; atlas size, padding/filtering, UDIM packing and GPU residency need separate tests. These three files deliberately retain one material per slice for a controlled construction comparison.

Other candidates, not implemented or benchmarked:

- **Repair combined-mesh ordering:** investigate view-dependent face/material submission order, or direction-specific geometry sharing the same images/materials. Eevee's material batching means simply reversing face indices must be verified rather than presumed sufficient.
- **Bulk mesh arrays:** construct the whole projection through the Object Mode mesh API to avoid Edit Mode transitions; most likely useful when geometry becomes a measurable cost.
- **Copy a template node material:** reduce repetitive node construction, following the possibility noted in Giant Cubes.txt. The present material stage is already only about 0.3 seconds for M33.
- **Avoid PNG round-tripping or cache prepared data:** PNG writing plus loading dominate these imports. Direct scalar image buffers or a reusable processed cache may reduce that cost, with precision and memory trade-offs to measure.
- **Chunking, empty-slice omission and adaptive resolution:** larger cubes may benefit from loading only needed data or displaying fewer samples during navigation. These require explicit correctness and interaction policies.

A custom GPU volume renderer remains a longer-term alternative for shared 3D scalar storage, live transfer functions and maximum-intensity projection. It is a larger architectural change and has not been tested in this comparison.

## Evidence and reproduction

- `summary.json`: derived medians and ranges.
- `viewport-checks.json`: final nine runs, raw per-frame durations, GPU details and opening times.
- `viewport-pilot.json`: short preliminary run, excluded from final statistics.
- Each method's `build-1.json` through `build-3.json`, `render-checks.json`, `render.log`, and `review/`.
- `verification.json`: geometry/UV/material checks and texture identity with the previous material prototype.

From the project root, with the project-local Blender:

```powershell
$env:BLENDER_USER_RESOURCES = "$PWD\work\benchmark-user"
& './blender-5.2.1-windows-x64/blender.exe' --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/benchmark_m33_build.py -- --method independent --repeat 1
```

Repeat with `joined` / `edit_mesh` and repeat numbers 1–3. This rebuilds the corresponding experimental file and its PNGs. It does not overwrite the original material prototype or legacy reference.

Render checks open each corresponding `M33.blend` in background mode and run `tools/benchmark_m33_render.py`. `tools/verify_m33_imports.py` checks all three saved variants. `tools/benchmark_m33_viewport.py -- --frames 180 --repeats 3` runs in a separate **visible** Blender window launched with `--window-geometry 60 60 1100 850`; it closes only its own Blender process when complete. Keep the benchmark window visible and avoid other GPU work. `tools/summarise_m33_imports.py` derives the summary from completed reports.
