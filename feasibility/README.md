# Stage 2 — feasibility work

**Navigation note, 2026-09-06:** milestone two is complete. This page retains stage-by-stage detail, including earlier status statements. For accepted decisions and the next task, start with [the current handoff](../docs/CURRENT.md); use [the evidence index](../docs/EVIDENCE_INDEX.md) to select detailed reports rather than reading the full history routinely.

## First rendering milestone

The [M33 material prototype](m33_materials/README.md) now provides a packed blend and launcher. Rhys confirmed correct appearance in Material Preview and correct rotation/projection switching. Six directional renders also agree closely with a CPU alpha-compositing reference. Joined-mesh and large-cube experiments remain outstanding.

## Environment milestone (2026-09-05)

The project-local portable installation reports Blender **5.2.1 LTS**, build `9e2066aef7ef`, with Python **3.13.13** (Windows x64). Scientific dependencies have been installed into this installation's own `5.2/python/Lib/site-packages`. This is authorised disposable test infrastructure, not a release package. The reference files and the external Blender 2.79 installation were not used as installation targets.

Blender's bundled packages were constrained to their existing versions. In particular, **NumPy remains 2.3.4**. `pip check` reported no broken requirements. No system PATH change was needed.

| Package | Installed/tested version |
|---|---|
| Astropy | 8.0.1 |
| SciPy | 1.18.1 |
| Matplotlib | 3.11.1 |
| Pillow | 12.3.0 |
| scikit-image | 0.26.0 |
| spectral-cube | 0.6.7 |
| parmap | 1.7.0 |

Transitive dependencies and their versions are in [environment/science-lock.txt](environment/science-lock.txt); the complete installed distribution list is in [environment/installed-versions.txt](environment/installed-versions.txt). Pip's [installation report](environment/install-report.json) includes downloaded artifact URLs and hashes. Only prebuilt wheels were installed. No old FRELLED dependency versions or patched Matplotlib files were copied over.

Initial network access required an explicit sandbox exception. An initial `pip freeze`-based constraint referenced Blender's original NumPy build-machine directory, which is unavailable here. Version-only constraints from `pip list --format=freeze` resolved that metadata issue; NumPy was not reinstalled to work around it.

## Checks performed

The same check script ran successfully under standalone bundled Python (seven checks) and background Blender (eight checks):

- All selected scientific imports resolve to the portable installation.
- NumPy's version remains the bundled version.
- M33 shape and non-finite counts match the stage-one inventory; two pixel/world-coordinate round trips agree within 1e-6 pixels.
- A SciPy Gaussian-filtered impulse retains its total and centre.
- scikit-image's current `marching_cubes` produces expected bounds for a synthetic sphere.
- spectral-cube's integrated constant-cube moment matches the known sum of four channel widths.
- Matplotlib's noninteractive Agg backend writes a PNG that Pillow can reopen.
- parmap's serial mapping API works. Multiprocessing is not tested by this check.
- Inside Blender, a temporary mesh can be created and removed after scientific imports.

See [checks-python.json](environment/checks-python.json) and [checks-blender.json](environment/checks-blender.json) for precise results and module paths. The M33 WCS warnings, if any, are retained in those reports. `environment-plot.png` is an image-I/O smoke-test artifact, not a scientific figure.

These results support proceeding with prototypes. They do **not** establish that the exported legacy scripts run in 5.2, that every scientific calculation is correct, or that interactive/GPU performance is adequate.

## Recommended eventual installation path

