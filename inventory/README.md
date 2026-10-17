# FRELLED 5.0.2 development snapshot — stage 1 inventory

Date: 2026-09-05. Baseline: Rhys's **unreleased 5.0.2 development snapshot**, renamed from FRELLEDv5.0.1.blend. This is a source/asset inventory, not a runtime certification or a completed Blender 5.2 feasibility test.

Follow-up: [author clarifications](AUTHOR_CLARIFICATIONS.md) confirm which old/test scripts to disregard and describe intermittent slow reopening. Those classifications supersede the provisional observations below.

## What was done

- Hashed every supplied reference file before inspection.
- Copied all four `.blend` files into `../work/legacy-inspection/` and opened only those copies.
- Used the specified Blender 2.79b executable for the main file and MasterObjects; used the installed Blender 2.91.0 for the two 2.91 prototypes.
- Used `--background --factory-startup --disable-autoexec --python-exit-code 1`, followed by our explicit exporter. No FRELLED startup or operation script was executed; no Blender file was saved.
- Exported every text datablock as UTF-8, preserving its text and original name (with filesystem sanitisation if necessary). Recorded SHA-256 hashes, names, line counts, original paths and registration flags.
- Inventoried scenes, stored custom properties, objects, object/scene drivers, screen area types, images and materials. This is selected metadata, not a complete serialisation of Blender geometry, animation or every setting. The copied `.blend` files remain necessary as asset sources.
- Parsed Python source without importing it. Read M33 using Astropy in read-only mode; no image generation or scientific processing pipeline was run.

The Blender installation was not edited and no packages were installed. Inspection stayed within existing sandbox permissions. Legacy Blender emitted colour-management, temporary-directory and audio warnings; export completed. See `export-*.log`. These logs do not validate viewport rendering.

## Deliverables

| Artifact | Contents |
|---|---|
| [SCRIPT_INDEX.md](SCRIPT_INDEX.md) | All 152 main-file texts, with static internal-reference candidates |
| [UI_INDEX.md](UI_INDEX.md) | Python class declarations, labels and operator IDs |
| [exports/manifest.json](exports/manifest.json) | Main-file text hashes and selected Blender metadata |
| [static-analysis.json](static-analysis.json) | Per-file imports, reference candidates, functions, classes and selected side effects, with line numbers |
| [FEATURES.md](FEATURES.md) | Feature families, implementation entry points and proposed acceptance checks |
| [M33.json](M33.json) | Dataset checksum, complete primary header and measured summary statistics |
| [prototypes/volume](prototypes/volume) / [prototypes/isosurface](prototypes/isosurface) | Exported prototype scripts and asset manifests |
| [master-objects/manifest.json](master-objects/manifest.json) | Auxiliary object-library inventory |
| [reference-hashes-before.json](reference-hashes-before.json) | Original reference baseline |
| [verification.json](verification.json) | Final reference, working-copy and exported-text verification |

## Size and stored state

The main file contains **152 text datablocks: 150 `.py` files, `Essential_Notes` and `PopUpExample`**, totalling 26,883 lines including comments and notes. Static analysis covers 160 Python files: 150 main-file scripts, eight external reference scripts, and two prototype scripts (29,836 lines including comments).

The main file has 9,019 objects, 9,004 meshes, 4,504 materials, 13,510 textures and zero loaded image datablocks. It is a template, not an already-loaded M33 visual baseline.

| Scene | Linked objects | Role evidenced by source/state |
|---|---:|---|
| `3D` | 9,010 | Volumetric planes and related scene objects |
| `2D` | 9 | Slice-view scene |
| `Blender Data` | 0 | `custom_props`, `analysis_props`, `figures_props`, `develop_props` |
| `FITS Data` | 0 | Named data scene referenced by the application |

Stored screens are `Animation`, `FRELLED`, `Scripting`, `Scripting fast`, and `Standard Blender`. Custom properties were read without registering their Python classes: enum values can consequently appear as raw integers. Do not interpret those integers as user-facing labels without their source declarations.

MasterObjects contains 16 objects, one mesh, one material, one texture, and no scripts. Both 2.91 prototype files contain one script each, zero objects and only an unrelated `Dots Stroke` material. Their useful materials are **constructed by the embedded scripts**, not stored as populated examples.

## Startup and dispatch

`MainSetup.py` is the only text with its auto-run flag set. Its active execution sequence is:

