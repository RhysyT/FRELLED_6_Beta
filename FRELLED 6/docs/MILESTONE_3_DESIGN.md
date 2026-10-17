# Milestone 3 — basic FITS viewer design

Design begun 2026-09-06; scope clarified and first implementation produced 2026-09-07. Based on Rhys's request and FRELLEDMain.png. Rhys chose left sidebar/T, range/log applied on Load data, and functional Clip Alpha making values below threshold transparent. [Basic viewer delivery and checks](BASIC_VIEWER.md) records the actual implementation, differences and validation; the interfaces below remain the design reference. No agents or model changes are authorised by this document.

## Deliverable and scope

Organisation update: development paths in this design now refer to the nested `FRELLED 6/` directory, including the blend, launcher, `viewer/`, tools and work/cache directories. The Blender installation, supplied FITS files and earlier prototype/evidence paths remain in the parent project directory. See BASIC_VIEWER and the performance report for the relocation checks and subsequent polling fix.

Project-root `FRELLED_v6.0.0_dev.blend`, initially empty, plus `Open_FRELLED_v6.0.0_dev.cmd` and authoritative external Python under `viewer/`. A single FRELLED workspace provides a large black orthographic viewport and the two requested open panels in FITS Display. Preserve a shallow timeline to resemble the reference; hide the Outliner, Properties editor and unnecessary tool/header regions. Keep objects selectable and selection outlines enabled. Do not globally unregister Blender's own panels or change its theme/preferences.

Only one loaded 3D cube is supported. No axes, additional FITS tabs, advanced panels, 2D implementation, automatic import, quick preview, other colour maps or performance work. Placeholders must be visibly unavailable, with helpful tooltips rather than silently doing nothing.

Startup registers UI/runtime idempotently and restores saved viewer operation. The .blend stores the workspace and settings. External source remains authoritative; any embedded startup text is a generated bootstrap, not a separately maintained implementation. Resolve project source independently of the current working directory. The development launcher uses the project Blender with `--enable-autoexec`, preserving saved preferences/keymaps. No `save_userpref`, global script-trust change or startup-file replacement. Opening through ordinary Blender requires its script trust to be enabled by the user; an untrusted blend cannot enable its own blocked startup script. Distribution beyond this development project is deferred.

## UI proposal and pending choices

Modern Blender uses T for the tool toolbar and N for its property sidebar. First choice: a FITS Display sidebar flipped to the left through Blender's region operator, at approximately the reference width, with a temporary T binding whose operator only polls true in the FRELLED viewer. The standard alternative is the right sidebar with N. Validate the left placement, width, T handling, saving/reopening and absence of unwanted global keymap effects in an isolated GUI check before committing to this design. Do not promise suppression of every standard sidebar tab; determine what standard workspace configuration can hide locally without unregistering global panels.

Accepted user answers:

1. Left sidebar/T, using a session add-on binding in 3D View Generic.
2. Functional Clip Alpha: below the threshold becomes transparent, everything else unchanged. Implemented in material nodes, independent of Blender's legacy setting.
3. Range/log apply on Load data, regenerating PNGs; opacity/base colour and Clip Alpha update immediately. Live transfer-function storage is otherwise deferred.

| Control | Contract |
| --- | --- |
| FITS file | Editable path and Blender file browser; selecting a path does not import |
| 2D / 3D | 3D selected; 2D visibly unavailable |
| Log scale | Default off; proposed application on next Load data |
| Get data levels | Percentiles of finite, unscaled physical FITS voxel values, not percentages of min/max |
| Lower / Upper cuts | Defaults 50/95; 0–100; require lower < upper |
| Grey | Single functional colour scheme; do not invent selectable unsupported schemes |
| Data min / max | Defaults 0.00/100.00; editable; Get data levels replaces both; preserve internal precision for small astronomical values |
| Load data | Validate, externally export images, construct a replacement cube and frame it |
| Auto import / Quick preview / Help | Placeholders |
| Opacity | Default 0.10; range 0–1; alpha = opacity × scaled voxel value |
| Base colour | Default white; emitted RGB = base RGB × scaled voxel value |

Opacity 1 means maximum slice opacity before the texture, not that every nonzero voxel becomes opaque. White retains the accepted greyscale appearance. A colour change must not change the scalar used for alpha. Proposed small status text communicates busy/error states and unapplied range/log changes.