Investigate a FRELLED Blender extension ZIP with prebuilt dependency wheels. Blender documents extension-bundled wheels and extraction into extension-managed site-packages: [Blender Python wheels documentation](https://docs.blender.org/manual/it/5.2/advanced/extensions/python_wheels.html).

The intended user flow would be to install the FRELLED ZIP through Blender's extension UI and open the FRELLED workspace, without a terminal or administrator-level Python installation. This is a proposed distribution route, not a package built or validated yet. Validate dependencies, Blender's preloaded NumPy, other extensions' package interactions, wheel availability per operating system/Python version, offline installation, archive size and licensing before selecting it for release. A separate portable Blender bundle remains a reasonable fallback. Direct pip installation in this test copy does not test extension packaging.

Do not put network installers into scene auto-run scripts. Astroquery and optional external MIRIAD tooling are deferred until their corresponding features need testing; the existing query features remain in the parity checklist.

## Remaining feasibility sequence

**Reusable 8,000-plane masters, 2026-09-06:** [base files, four viewers and results](reusable_masters/README.md). Three blank masters with 24,000 placeholder materials build in about 12.6 s, including only 0.18 s of geometry construction. Copying/trimming is fast, but this implementation's image population is substantially slower with the blank material bank retained. The new M33/NGC2903 viewers cap per-slice opacity at 0.1 and compare dynamic slot reversal against six pre-reversed viewing objects. Only the two supplied FITS datasets are used; no 8k image cube is created or loaded.

**NGC2903 full-slice comparison completed, 2026-09-06:** [results and three inspection files](ngc2903_imports/README.md). All 2,139 slices are loaded with linear scaling from 1 to 5. Direct mesh construction imports in about 39 s versus 40 s for independent planes and 69 s for create-then-join. On mains power, direct meshes achieve about 79 FPS versus 55 FPS for independent planes in XZ, with smaller gains elsewhere. Reversing material-slot order according to viewing side fixes the tested reverse-angle compositing: all 18 axis comparisons pass. New launchers enable automatic execution and preserve saved preferences; selection outlines are enabled. Automatic startup and live switching passed a separate GUI check. Shared-material and other optimisation candidates remain untested.

**M33 import comparison completed, 2026-09-05:** [three variants and measured results](m33_imports/README.md). Independent planes and direct Edit Mode construction both import in about 3.6 s; creating then joining costs about 6.2 s. Combined meshes give modest gains in the actual viewport redraw benchmark, but both fail all reverse-direction transparency checks with the current Blended materials. Keep the separate-plane baseline until an ordering strategy is validated. Larger-cube scaling, shared-material approaches and memory measurements remain untested.

1. Record GPU, driver, RAM/VRAM, viewport resolution and a reproducible launch configuration.
2. Build controlled transparency scenes: ordered markers, forward/reverse views and rotation. Compare separate planes with joined projection meshes under candidate material settings. Correctness comes before performance ranking.
3. Test scalar texture storage, colour-space handling and precision; apply separate colour/alpha transfer functions to valid, negative and non-finite values. Compare with known numerical inputs and M33.
4. Measure generation time, load time, interactive frame time and memory using small and elongated synthetic cubes, then larger ones. Avoid treating background render timing as viewport FPS.
5. Establish a loaded legacy test copy and record visual/numerical baseline outputs. Include the author's intermittent slow-reopen observations and launch-method comparison; see [author clarifications](../inventory/AUTHOR_CLARIFICATIONS.md).
6. Prototype extension packaging in a fresh portable copy when the dependency set stabilises. Do not postpone all installation feasibility until release.

The `_OLD` VR scripts and both `TEST_` scripts are excluded from migration scope. Practical legacy workarounds are to be simplified only when equivalent behaviour is demonstrated. Duplicate modal registration and intermittent low FPS remain unconfirmed, potentially independent issues.

## Reproduce environment setup and checks

Run from the project root. Installation requires network access and changes only the selected local Blender Python installation. The lock is specific to this tested Windows/Python environment; do not apply it indiscriminately to other Blender versions.

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --constraint feasibility/environment/bundled-constraints.txt --requirement feasibility/environment/science-lock.txt
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B -m pip check
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/check_science_environment.py
& './blender-5.2.1-windows-x64/blender.exe' --background --factory-startup --disable-autoexec --python-exit-code 1 --python tools/check_science_environment.py
```

Version locking plus the install report records this experiment; this is not yet a hash-enforced, offline release installer. No changes were made to the user's preferences or Windows file associations.