1. `ClearTextSearchReplace.py`.
2. `FRELLEDGUI.py`: imports helper modules, changes the working directory to the blend directory, determines the bundled Python path, registers display controls/properties and calls `DisplaySetup.py`.
3. `AnimateHeightfield.py` and `AnimateMaskVisibility.py`: append frame-change callbacks.
4. `FRELLEDAnalysis.py`, `FRELLEDFigures.py`, `FRELLEDDeveloper.py`: register the remaining controls and property groups.
5. Switch the current window to the saved `FRELLED` screen.
6. Run `ModalViews.py` with a Text Editor context override; this imports `ThreeDViewAuto.update_layers` and installs a modal operator with a 0.2-second timer.
7. Run `ScriptedAnimation.py`, which checks `AnimationDisplayFiles/AnimationControl.txt`; actual animation requires its enabling conditions.

```mermaid
flowchart TD
    Main[MainSetup.py] --> GUI[Display / Analysis / Figures / Developer registration]
    Main --> Frames[Heightfield and mask frame callbacks]
    Main --> Modal[ModalViews.py]
    Modal --> Views[ThreeDViewAuto.update_layers]
    Main --> Animation[ScriptedAnimation.py]
    GUI --> Load[LoadDataButton.py]
    Load --> Header[WriteHeader and WCS or pixel axes]
    Header --> Settings[OperationsFile.txt]
    Settings --> Worker[External_RenderImages.py subprocess]
    Worker --> Images[PNG files]
    Images --> Import[Check/create blanks and LoadImages / LoadImages2D]
    GUI --> Regions[Region mapping and measurements]
```

The graph is an architectural summary, not an exact execution trace. Dependencies include text execution, module imports, `bpy.ops` dispatch, property callbacks, and ambient variables. The automatic index catches literal text names and imports; it does not resolve every dynamic operator or callback edge. A reference in an unused function does not prove reachability.

### Main load operation

`FRELLEDGUI.MainLoadButton` executes `LoadDataButton.py`. This checks file choices, disables layer updates, writes a human-readable header, attempts `RealAxes.py` or falls back to `FakeAxes.py`, and writes `OperationsFile.txt`. It synchronously calls the bundled Python with `FRELLEDScripts/External_RenderImages.py`, checks blank-plane capacity, recreates blanks if required, then runs `LoadImages.py` or `LoadImages2D.py`. It restores view behaviour, recentres the viewport and updates coordinate/display state.

The external image producer imports NumPy, Astropy/legacy pyfits, Matplotlib, Pillow and parmap. Data conversion and Blender scene population are already separated by a process/file boundary. Preserve that useful separation while replacing implicit working-directory and shared-state assumptions.

## Dependencies and external contracts

| Dependency | Observed use / migration implication |
|---|---|
| Blender `bpy`, `bmesh`, `mathutils` | UI, geometry, selection, scene state, mesh-region operations; isolate from scientific calculations |
| NumPy | Arrays, image scaling, numerical operations |
| Astropy | FITS, WCS, units, coordinates, time and statistics |
| spectral-cube | Spectral conversions and velocity dispersion; check numerical conventions against reference results |
| Matplotlib | Colour maps, images and contour-related processing |
| Pillow (`PIL`) | Image conversion and saving |
| scikit-image | Isosurface/segmentation processing; legacy `marching_cubes_lewiner` calls need API review |
| parmap | External image-worker multiprocessing |
| SciPy | Explicitly installed by legacy setup; no direct import found in the parsed files. Confirm transitive requirements before removing it |
| MIRIAD `fits`, `mbspect` | Optional external analysis path; Windows source invokes these through WSL/bash |
| NED / SDSS / name resolution | Existing network-dependent functionality; endpoints were inventoried, not contacted or verified |

The setup script pins Matplotlib 3.0.3, Astropy 3.2.3, SciPy 1.4.1, scikit-image 0.15.0, Pillow 7.2.0, spectral-cube 0.4.5 and parmap 1.5.2. These are **historical requested versions**, not a measured inventory of installed packages and not recommendations for Blender 5.2.

Important file contracts include `OperationsFile.txt`, display/figure presets, generated image directories, human-readable FITS headers, `BlenderMask.txt` / `WCSMask.txt`, `AnimationDisplayFiles/AnimationControl.txt`, MIRIAD input/output files, and the two VR export lists. Callers often assume the blend directory is the process working directory. Do not move individual operations to independent modules without making their inputs and output paths explicit.

## Findings to carry forward

