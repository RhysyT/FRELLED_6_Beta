# Stage 16 — display animation and automated image sequences

Implemented on 20 October 2026. Rhys confirms data-display and isosurface animation
and endpoint-order handling. First review refinements checked on 21 October.
Rhys also confirms normal Figures redraw speed, WholeCube axes/Auto-FOV, concise
frame printouts, Stretch, renzograms and logarithmic display interpolation.
Continued review remains open.
External Python remains authoritative. Stage 15 camera recordings, including MP4, remain
available independently.

## First review refinements — 21 October 2026

WholeCube cameras include visible main cube axes in both orthographic and
perspective Auto-FOV, even without region-owned axes. Existing camera framing
must be updated with Auto. For display animations, record the revised endpoint
displays and prepare again to put the framing into the saved package.

Captures retain the main bounding box while a WholeCube region is selected.
Normally that box is suppressed because the region selection wire replaces it
in the viewport. Capture turns off overlays, so the real box must be shown.
The worker selects its region internally, explaining missing bounding lines
even when the original viewer's region was unselected. Normal suppression is
restored after capture, and explicitly hidden axes remain hidden.

Advanced camera controls, the movie-path chooser and the native render operator
use the selected camera when available, then the last region camera, then the
scene's figure camera. The last camera reference survives save/reopen and is
checked for a surviving region. Other region operations keep their selection
requirements. Frames/s defaults to 25 without replacing explicitly saved rates.

The Figures panel previously called `recipe.read()` on every redraw. That
validates all interpolated frames, costing about 0.8 seconds per call for Rhys's
250-frame M33 test. Its output preview now reads only output/region metadata,
with one cache entry keyed by file path, modification time and size. The measured
preview averaged about 0.15 ms over 100 calls. Endpoint frame labels also cache
their parsed values. Prepare/Run still perform full validation. This measurement
describes the removed redraw work, not an interactive orbit-FPS benchmark.

Both animation tools print the filename and total time per frame. Display-worker
timings are forwarded to the original viewer's console without repeating earlier
frames. Progress labels retain their short messages. The display-frame total
includes temporary cleanup.

Turning off Show FITS hides geometry but does not explicitly free image GPU
textures. A separate worker has its own textures, so the preparation viewer may
retain a second GPU allocation. To release that process's allocations, close it
before starting a standalone render of the prepared package. Closing a viewer
that owns an active GUI-launched worker also stops that worker.

Blender's built-in Item tab has no individual close button. Clearing the active
object with `bpy.context.view_layer.objects.active = None` dismisses its object
context without closing the sidebar. It can return when an object becomes active.
The refinement panel screenshot was checked with no active object and camera
controls still available. No permanent change to native Blender panels was made.

[`refinements-2026-10-21`](../../docs/figures-stage16/refinements-2026-10-21/)
retains 18 passing refinement assertions, 86 passing Stage 14/15 regression
assertions, and selected M33 captures. The source tools are
`tools/check_stage16_refinements.py` and `tools/review_stage16_refinements.py`.
They read Rhys's named animation test viewer, use isolated preferences and
disposable output, and save/reopen a separate copy. Both Auto-FOV projections,
axis pixel visibility and state restoration, native rendering without selection,
two-frame turntable/display recordings, console text, metadata caching and camera
fallback after reopen were checked. Selected images and the panels were visually
inspected. An initial sandbox EPS-write restriction in the retained regression
suite was resolved by rerunning it with approval outside the sandbox. Earlier
refinement-harness setup errors were repaired before the final passing run.

## Logarithmic interpolation and standalone rendering — 21 October 2026

Newly prepared packages use recipe version 2. Data limits with logarithmic
display selected interpolate at equal ratios, using
`sign(a) * exp((1-t)*log(abs(a)) + t*log(abs(b)))` for endpoints with the same sign.
The opacity-range limits follow Log opacity. Independent colour-range limits
follow Log colours. Linked colour limits follow the opacity log choice. Map
minimum/maximum follow the map's Log transfer selection. Contour and surface
minimum/maximum and Factor use equal ratios when Multiply is selected.
The fixed choices are taken from the end display, as before.

