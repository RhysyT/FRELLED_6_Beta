# NGC2903 full-slice import comparison

Source: `NGC2903_CO_21_p2_SN.fits`, 816 × 1102 × 221, 198,730,272 float32 voxels, 794,931,840 file bytes. All **2,139 slices** are included: 221 XY, 1,102 XZ and 816 ZY. There is no sparse sampling, cropping, empty-slice omission or resolution reduction. The source FITS and all M33 files are preserved.

## Open and inspect

Each of `independent`, `joined` and `edit_mesh` contains `NGC2903.blend` and **Open_NGC2903.cmd**. Use the launcher for the project-local Blender. The files contain packed 16-bit PNG images, so no FITS processing is needed to reopen them. Each packed file is approximately 230 MB.

The new launchers explicitly use **--enable-autoexec**, allowing the embedded `ngc2903_runtime.py` to run. They no longer pass `--disable-autoexec` or `--factory-startup`; saved user preferences, including the chosen keymap, remain applicable. No second external execution of the same startup script is needed.

**Selection outlines and overlays are enabled** in the saved viewports. The grid, world axes and extras are hidden independently, so they do not obscure the data. Material Preview is the saved shading mode. F3 → **NGC2903 Start Switching / NGC2903 Stop Switching** are also in the View menu. The largest 3D viewport drives the single visible projection.

Inspect Numpad 7 / 1 / 3, Ctrl plus each key, and free rotation. Both combined variants keep three objects; their switcher changes material-slot order for reverse views. This adjustment occurs only when the viewing side changes, not on every orbit update.

## Data and construction

All methods use the same transfer function and materials as each other:

```
s = clip((value - 1.0) / 4.0, 0, 1)
non-finite values → s = 0
greyscale = s; opacity = s
```

Values are quantised to 16-bit greyscale PNGs, loaded as Non-Color with Closest sampling, and displayed with the accepted Emission/Transparent mixture. Blended rendering, transparency overlap, no backface culling, no lighting, Standard display transform. This compares the existing alpha-compositing recipe; it is not a calibrated line-of-sight sum.

With every slice present, foreground noise accumulates opacity and can obscure structure more than in a sparsely sampled view. The requested range and opacity recipe have been retained across all methods.

| Method | Objects / meshes | Materials / packed images | Faces / vertices |
| --- | ---: | ---: | ---: |
| Independent planes | 2,139 / 2,139 | 2,139 / 2,139 | 2,139 / 8,556 |
| Create, then join each projection | 3 / 3 | 2,139 / 2,139 | 2,139 / 8,556 |
| Construct faces in Edit Mode | 3 / 3 | 2,139 / 2,139 | 2,139 / 8,556 |

The independent method uses the Blender data API, as in the M33 test. Direct mesh construction uses one actual Edit Mode/BMesh session per projection. The joined method creates independent planes and performs Blender's Join operation, including unused-mesh cleanup. No shared-material atlas, material templating, alternative bulk mesh API or other proposed optimisation is tested here.

To fit construction comfortably on this 16 GB machine, FITS scaling uses a memory map and processes one spectral slice at a time into the full uint16 cube. Each PNG is decoded and packed, then its temporary CPU image buffer is freed. Every slice and full-precision GPU-image request is retained. This identical memory handling applies to all three methods; the importer does not retain all decoded RGBA buffers simultaneously merely to write the file. FITS reading through the memory map is therefore mostly included in the scaling stage rather than the initial open call.

## Import timing

Medians of three fresh Blender processes per method; OS caches were not cleared:

| Method | Full import | Range | Joining alone |
| --- | ---: | ---: | ---: |
| Independent | 40.31 s | 39.67–40.35 s | — |
| Create then join | 69.24 s | 68.67–69.46 s | 29.23 s |
| Direct Edit Mode mesh | 39.14 s | 38.87–40.64 s | — |

Full import includes Python/scientific imports, FITS reading and linear transfer, PNG creation, image decoding/packing, materials, geometry and the final dependency update. It excludes Blender executable launch, saving and GPU first draw. Saving the packed files takes roughly half a second separately. PNG creation takes about 20–21 seconds and image loading/packing about 14–15 seconds; geometry itself takes approximately 0.25–0.31 seconds. Direct mesh construction and independent planes remain close for total import. The joining step scales much less favourably.

## Reverse-angle investigation

The controlled three-layer experiment in `reverse_order/results.json` separates the proposed remedies:

- Duplicating an object with an independent mesh does not fix the reverse view.
- Duplicating and flipping face normals does not fix it.
- Reversing the face list alone does not fix it when each face has a separate material.
- Reversing material-slot order, while remapping each face back to its original material, reverses the compositing order and makes the negative-side reference correct.

The last option is implemented for the NGC2903 combined variants. The switcher reverses the slot list and remaps polygon material indices only when the selected projection is viewed from the other side. Textures, materials, vertex positions and UVs remain unchanged. Returning to the original side restores the original order. No duplicate reverse geometry or additional images are created.

The small experiment establishes the mechanism; full NGC2903 numerical renders and interactive startup checks provide the separate validation evidence. Image comparisons use CPU back-to-front alpha compositing of the same encoded textures. Native-resolution axis renders minimise filtering and use the established tolerance of mean sRGB error below 0.002 and maximum error below 0.01. Verification renders run in fresh processes per projection to avoid retaining unrelated GPU texture caches during correctness checks. They are not used as viewport FPS measurements.

`verification.json` checks reopened geometry, UVs, face-to-material assignments, all texture-file hashes across methods, packed-image counts, outline settings, embedded-script parity and the reversibility of material reassignment. `review/` in each method folder contains axis and oblique images.