1. **Shared execution context is the central coupling.** For example, `LoadDataButton.py` uses `bpy`, `os`, `subprocess`, `thispy` and `popup` supplied by its caller. Exported scripts are reference source, not independently runnable modules. Four large GUI scripts combine property definitions, operations and layout.
2. **Rendering changes must be tested against scientific intent.** The external exporter clips display values and creates 8-bit greyscale alpha maps. Live brightness adjustment cannot undo that information loss. Preserve scalar information for the proposed live transfer function; keep scientific calculations on FITS values.
3. **Prototype materials are useful recipes.** `LoadFITS_VR.py` constructs Generated coordinates → Mapping (Y scale -1) → Image Texture → Bright/Contrast → Principled emission, plus image alpha → multiply → Principled alpha. It uses `BLEND`, disables backface culling and enables transparent backs. `LoadIsos_VR.py` configures Principled emission and alpha. Neither script was executed; none of this demonstrates 5.2 correctness.
4. **Potential duplicate modal startup needs a lifecycle test.** `FRELLEDAnalysis.py` also starts `ModalViews.py` when an outline exists, while MainSetup later starts it unconditionally. This is a source-level concern for reopening loaded scenes, not a reproduced failure. Registration/unregistration and callback duplication should be explicit tests in the new add-on.
5. **Modal update frequency merits profiling.** The modal method calls `update_layers()` on passed events without a TIMER-only guard. A 0.2-second timer therefore does not establish a five-updates-per-second ceiling. No performance change was made.
6. **Archived syntax defect:** `ConverIsosToVR_OLD.py:119` lacks the colon after an `if`. This was the only parse failure under the supplied Python 3.5 parser. It is labelled OLD; the current converter explicitly describes the old version as archived. It was preserved unchanged. Parsing successfully is not equivalent to executing successfully, or compatibility with modern Python.
7. **Do not discard alternate scripts by filename alone.** `TEST_*` and `_OLD` are candidates for archive-only status; the notes distinguish manual developer utilities from GUI features. Numbered `MakeMap_SumFlux*` variants need dispatch/behaviour review before choosing which algorithms to retain.
8. **M33 already contains useful edge cases.** Its shape is `(80, 270, 300)` in array order, or 300 × 270 × 80 in FITS axis order; 25,922,880 bytes on disk. It has 6,480,000 voxels, 846,080 non-finite values, 2,758,118 negative finite values and 2,599 zeros. Finite range is approximately -107.395 to 162.925; the 99th percentile is about 0.088625. A raw minimum/maximum display range is unlikely to be a useful default. Its header includes RA/DEC SIN axes, negative RA and spectral increments, `FELO-HEL`, and `BUNIT='Data Value'`; verify unit/convention handling rather than assuming Jy/beam. Dataset statistics are not yet validated scientific output from FRELLED.

No legacy bugs were fixed or source files reformatted.

## Next stage: bounded feasibility experiments

First record Blender 5.2's exact build, GPU/driver, RAM/VRAM and display resolution. Test an installable scientific dependency set in a separate environment. Then compare separate planes against joined projection meshes using controlled opacity markers and rotations in both directions; measure creation time, memory, load time and interactive frame time. Compare scalar-texture precision and live colour/alpha transfer functions, including negative/invalid input treatment and image colour-space handling.

Use M33 for visual sanity checks and small synthetic datasets for known-answer axis, WCS, masking and opacity tests. Use generated larger/asymmetric data later for memory/performance tests. Keep a baseline screenshot and a small set of numerical reference outputs from a fully loaded **test copy** before asserting parity. Those interactive legacy baseline runs and all Blender 5.2 experiments remain outstanding; this stage deliberately stopped at export and analysis.

## Reproduction

From the project root, the main export command in PowerShell is:

```powershell
& 'C:/Users/rhysy/Documents/Blender Files/Blender 2.79b/Blender2.79b.exe' --background --factory-startup --disable-autoexec "$PWD/work/legacy-inspection/FRELLEDv5.0.2.blend" --python-exit-code 1 --python "$PWD/tools/export_legacy.py" -- "$PWD/inventory/exports"
```

The same exporter supports the copied 2.91 files using `C:/Program Files/Blender Foundation/Blender 2.91/blender.exe` and separate output directories. Analysis and M33 inspection use `tools/analyse_legacy.py` and `tools/inspect_m33.py` with the supplied bundled Python and `-B` to disable bytecode writes. Do not run exported application scripts directly as part of inventory reproduction. Working copies currently contain only the `.blend` files and are **not** complete runnable FRELLED directories.