Rhys selected linear interpolation when either endpoint is zero or the signs
differ. Exact endpoints and unchanged values are retained. Other controls,
including overall opacity, line thickness, RGB colours, camera and export bounds,
remain linear. Explicit per-frame numeric overrides still take precedence.
Version 1 packages retain their original linear trajectories. Use Prepare again
to apply the new interpolation to an earlier animation. No endpoint resnapshot
is needed solely to upgrade its interpolation.

FRELLED 5's `inventory/exports/AnimateDisplayButton.py` used log-space interpolation
for data limits. Its non-positive fallback added an offset but did not subtract it
after interpolation, changing the endpoints. The new implementation does not reuse
that fallback or modify the protected legacy source. Same-sign negative endpoints
interpolate using their magnitudes and retain their negative sign.

`setup.blend` is an ordinary scene snapshot. Opening it never starts rendering,
and pressing Run from its viewer would launch another worker. With the preparation
viewer closed, use the bundled ordinary Python interpreter to invoke the standalone
CLI from the installation folder. From this checkout's root in PowerShell:

```powershell
Push-Location '.\FRELLED 6'
& '..\..\blender-5.2.1-windows-x64\5.2\python\bin\python.exe' -m frelled_animation run 'C:\path\to\Animations\Example\animation.json'
Pop-Location
```

The CLI launches its worker, loads the associated setup snapshot and exits after
rendering. It uses the output location stored in the recipe. Existing output is
refused unless `--overwrite` is explicitly supplied. Closing the GUI-owned worker's
preparation viewer during rendering would stop it. The standalone CLI is owned by
its terminal process instead. No changes to Python installation, PATH, file
associations or user preferences are required.

