# Stage 1 — dependency inventory

Observed 15 November 2026. Authoritative recorded metadata is in
[environment.json](environment.json). The inventory uses runtime source imports,
not the entire installed environment as a release requirement.

## Direct runtime dependencies

| Distribution | Installed version | Existing use |
| --- | --- | --- |
| NumPy | 2.3.4 | Arrays throughout the scientific/display pipeline. Present in Blender's development Python. |
| Astropy | 8.0.1 | FITS, WCS, coordinates, units and tables. |
| astropy-healpix | 2.0.1 | Survey HiPS reprojection. Preserve the accepted Stage 31 dependency. |
| SciPy | 1.18.1 | Fitting, interpolation and image/scientific operations. |
| scikit-image | 0.26.0 | Contours and surface extraction. |
| Pillow | 12.3.0 | Slice images and image loading/validation. |
| Matplotlib | 3.11.1 | Scientific plots, colour maps and graphical spectrum canvas. |
| parmap | 1.7.0 | External slice export orchestration. |
| PySide6 | 6.11.2 | Separate-process graphical spectrum window. Lazy feature import, but required to preserve that feature in the full release. |

There are **nine** direct distribution roots, including NumPy. OpenImageIO is a
tenth external import supplied through the Blender installation rather than a
PyPI distribution in this environment. It reports **3.1.13.1** and is used to write
and validate EXR32 images. A PyPI-only freeze would miss it. Confirm its presence
in the clean target Blender builds rather than automatically introducing another
OpenImageIO wheel and native-library stack.

`bpy`, `bmesh`, `mathutils`, `gpu`, `gpu_extras`, `blf`, `bpy_extras`, `addon_utils`
and `bl_ui` are Blender-provided modules. Do not substitute the separate PyPI `bpy`
distribution. `viewport_vr_preview` is an optional Blender VR add-on, available in
the current installation. Native XR/headset support is not established for other
platforms by its import availability.

## Conservative transitive closure

The following additional packages bring the conservative closure to **27**:

| Distribution | Observed pin |
| --- | --- |
| astropy-iers-data | 0.2026.8.31.0.57.9 |
| contourpy | 1.3.3 |
| cycler | 0.12.1 |
| fonttools | 4.64.0 |
| imageio | 2.37.4 |
| kiwisolver | 1.5.1 |
| lazy-loader | 0.5 |
| networkx | 3.6.1 |
| packaging | 25.0 |
| pyerfa | 2.0.1.5 |
| pyparsing | 3.3.2 |
| PySide6-Addons | 6.11.2 |
| PySide6-Essentials | 6.11.2 |
| python-dateutil | 2.9.0.post0 |
| PyYAML | 6.0.3 |
| shiboken6 | 6.11.2 |
| six | 1.17.0 |
| tifffile | 2026.8.23 |

The closure includes only applicable declared runtime requirements. Documentation,
test and arbitrary optional extras are not activated. No declared version
constraint conflict was found with the observed pins. Python/OS markers were
evaluated for all three proposed targets using Python 3.13.13.

NumPy's observed distribution has an `INSTALLER=pip` marker. That does not establish
whether it was changed after extracting Blender. Earlier environment evidence
calls it bundled, but this audit labels **2.3.4 as the working baseline**, not a
freshly verified stock-build version. Stage 2 should compare clean stock libraries
before deciding which wheels must actually be included.

For wheel availability, the audit accepts applicable CPython stable-ABI (`abi3`)
wheels as well as CPython 3.13-specific and pure-Python wheels. An Astropy filename
containing `cp311-abi3` is therefore not automatically a Python 3.13 mismatch.
Retained matches exclude yanked files and check `Requires-Python`. These metadata
checks are not native loading tests.

## Installed packages outside the runtime closure

- **h5py 3.16.0:** used by the developer GADGET snapshot converter and particle
  checks. The normal viewer reads FITS/text particle tables and images, not HDF5
  directly. Both converter and dependency can belong in the developer package.
  This does not remove a viewer feature. Its matching wheels were recorded as
  optional inventory, not added to the runtime pins.
- **spectral-cube 0.6.7:** used by the historical science-environment check. The
  maintained application implements its scientific operations without importing
  it. Its CASA/Dask/radio-beam/joblib/tqdm dependency tree is not a runtime shipping
  requirement merely because it is installed. The root's wheel metadata was
  recorded, but its developer closure was not cross-platform validated here.
- **Requests and related HTTP packages:** installed, but the surveyed runtime
  uses standard-library `urllib`, `ssl` and HTTP modules. No Requests import was
  found in the maintained runtime/example scan.
- **pip, setuptools, Cython, Meson, autopep8 and related tooling:** retain as
  environment/developer metadata where useful. They are not all needed in the
  user ZIP. The inventory does not remove or alter any installed package.

## Resource and integration requirements

The user package needs more than `.py` files: the viewer template, 33 Markdown
help pages under `FRELLED 6/docs/help`, the catalogue HTML template and display JS,
plus retained animation entry points and appropriate user examples. Resolve these
relative to installed package resources. The Matplotlib wheel supplies the
DejaVu Sans font used by the Qt window. Preserve wheel data/plugin directories
and third-party notices, rather than copying only importable Python files.

The full Qt metapackage is a conservative inventory choice. A smaller Stage 2
candidate can use Essentials and shiboken **6.11.2**, while omitting both Addons
and the metapackage that requires it. That changes the dependency root list and
must be checked using actual plotting, file dialogs and application shutdown.
No pruning or repacking of upstream wheel contents is proposed.

The installed distribution list is a record, not a licence audit. Official
extension eligibility, code/resource notices and redistribution terms remain
Stage 4/5 work before an external release.
