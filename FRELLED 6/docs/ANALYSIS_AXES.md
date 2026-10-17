# FITS Analysis and coordinate axes — Stage 5

Implemented 15 September 2026. Numerical, lifecycle and visual checks are recorded below; Stage 5 and its final refinements were accepted by Rhys on 16 September 2026. The external viewer source changes on restart; the empty development master and supplied data were not modified.

## Using the controls

Open **FITS Analysis**. Its Files panel selects the single source for Analysis operations. Explicitly selecting or editing the main Display path copies it here. Analysis edits, internal Display restoration, mode changes and volume-list selection preserve the independence in the other direction. The Analysis header determines the box dimensions, even when they differ from Display; the panel reports that difference. There is no second Show FITS control.

Successful main imports, Auto import and Quick preview generate axes. **Load data** with every export/import projection disabled draws axes without an image worker. Existing saved viewers without axes can use **Redraw**. File, rest-frequency, celestial-system and spectral-convention edits wait for Redraw. **Hide**, **Label size** and spectral stretch are live. In both modes, the axes layout is chosen on Load/Redraw and stays fixed during orbiting. Data projection switching remains independent; only the nearest-declination RA boundary in 2D XZ updates with slice changes. Axes visibility is independent of the data. Both modes retain the whole-cube box; slice playback and heightfields do not move it.

The presets supply HI 1420.40575 MHz, CO(1–0) 115.27120180 GHz and CO(2–1) 230.53800000 GHz. Splatalogue opens the default browser and returns to the previous selector value. A file's header fills the editable rest value when available; typing or choosing a preset controls subsequent conversions. Input must be a positive finite frequency with units. Frequency output follows those units.

| Spectral choice | Output |
| --- | --- |
| Default | Native quantity and convention; velocity displayed in km/s |
| FELO | Optical velocity, km/s |
| VELO | Radio velocity, km/s; this UI alias does not dictate interpretation of FITS CTYPE=VELO |
| FREQ | Frequency |
| Relativistic | Relativistic Doppler velocity, km/s |
| Redshift | Dimensionless rest-frequency/observed-frequency minus one |
| Pixels | All three axes use zero-based pixel/channel values |

Native celestial coordinates preserve the header frame/equinox. Equatorial means ICRS; Galactic means longitude/latitude. Sexagesimal labels use colons, with signed declination. FK5 epoch 2000 and ICRS titles use `[J2000]` as the requested display shorthand; ICRS calculations retain their true frame. Other frames remain identified. Spectral titles contain only the quantity and units, e.g. `Optical velocity [km/s]`. These are coordinate conversions, not data reprojection, observer-frame corrections or cosmological calculations.

## Implementation and coordinate contract

- `viewer/analysis.py`: separate `Scene.frelled_analysis` properties, panels, file synchronisation, source defaults and transactional redraw. Analysis settings are outside Display appearance banks and Auto import's reset. Internal Display path restoration uses a guarded setter.
- `viewer/coordinates.py`: header-only source/HDU selection, singleton-axis mapping, Astropy/WCSLIB interpretation, spectral conversion and independent edge intersections. `build_model(path, rest, convention, sky)` returns JSON-compatible titles, warnings, source identity, dimensions and three projection models containing edge/tick values and unstretched anchors. No Blender API is used in these calculations.
- `viewer/axes.py`: a separately owned collection of batched bevelled line curves and a reusable text-object pool. Cached models/geometry are saved in the blend. Redraw constructs a replacement before swapping; it preserves unrelated selection and maps selected axes to their replacement objects.
- UI, jobs, modes, geometry and runtime integrate import completion, stretch, projection/orientation, save/reopen and render handling. Registration and cleanup are repeatable. Export/cache encoding and supplied FITS files are unchanged.

FITS sample indices are zero based. Existing data coordinates `(x,y,k)` map to Blender as follows, with stretch `s`:

| Display projection | Blender sample position |
| --- | --- |
| XY | `(x+.5, k*s, y+.5)` |
| XZ | `(x+.5, (k+.5)*s, y)` |
| ZY | `(x, (k+.5)*s, y+.5)` |

The box retains corner bounds 0 to each Analysis dimension. These mappings distinguish in-image pixel centres from perpendicular slice positions. Sparse playback retains original indices. The actual Display projection chooses the scientific mapping; the viewing direction separately chooses fixed principal-view text orientations. Thus side views remain labelled after a single-projection Quick preview. Native Bottom orientation is explicitly handled. Labels do not continuously billboard.

Each edge has its own WCS range and crossings. Longitude is unwrapped on finite segments; batched adaptive samples bracket crossings for a bounded Brent solve. Separable spectral axes use direct inversion; coupled axes use edge solving. Coordinate assignment follows the local celestial orientation, including rotated matrices. Comparable edges share sensible tick spacing without sharing tick positions or assuming identical endpoint ranges. Discontinuous/nonfinite crossings are omitted. Requested positional accuracy is 0.001 original pixel.