## Completed viewport and startup results — 2026-09-06

Final FPS measurements were taken **on mains power**, after Rhys identified that the initial run was on battery. The battery run was almost uniformly 30 FPS across all methods and projections, and is retained as `viewport-battery.json` / `summary-battery.json`; it is excluded from the final comparison. The brief read-only M33 control occurred around this power transition and is not used as a controlled battery-versus-mains comparison. No M33 file was rebuilt or saved.

NVIDIA GeForce RTX 2060, 6,144 MiB VRAM, driver 576.88; Blender 5.2.1 LTS. Actual maximised viewport dimensions were verified as **1100 × 850 for all 54 directional measurements**. Material Preview, original materials, selection overlays enabled, no selected objects, orthographic view. Each of three trials uses 60 changing-view frames per direction after eight warm-up frames, with both viewing sides tested. Method order varies across trials. The table reports median trial FPS, pooling the two sides within each projection.

| Mains-powered viewport redraw FPS | Independent | Create then join | Direct Edit Mode mesh |
| --- | ---: | ---: | ---: |
| XY | 128.8 | 143.6 | 142.5 |
| XZ | 54.9 | 80.9 | 79.4 |
| ZY | 58.5 | 59.9 | 59.8 |

Trial ranges: independent XY 125.9–136.0, XZ 52.3–56.0, ZY 57.4–58.7; joined XY 143.3–144.0, XZ 80.3–81.2, ZY 59.6–60.1; direct mesh XY 140.7–144.1, XZ 78.2–81.4, ZY 58.0–60.7. The XY combined-mesh results still approach the roughly 144 FPS display ceiling. Direct construction gives about a **45% improvement in XZ**, modest improvement in XY, and little change in ZY. It avoids the roughly 29-second join step while providing similar steady redraw performance to the joined method.

This remains a **synchronous viewport redraw benchmark**: each sample changes the view and uses `DRAW_WIN_SWAP` to draw and swap the real window. Timings include Python/operator and swap overhead, rather than representing pure GPU time or human mouse-input FPS. Auto-started modal switching is stopped during fixed-projection timing; projection selection/material reordering is applied explicitly before each directional run. The camera-render checks are separate and are not converted into FPS. No competing render tests ran during the final FPS pass.

| Reopening a packed file in a running Blender process, median seconds | Independent | Joined | Direct mesh |
| --- | ---: | ---: | ---: |
| File-open call returns | 1.89 | 1.86 | 1.76 |
| Load begins to first completed forced viewport draw | 3.56 | 3.43 | 3.38 |

These are running-process measurements with warmed OS/driver caches, not executable-launch-to-ready times. Import timings above were measured in the previous session; power state was not recorded for those builds. The current session reran performance measurements, not completed imports.

Material-slot reversal itself took at most approximately **6 ms for joined meshes and 33 ms for direct meshes** in this run. These figures exclude the following redraw and the modal operator's existing 150 ms polling interval. The first forced redraw after reversal took up to about **122 ms** for either combined method. These are not an end-to-end guarantee of imperceptible switching. Raw first-draw and ordering-update times remain in `viewport-checks.json`.

Global GPU allocation reported by `nvidia-smi` rose from roughly 2.7 GiB after XY to 3.9 GiB after XZ and 5.1 GiB after ZY; exact reported readings ranged from 2,687 to 5,261 MiB. These are global device readings, including other allocations, rather than precise per-file VRAM measurements. All slices remained available and GPU memory use is substantial even with only three objects.

**All 18 native-resolution directional comparisons passed**: both sides of all three projections for all three methods. The corrected combined meshes now meet the same error tolerance as the independent baseline. Reopened geometry, texture hashes and material assignments also passed verification. The original 49 legacy reference files and exported inventory still pass their hash checks.

The separate visible-window startup test loaded the direct-mesh file with auto-execution enabled and no external runtime import. It confirmed `autoexec_failed=false`, an active auto-started modal operator, and correct visible collection and material-order flags through all six directions. Both overlay and selected-outline settings were enabled. This is programmatic GUI verification, not a claim of an assistant-operated mouse-orbit session. Native screenshot capture still failed with `SetIsBorderRequired: No such interface supported (0x80004002)`; window activation did not remove the battery-powered 30 FPS limit. Rhys's own visual inspection remains useful, especially for arbitrary oblique rotations.

`summary.json` contains the final numerical summary; `viewport-checks.json` holds the final mains-powered raw samples; `startup-check.json` records automatic startup and modal verification. The three blend files are ready for human sanity checks. Further import/material/texture optimisation experiments remain deferred.

## Reproduction

Tools in the project root:

- `tools/benchmark_ngc2903_build.py -- --method independent|joined|edit_mesh --repeat 1|2|3` in fresh background Blender processes rebuilds only the corresponding NGC2903 experiment.
- `tools/check_reverse_order.py` runs the controlled ordering experiment.
- `tools/benchmark_ngc2903_render.py -- --projection XY|XZ|ZY` runs with the relevant NGC2903 file loaded, without saving changes.
- `tools/verify_ngc2903_imports.py` checks the three saved files.
- `tools/benchmark_ngc2903_viewport.py` uses an actual visible Blender window for scripted orbit/redraw measurement and closes its own process afterwards.
- `tools/check_ngc2903_startup.py` verifies auto-execution and the actual modal switcher in a separate GUI process.
- `tools/summarise_ngc2903_imports.py` summarises completed reports.

Build/check processes use `BLENDER_USER_RESOURCES` pointing to `work/benchmark-user` to keep benchmark preferences local. User-facing launchers use the user's normal saved preferences. Detailed raw timing and verification reports accompany each experiment.