## Scientific and external-process contract

`viewer/fits_data.py` contains pure data selection/scaling functions, without bpy. Read FITS in read-only mode with Astropy's physical BSCALE/BZERO handling. Proposed initial support: a numeric 3D image in the primary HDU, otherwise a single unambiguous image extension; allow singleton extra axes to be removed only if three dimensions remain. Reject ambiguous multiple candidates, non-singleton extra axes, tables and 2D input with a clear message. No implicit Stokes selection or WCS resampling. Retain FITS axis metadata for future use; display the accepted pixel-coordinate geometry with array order (z,y,x).

Get data levels uses exact finite-data percentiles with NumPy's linear percentile method. Report empty/all-invalid data and do not silently accept a degenerate range; preserve prior valid settings if the operation fails. Filtering infinities as well as NaNs is an intentional robustness improvement over legacy GetCut.py. No sigma analysis is requested.

Linear transfer: s = clip((v-low)/(high-low), 0, 1). Invalid values map to transparent zero. Require finite low < high. For log mode preserve the legacy offset convention: boost = abs(low) + 1e-10 when low <= 0, otherwise 0; transform values and bounds by log10(value + boost). Mask values at/below low before taking logs and saturate values at/above high. Reject bounds that become numerically indistinguishable after transformation. Document that this is shifted logarithmic display for nonpositive lower bounds, not an unshifted logarithm. Quantize with rounding to uint16 [0,65535]; do not bake material opacity or base colour into PNGs.

`viewer/External_RenderImages.py` is a standalone CLI using the bundled standalone Python executable, never the Blender executable. It imports pure functions, never bpy, and runs only under an `if __name__ == '__main__'` guard. Begin serially inside this external process: multiprocessing is not required to implement the viewer. No pool or scientific worker threads inside Blender. A future bounded external pool is a separate task.

CLI protocol: `--request <json>` and `--result <json>`. Request schema version 1, operation `levels` or `export`, absolute FITS path, cuts or transfer settings, unique output directory. Result: success flag, error if any, selected HDU, original/effective shape, actual settings and (export only) ordered projection image lists with dimensions. Write the success manifest only after all output files are complete. Process exit status must agree with the result. Keep conversion diagnostics in the job directory.

Launch through `subprocess.Popen` with an argument list, `shell=False` and a hidden Windows subprocess. Poll from Blender timers; redirect output to files to avoid pipe deadlocks. One job at a time, request settings snapshotted at launch. Show progress/busy state and a cancel action. On cancel/file-close stop only the owned process and discard only its incomplete job output. No nested Blender or recursive spawning. Use unique cache directories under `work/viewer-cache/`; never write next to or modify supplied FITS inputs.

## Blender architecture and lifecycle

Suggested modules:

- `properties.py`, `ui.py`: saved scene settings, panel layout and thin operators.
- `jobs.py`: standalone Python discovery, request/result validation, process ownership, cancellation and job status.
- `geometry.py`, `materials.py`: direct construction, image loading and shader controls.
- `runtime.py`: projection selection, order reversal, startup/teardown and scoped input handling.
- `__init__.py`: explicit register/unregister entry points.
- `tools/build_basic_viewer.py`: reproducible blend and bootstrap generation, no benchmark harness dependency.

Core interfaces: `select_cube(path)`, `compute_levels(data, lower, upper)`, `scale_cube(data, low, high, logarithmic)`; `start_job(request)` / `poll_job()` / `cancel_job()`; `build_cube(scene, manifest)` returns an owned dataset handle; `set_appearance(handle, opacity, rgb)`; `choose_projection(direction, current)` and `apply_projection(handle, projection, negative_side)`; `dispose_dataset(handle)`.

The dataset handle records a unique ID, three collection/object references, dimensions, source and applied settings, image-cache path and ownership tags. Build exactly three meshes directly, each with only the required slice faces/materials/images. XY contains nz slices, XZ ny, ZY nx. Reuse the accepted UV/flip and centered geometry conventions. No individual temporary slice objects, blank bank or fixed template capacity. Each projection has its own collection; only one is visible. Keep the approximately 150 ms polling interval and existing projection hysteresis. Reverse material slots and remap polygon indices together on a side change. The largest FRELLED viewport controls the projection for this single-viewer scope.

