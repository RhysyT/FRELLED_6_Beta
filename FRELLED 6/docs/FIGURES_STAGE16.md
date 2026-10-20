# Stage 16 — display animation and automated image sequences

Implemented on 20 October 2026. Awaiting Rhys’s normal-viewer review. External
Python remains authoritative. Stage 15 camera recordings, including MP4, remain
available independently.

## Using the panel

Open “Animate ALL THE THINGS!” in FITS Figures. Select one region with an existing
figure camera. Set “Frame”, adjust the display, and press “Set start display”.
Repeat for the end display. “Frame” records animation time. In 2D the displayed
slice is recorded separately, so animation time does not force a slice scan.

“Prepare animation” saves an independently rerunnable package under the project’s
`Animations/` directory. It contains `setup.blend`, `animation.json` and
`summary.json`. Preparation shares existing project assets and preserves the
current blend filename. It creates no intermediate display files and does not
start rendering. The summary lists changing controls, fixed differences,
predicted export counts and map regenerations. Endpoint or animation-option
changes require preparation again. The folder button opens earlier recipes.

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
RGB also interpolate. Values interpolate linearly in GUI units even with
logarithmic display enabled. Integer slice positions round half values upwards.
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

Start with [`examples/animate_display.py`](../examples/animate_display.py).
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