The native Transform panel behind Item is implemented in Blender 5.2 C++ and is
not available through `bpy.types`. Its poll checks for an active object, explaining
both its reappearance and why FRELLED's Python panel filter cannot suppress it.
Blender's source explicitly documents this API limitation:
[view3d_buttons.cc](https://github.com/blender/blender/blob/blender-v5.2-release/source/blender/editors/space_view3d/view3d_buttons.cc#L2764-L2775).
There is no supported per-tab close control found. Collapsing Transform only
collapses its contents. No unsupported internal-memory workaround was introduced.

`tools/check_stage16_log_interpolation.py` passed 43 assertions, including exact
endpoints, nine equal-ratio intervals across ten frames, signed and decreasing
curves, zero/sign-change fallbacks, extreme dynamic range, independent/linked
colour choices, all four logarithmic map families, Multiply contours/surfaces,
linear controls, version 1 compatibility and numeric overrides. It also prepared
a bounded 6×10×12 FITS cube and ran the documented CLI to produce three real images
without a preparation viewer. Dimensions, changing appearance and concise frame
messages were checked. The images were visually inspected. The initial sandbox
blocked an exporter multiprocessing pipe. The approved retry passed outside it,
with isolated output and preferences. Results and frames are retained in
[`log-interpolation-2026-10-21`](../../docs/figures-stage16/log-interpolation-2026-10-21/).

## Using the panel

Open “Animate ALL THE THINGS!” in FITS Figures. Select one region with an existing
figure camera. Set “Frame”, adjust the display, and press “Set start display”.
Repeat for the end display. “Frame” records animation time. In 2D the displayed
slice is recorded separately, so animation time does not force a slice scan.

“Prepare animation” saves an independently rerunnable package under the project’s
`Animations/` directory. It contains `setup.blend`, `animation.json` and
`summary.json`. It also writes `RunStandaloneAnimation_UID_YYYY-MM-DD.txt`
directly in `Animations/`. Preparation shares existing project assets and preserves the
current blend filename. It creates no intermediate display files and does not
start rendering. The summary lists changing controls, fixed differences,
predicted export counts and map regenerations. Endpoint or animation-option
changes require preparation again. The folder button opens earlier recipes.

The ready message directs users to Run or the instructions in "Animations".
The sequence label uses a project subdirectory and filename, such as
`Movies/WholeCube_001.png`, instead of an absolute path. For output outside the
project it shows the final folder and filename. This applies before and after
rendering without adding recipe validation to panel redraws.

## Generated standalone instructions — 21 October 2026

Every successful Prepare, from the panel or scripting interface, writes a new
text file in the project's `Animations/` folder. The filename contains an eight-digit
hexadecimal UID and the local preparation date. Its commented heading records the
local time with UTC offset, JSON filename, inclusive frame bounds and changing
parameters as `[start, end]` values. Labels use volume names and GUI terminology.
Turntable azimuth and sequenced FITS filenames are included even when the saved
endpoint controls match. Explicit per-frame overrides are listed when present.

The final PowerShell block contains the actual FRELLED installation, Blender,
Blender Python and animation JSON paths. Descriptive lines start with `#`, so
users can paste either the command block or the whole file into PowerShell.
Single quotes and other PowerShell characters in paths are quoted literally.
The instructions say to close the preparation viewer first and explain how to
allow replacement of existing frames with `--overwrite`.

`frelled_animation/standalone.py` builds the text. `viewer/animation_setup.py`
finds the interpreter under the running Blender's Python prefix and writes the
file after successfully saving the recipe. Existing managed copying of
`Animations/` retains the text on Save As/Save Copy. The dated text is a record
of preparation and is not rewritten on a project move or copy. Its paths remain
editable, and a comment tells users to update them if the project or installations
move. Preparing again produces fresh instructions.

`tools/check_stage16_log_interpolation.py` passed 52 checks, including all prior
interpolation checks and executing the entire generated file in PowerShell to
render three real frames. The project path included spaces, apostrophes and a
dollar sign. Filename/date/time, executable/JSON paths, parameter endpoints,
comments, rotation and sequence summaries were checked.
`tools/check_stage16_instructions.py` and its native review passed eight more
checks for Prepare, readiness wording, idle rendering, compact paths and managed
copying with the original retained. Prepared and completion-status panel captures
were visually inspected. The completion screenshot sets the status explicitly
to review the label. The actual standalone render is covered separately.
All outputs and preferences were isolated. No broad scientific or performance
suite was rerun. Results, a generated example and panel screenshots are in
[`standalone-instructions-2026-10-21`](../../docs/figures-stage16/standalone-instructions-2026-10-21/).

“Run animation” starts a separate hidden Blender worker. The original viewer is
retained. It uses the current figure camera’s “Movie location”, including changes
made after preparation. PNG and JPEG remain image sequences. An MP4 selection
produces PNGs here, with the resolved destination displayed in the panel.
Existing target frames require confirmation. “Cancel” terminates the owned worker
and its export processes, retaining completed images. Opening a project or recipe
never starts rendering automatically.

## Animated and fixed values

Both endpoints must use the same volume identities, region and 2D/3D mode.
Volume names and list order are not identities. Every loaded volume contributes
its opacity/colour ranges, opacity, Clip alpha, RGB colour, brightness, contrast
and requested export bounds. Spectral stretch, heightfield scale and background
RGB also interpolate. Version 2 uses equal ratios for log-selected data limits
and Multiply contour/surface values, as described above. Other values remain
linear in GUI units. Integer slice positions round half values upwards.
Recording intervals are inclusive and the end frame must exceed the start.

The end-selected map family supplies the active region’s map animation. Both
snapshots retain settings for all supported families, allowing selection of the
family at the end. Integrated/peak flux, moment 1/2, integrated/peak contours,
renzograms and isosurfaces are supported. Other regions and map families remain
static. Material changes use existing appearance updates. Source or scientific
parameter changes regenerate the selected map and its legend. Manual planar-map
placement is retained, including across empty contour frames. A level with no
crossings renders an empty map rather than retaining the previous level. The
ordinary interactive generators keep their previous error/retention behaviour.

Axes styling, spectral-analysis settings, voxel maps, annotations, region
geometry and native map placement are fixed. Other discrete choices use their
end values, including colour schemes, log modes, sampling, projection, visibility,
image dimensions and multi-component mode. Spectral stretch still moves the
ordinary dependent geometry. Scientific region bounds remain meaningful when
the displayed spectral axis reaches zero.

With “Animate camera” off, the end pose and FOV remain fixed. With it on and
Frames/turn zero, managed altitude, azimuth, world-coordinate target, distance
and FOV interpolate. Azimuth uses numeric interpolation, including 0–360 degrees.
The camera control now retains an explicitly entered 360-degree endpoint.
Positive Frames/turn uses Stage 15’s frame-1 turntable phase with a fixed end
orbit, while distance and FOV may interpolate. Projection mode is fixed and both
stored FOVs are retained.

## Sources, storage and failure handling

The GUI sequences the volume active at both endpoints. Replace only the final
`_NNN` suffix in FITS filenames, retaining padding. Underscores elsewhere and
`.fits.gz`/`.fit.gz`/`.fts.gz` are supported. Scripts can supply explicit filenames
for each frame and sequences for several volumes. Preparation reads every
required header and rejects missing members, changed dimensions, incompatible
WCS calibration and mismatched volume sampling. Observation timestamps are
excluded from grid comparisons. Recorded source identities are checked again
when running and while preparing each frame.

The Analysis source follows a sequenced volume only if it was linked to that
volume’s source. A separately selected Analysis FITS remains fixed. Accepted
header overlays and spectral choices are retained. Sequence overlays use each
member’s actual header offsets and identity. Transient generation bypasses
interactive history writing, so frames do not append products to the original
project’s region histories.

Requested export bounds remain separate from the loaded scalar encoding. A
fixed source/range reuses compatible PNGs, including normal saturation outside
the encoding range. When requested ranges change, the initial encoding is reused
while it contains all effective display endpoints. Otherwise that frame’s
requested range is exported. There is no automatic encompassing-range export.

Temporary exports use an explicit policy in `viewer/jobs.py`. They never become
project bundles or shared-index entries. Blender image references and temporary
geometry are released before deleting each frame’s PNGs. Original project assets
are retained. Generated map resources remain bounded to the current frame.
Frame capture re-enters the shared clipping/visibility context after geometry
changes. This avoids binding capture effects to materials that have been replaced.

Each completed frame is staged and atomically published. A later collision,
failure or cancellation retains completed output and existing conflicting files.
Progress/result JSON and worker logs remain in disposable job directories.
Windows reader/writer sharing conflicts receive bounded atomic-publication
retries. Process-tree ownership terminates children if the launcher exits.
Abandoned-job cleanup checks the worker PID and creation time before removing
only its owned transient directories. Log/result evidence is retained.

`Animations/` is included in managed Save As/Save Copy. Recipes use project-relative
asset/output references, and scene snapshots share relative cube paths. Copying
or moving the project rebases these references. Original FITS inputs and the
FRELLED/Blender installation remain external dependencies.

## Scripting

For explicit values at every frame, start with the commented
[`examples/animate_display.py`](../examples/animate_display.py) template and
[the display-file instructions](guides/ANIMATION_DISPLAY_FILES.md). It exports readable
`PARAMETER = VALUE` files from a prepared GUI animation or a generated FITS-only
setup, applies the user's formulas, then prepares and renders a separate package.
With `SETUP_ANIMATION = None`, the template creates a WholeCube region and camera
from the specified FITS file. It saves/reuses a setup package between write/render
runs and rejects reuse after startup settings or the input change. Direct rendering
of independently supplied files can also create its setup on the first run.
Flat JSON files are supported. This uses the existing preparation code, numeric
overrides and rendering worker.
The GUI animation path is unchanged.

The bounded custom-file check passed 45 assertions. It covers text/JSON round
trips, every numeric map family, multiple volumes, camera policies, invalid
inputs and the actual template. Three real frames used explicit FITS opacity
and regenerated isosurfaces at the supplied levels. A copied package rendered
another frame after the original input files were edited. Selected images were
inspected. [Evidence and limits](../../docs/figures-stage16/display-files-2026-10-21/README.md).

The FITS-only template check passed 27 assertions and rendered eight frames,
including default-output JPEGs, direct JSON inputs with 2D/map setup, and the
prepared-GUI route on a project copy. Generated setup reuse, settings/source
change rejection, numeric values, fixed choices and source preservation were
checked. Selected outputs were inspected.
[Evidence](../../docs/figures-stage16/fits-only-template-2026-10-21/README.md).

The earlier endpoint example is retained as
[`examples/animate_display_endpoints.py`](../examples/animate_display_endpoints.py).
Its initial assignments select inputs, frames, endpoint values, camera and output.
The standard-library-only `frelled_animation` package exposes:

```python
from frelled_animation import prepare, run, cancel, validate

package = prepare(config, project / 'Animations' / 'Example')
job = run(package, overwrite=False)
result = job.wait()
# cancel(job) stops a running job.
```

Supply `fits` to build from the maintained empty template, or `viewer` for an
existing saved viewer. New configurations create a WholeCube region/camera when
needed. `project`, `image`, `camera`, `product`, `start`, `end`, `sequences`,
`overrides` and `output` configure the setup. Endpoint `display` and `export`
refer to the active volume. `volumes` accepts stable volume IDs, or `active`.
Endpoint `map`, `camera`, `global`, `slice`, `projection` and `frame` supply the
corresponding controls. Global values are `spectral_stretch`, `height_scale` and
`background`. Camera targets use the GUI’s Blender world coordinates.

`overrides` maps frame numbers, written as JSON keys, to explicit numeric values.
It supports `volumes` (with `display`/`export`), `camera`, `global`, `map` and
`slice`. This allows nonlinear trajectories without a new interpolation system.
Discrete choices remain fixed. `run(..., interval=(first, last))` records a
subset without changing the original interpolation endpoints. Automatic resume
is not implemented. Keep the returned job handle alive through completion.

From the installation, or with it on `PYTHONPATH`:

```text
python -m frelled_animation prepare config.json C:/Simulations/Results/Animations/Example
python -m frelled_animation validate C:/Simulations/Results/Animations/Example
python -m frelled_animation run C:/Simulations/Results/Animations/Example --start 20 --end 40
```

The CLI returns JSON and exit codes 0 (success), 1 (failure), or 2 (cancellation).
Overwrite is refused unless `--overwrite` is supplied. `FRELLED_BLENDER` selects
an alternative executable. The worker uses an isolated configuration with
preference autosaving disabled. Only that isolated configuration is initialized
to suppress first-run dialogs. Current execution uses Windows process ownership
and a graphics-capable Blender session. It is not a displayless background
renderer. Long production sequences and other operating systems remain untested.

## Validation

Retained summaries and selected images are in
[`docs/figures-stage16`](../../docs/figures-stage16/). Disposable projects and
complete worker logs use `viewer/work_paths.py`.

- `tools/check_stage16_animation.py`: 17 checks. Actual PNG sequences from a
  new FITS configuration, endpoints, dimensions, zero-export display changes,
  numbered FITS changes, temporary cleanup, no published animation bundles,
  overwrite refusal, remaining intervals, validation-only and changing surfaces.
- `tools/review_stage16_animation.py`: 66 assertions in the extended run. All
  eight map families, placement, empty maps, zero stretch, camera mathematics,
  independent slices/JPEG numbering, changed export ranges, linked/independent
  Analysis FITS, header overlays, grid rejection, timestamps, native endpoint/
  preparation controls, Save Copy, multiple volumes/components and registration.
- `tools/check_stage16_extended.py` and its panel review: external saved-viewer
  preparation, native panel screenshots and Run/Cancel, cancellation after output,
  process termination, missing members and an injected mid-run output conflict.
- `tools/check_stage16_cancellation.py`: copied/moved package rendering, stopping
  actual export and scientific-generation stages, asset preservation and abandoned
  job cleanup. The scientific cancellation fixture is a bounded 64³ synthetic cube.
- Retained Stage 14 integration/GPU checks passed 18/21 assertions and Stage 15
  integration/GPU checks passed 30/17. These include supplied M33 maps, native
  browsers, PNG/JPEG/EPS output, camera state restoration and MP4 encode/decode.

Selected output frames and the new panel were visually inspected. Early development
failures are resolved in the checked runs. No broad scientific-parity, provider,
large-cube performance or long-sequence stress suite was run. Help remains a
PLACEHOLDER for Rhys. Normal-viewer acceptance is pending.