Materials retain Eevee Blended, transparency overlap, no backface culling, transparent/emission mixing, Standard view transform, Non-Color 16-bit images, nearest sampling and image half precision off. A shared appearance node group can expose opacity and RGB so these controls need not rewrite every material.

Load replacement is transactional: keep the old viewer while export and hidden construction run; validate the new dataset before switching; then dispose of only old FRELLED-owned datablocks. A failed export/build leaves the previous dataset and applied settings intact. Separate chosen/pending properties from the applied dataset manifest. Incremental construction should yield to the GUI between bounded batches if necessary; never call bpy from background worker threads.

Save scene properties, ownership metadata, reverse-order state and image paths. Proposed development save uses external PNGs at stable cache paths; keep successful caches because previously saved blends may reference them. Do not delete successful cache folders on reload. A missing cache on reopen must report a useful error and allow reloading the original FITS; never silently present an apparently valid blank viewer. Relocation/portable packing is deferred. Reopening must register a single runtime and preserve the saved orbit and settings. Teardown removes owned timers/handlers/key bindings and cancels the owned active helper without affecting other Blender projects.

## Bounded implementation tasks for Sol

The initial implementation followed these boundaries in this conversation without delegation or model switching. See BASIC_VIEWER for results and outstanding manual acceptance; retain this breakdown for bounded follow-up assignments. Do not automatically launch tasks or switch models.

1. **UI shell and startup.** Implement properties, two panels, placeholders, scoped toggle, build script and empty blend/launcher. No FITS loading. Check actual GUI at reference-like dimensions, toggle, file browser, save/reopen and unchanged saved preferences. Resolve standard-tab clutter before handing off.
2. **Pure FITS handling and external exporter.** Implement scientific functions and JSON CLI. Test a tiny asymmetric numerical fixture for all projection orientations, linear/log scaling including nonpositive bounds, NaN/Inf, percentiles, BSCALE/BZERO, rejected shapes and invalid bounds. Execute externally on M33; confirm image count/dimensions and process exit. No multiprocessing/performance tests.
3. **Three-mesh import and appearance.** Implement build/dispose and consume the exported manifest in background Blender. Verify three meshes, exact slice counts, material-to-face/UV identity and rendering settings. Check opacity 0/0.1/1 and tinted RGB with scalar alpha unchanged. No runtime/UI integration yet.
4. **Orbit runtime and lifecycle.** Adapt existing dynamic projection/order mechanisms to dataset handles. Check six viewing directions and slot remapping, idempotent registration, timer cleanup, and save/reopen. Use small/M33 correctness checks, not repeated feasibility benchmarks.
5. **Connect GUI to jobs and replacement.** Wire levels/load, status/cancel and live appearance. Test valid M33 import, settings snapshot, repeated reload, intentional export/build failure and cancellation; verify the old data remains usable and owned resources do not accumulate in memory. Complete PNG path persistence checks.
6. **Integrated acceptance and delivery.** Produce final root blend/launcher, run one ordinary NGC2903 smoke import plus M33 GUI/save/reopen checks, inspect screenshots and write concise usage/checks/limitations. Leave the initial development blend empty for Rhys to choose data. Rhys's manual visual acceptance remains outstanding until given.

## Evidence consulted

- `CURRENT.md` and `BLENDER_WORKFLOW.md`: accepted baseline and execution constraints.
- `inventory/exports/FRELLEDGUI.py`: the two requested panels.
- `inventory/exports/GetCut.py`: percentile semantics.
- `inventory/exports/DisplaySetup.py`: actual legacy UI setup source found; no MainDisplay.py was found in the exported/reference file search.
- `FRELLED_v5.0.2_reference/FRELLEDScripts/External_RenderImages.py`: boostfactors and log handling, not a wholesale port of unrelated features.
- `tools/prepare_cube_images.py`, `tools/ngc2903_runtime.py`, `tools/master_cube_common.py`, `tools/master_cube_runtime.py`: narrowly read reusable mechanisms; no experiments run.
- Blender documentation: [regions](https://docs.blender.org/manual/en/latest/interface/window_system/regions.html), [screen operators](https://docs.blender.org/api/current/bpy.ops.screen.html), [sidebar tabs](https://developer.blender.org/docs/features/interface/human_interface_guidelines/sidebar_tabs/). Local 5.2 startup sources also inspected; proposed UI placement has not yet been exercised.