Native velocities are decoded using the header's original rest value; the editable rest value defines requested output conversion. A missing required rest value is supplied to an **in-memory header copy before WCS construction**, which is necessary for legacy nonlinear FELO headers. The original header/data remain unchanged. Full CD/PC matrices and singleton pixel coordinates are retained.

Stretch changes positions, never WCS values, object scales or source data. Font size, tick length and line thickness remain independent of stretch. At zero stretch, spectral ticks and labels are hidden and return when stretch becomes positive. Repeated stationary updates skip writes.

## Failure behaviour and limits

Bad paths or frequency input retain the previous axes with a panel error; titles remain unchanged. A failed axes redraw cannot undo a successful Display import. Missing/unrecognised coordinate systems fall back to explicitly named pixel axes, preserving an independently usable sky or spectral WCS where possible. Saved axes can be reopened and stretched while their source FITS is missing.

No per-volume axes, regridding, alternate-HDU UI, regions, navigation, figure styling, camera animation system or release benchmark was added. Unusual WCS projection domains can leave some boundary crossings unavailable. Label size is user controlled; extreme sizes, very compressed spectral extents and arbitrary oblique views can still cause overlap. Viewport text follows the existing viewer's primary/largest viewport convention, not independently oriented text for every simultaneous viewport. Wider scientific-header coverage and natural mouse-performance testing remain release/user checks.

## Checks actually run

### Refinements — 16 September 2026

Rhys accepted the initial spatial coordinates, stretch behaviour and line thickness. Requested refinements live in `axes.py`, `analysis.py`, `coordinates.py` and the axes-only branch of `jobs.py`.

- Horizontal titles appear below and vertical titles at the left, once each; numerical labels retain both sides. FK5 J2000 and spectral titles use the shorter formats above.
- Both modes save their layout on Load/Redraw. Orbit, pan, zoom and data projection changes do not reposition their axes; XZ RA ticks and labels use only the low/high declination boundary nearest the displayed original slice index (including sparse-index mapping). The box stays whole-cube.
- Redraw checks resolved source path, size/mtime, model version, rest frequency, convention and sky system. Unchanged science reuses the model and objects; an unchanged layout skips geometry work too. A changed file/settings rebuilds through the existing transaction. Pending UI edits do not annotate or move previous axes.
- No enabled export/import projections means an axes-only Load, without a worker or cache export. It uses the independently selected Analysis file, as ordinary axes generation does.

`tools/check_axes_refinements.py` uses **M33 only**. `work/viewer-checks/axes-refinements/checks.json` records successful axes-only loading (even with image bounds unsuitable for export), colon/signed labels, exact titles/title sides, pending-edit immutability, cached orientation redraw/object reuse, unchanged redraw without geometry work, convention invalidation, stretch without WCS, both nearest-RA boundary choices, and restoration from saved scene properties after clearing session caches. This last check is not a full save/reopen lifecycle repeat. With geometry-writing/layout/WCS entry points replaced by failing sentinels, 300 simulated 3D orbit callbacks took approximately 6 ms total and left every axes object unchanged. This is a CPU callback check, **not interactive FPS** or a diagnosis of all zoom/pan costs.

The front, low-declination XZ and high-declination XZ Eevee renders were inspected. Initial high-frame render attempts omitted annotations despite correct source objects; the test harness needed `frame_set` and an explicit dependency-graph update before rendering. The corrected high-frame image includes all expected annotations. No related viewer fix was needed. The disposable `review.blend` contains axes only. No GUI/preferences changes, non-M33 tests or broad benchmark repeat were performed. Restart and assess natural navigation next.

### Follow-up: button enablement, fixed 2D layout and pixel titles

The first refinement pass missed the Main panel's independent row-disable condition. Its backend axes-only checks passed but did not establish that the button was usable. `ui.py` now leaves the Load row enabled with all projections off; the operator's existing busy/render checks remain. Both modes use the saved axes layout until Load/Redraw. For an XZ layout, nearest-boundary RA changes still follow the original declination slice index; when another projection is active, use the remembered XZ frame instead of the other projection's timeline. Pixel titles are `X [pixels]`, `Y [pixels]`, `Z [pixels]`, including fallback axes. Model version 3 refreshes saved titles on Redraw.

The updated `tools/check_axes_refinements.py --checks-only` passed on M33 in Blender 5.2.1. Evidence: `work/viewer-checks/axes-refinements-followup/checks.json`. It calls the Main panel draw with a recording layout and verifies the Load row's inherited enabled state, then executes the real Blender Load operator with all projection toggles off. It also checks unchanged 2D objects across XY/ZY/XZ orbit updates with geometry/WCS entry points forbidden, explicit Redraw reorientation, both RA boundaries, sparse M33 endpoint indices and remembered XZ-frame isolation, and exact pixel titles. Existing 3D/cache/stretch tests also passed. A test-script syntax typo was corrected before the successful run. No GUI interaction, new render or FPS check was run for this follow-up; restart and user acceptance remain next.

### Tooltip and equatorial-label polish

Analysis file, preset dropdown, Redraw and sky-coordinate tooltips use Rhys's requested wording. Property descriptions provide the general tooltip text and existing enum descriptions remain separate detail lines; Native now says “Preserve the celestial frame and equinox used in the header”. Successful axes status omits the FITS filename. ICRS (including the Equatorial option) displays RA/Dec [J2000] without changing the ICRS conversion. Model version 4 invalidates cached older titles on the next Redraw. ICRS and FK5 J2000 differ by tens of milliarcseconds; this is a display convention, not an assertion of frame identity ([Astropy ICRS documentation](https://docs.astropy.org/en/stable/api/astropy.coordinates.ICRS.html)).

A bounded background Blender registration and M33 ICRS redraw confirmed tooltip metadata, `Axes: RA [J2000]; Dec [J2000]; Optical velocity [km/s]` and the retained `ICRS` model setting. No GUI hover check or broad regression run was needed for this wording pass.

### Initial Stage 5 evidence (before refinements)

Evidence directory: `work/viewer-checks/analysis-axes/`. The checked Blender is the project-local 5.2.1 LTS; Astropy is 8.0.1.

**Numerical — `tools/check_analysis_science.py`, `science/checks.json`:** M33 native optical and NGC2903 native radio; all six physical spectral outputs and inverse channel mapping; distinct header/output rest values; missing-rest FELO initialisation and unchanged source; ICRS/Galactic transformations against independent Astropy coordinates; independent opposite-edge positions/ranges; longitude wrap, negative declination, 0/35/90-degree rotations, CD matrices, coupled spectral axes, singular boundaries, all-pixel and partial-WCS fallback, singleton dimensions, ambiguous HDU rejection and invalid input. Both supplied-cube maximum inferred pixel residuals are below 3e-9 pixel. Model-only construction was about 0.22–0.26 seconds for all three projections; this excludes Blender drawing/startup.

**Lifecycle — `tools/check_analysis_blender.py`, `blender/checks.json`:** real tiny FITS workers, Auto import settings isolation, Analysis dimensions independent of Display, both viewing modes and projection sides, fixed resource counts, no scientific calls during stretch/playback, Hide/Show FITS independence, pending/error state, injected geometry/activation rollback, successful import despite missing Analysis source, volume-selection isolation, presets/repeated Splatalogue action (browser call intercepted), repeated redraw, saved-model reopening with the task-owned source temporarily absent, registration and selection preservation. Test FITS files/caches are task-owned; reference data were not renamed or modified.

**Rendering — `tools/check_analysis_render.py`, `blender/render-checks.json`:** final white axes and text rendered with Eevee for all six native principal views plus an oblique view. Numerical text bases are checked against native Blender view orientations; saved-image pixel checks confirm visible box edges in all six views. Selected axes survive redraw. Single-projection scientific mapping is preserved while text orientations change. M33 stretch updates take roughly 4–5 ms in the recorded background run with unchanged objects/datablocks and no header/model reads. These are CPU callback timings, not interactive FPS guarantees.

**Actual UI — `tools/check_analysis_gui.py`, `gui/checks.json`:** M33 cached display, new Analysis tab, native/oblique/Galactic screenshots, actual Redraw operator, Hide and Label size, and unchanged science during stretch. Final tests assert an explicit isolated config path and disable preference autosaving. The generated review blend is `gui/M33-analysis-viewer.blend`; ordinary use should restart the existing launcher.

### Corrections and test incidents

- The first independent-range assertion incorrectly expected M33's opposite edges to require different tick *values*. Their positions differ, but those ranges happen to contain the same chosen values. A rotated fixture now tests differing value sets separately.
- Injected drawing failure exposed a second attempt through the failed geometry path during rollback; preserving the old update signature fixed recovery.
- The initial registration test retained a Python wrapper for a PropertyGroup whose RNA type had been unregistered, causing a native Blender crash. The test reacquires the wrappers after registration; the corrected lifecycle run passed.
- Initial renders used subpixel line widths and poorly positioned long titles; thickness/label sizing and side-title orientation were refined. Test cameras initially clipped the far half of the box and used an incorrect local-up axis; the final renderer uses adequate clipping and Blender's native view quaternions.
- A reduced image preview appeared to omit lines/text from one final view. Full-resolution inspection and independent PNG pixel counts showed the saved render was intact. The render check now samples every projected box edge directly from each saved PNG. Curve writes explicitly tag their datablock; render completion restores the viewport orientation without forcing unchanged line geometry to rebuild.
- The first GUI attempt used a nonexistent `BLENDER_USER_RESOURCES` directory and Blender wrote a preferences file into its normal config path. Its creation/write timestamps matched the run; the unchanged file was moved, with filesystem approval and a SHA256 guard, to `gui/unexpected-test-userpref.blend`. The normal file path was checked absent afterwards. Final GUI runs use a pre-created explicit `BLENDER_USER_CONFIG`, assert that path, disable autosave and keep splash settings in that test config only. There was no pre-run hash of a normal preferences file, so its prior contents cannot be independently audited from this task.
