# Sharp GPU particles, switching and mixed displays

24 October 2026. Follow-up to the [first particle study](../README.md).
All work remains isolated from the maintained FRELLED viewer, templates, launchers
and science code. Rhys accepts **one million logical particles as the internal
test ceiling**, prioritises responsive SPH display, and regards n-body/FITS
coexistence as more important than SPH/FITS coexistence. This report supplies
evidence for planning; it does not authorise integration.

## Try the demos

Double-click any of these. They share the same controls and start in different
representations:

- [Fast points](../../../tools/Open_Phase4_Fast_Points.cmd): starts with sharp GPU discs.
- [Switching](../../../tools/Open_Phase4_Switching.cmd): starts with both alternatives prepared, refreshing the hidden representation when selected.
- [Mixed](../../../tools/Open_Phase4_Mixed.cmd): starts with equal native-star and GPU-soft-gas components.

The **Tool** tab of the N sidebar contains **Isolated particle experiment**.
Choose 100,000 or 1,000,000 particles, change representation, pause animation or
choose a switching policy. MMB orbits; the wheel zooms. All six representations
are available from every launcher, including native + sharp GPU particles.
The mixed count is the **total**, split equally between native and GPU components.

These are standalone disposable experiments. The shared launcher regenerates the
first study's eight external snapshots per count when missing (about 284 MB total).
It uses the adjacent Blender installation, or `FRELLED_BLENDER`, and
`%TEMP%\FRELLED-phase4` unless `FRELLED_WORK_DIR` is supplied. Only the experiment's
isolated Blender configuration is used. Close its window normally when finished.
Optional first argument on each small launcher is `1000000` to start at a million.
The demo timer is throttled; its apparent speed should not be substituted for the
benchmark numbers below. The displayed switch time is CPU work only, excluding
the first redraw and any separate preparation operation.

![Interactive particle controls](demo-points.png)

## Sharp particles work with the fast rectangle renderer

The shader now supports three styles using the same uploaded data and rectangle:

1. Sharp, opaque discs with fixed diameter in screen pixels (3 pixels by default).
2. Sharp discs with a uniform radius in world units (0.012, matching the native test radius).
3. Soft additive discs with the individual radii supplied by the snapshot.

Sharp discs discard fragments outside the circle, disable blending and write
depth. The nearest particle therefore wins regardless of particle input order.
Both colour-by-property and uniform component colours were exercised. These are
flat discs at particle-centre depth, not sphere surfaces. Native Eevee points
remain faceted solids, so enlarged shapes and their exact surface occlusion differ.

Sparse image checks measured three 64-pixel discs at exactly 64 pixels each.
Doubling the zoom left those fixed-pixel discs unchanged, while world-size discs
grew from 60/59/60 to 120/119/120 pixels. Reversing near/far input order preserved
the nearer colour. Mixed native/GPU centre-depth tests also passed.
See [summary and pixel checks](summary.json), [input-order image](hard-depth-order.png),
[mixed centre-depth image](mixed-hard-native-depth.png).

## Continuous playback

Blender 5.2.1 LTS, NVIDIA RTX 2060, OpenGL. Benchmark window 1400 × 1000, viewport
approximately 1147 × 851, Rendered Eevee, 16 viewport samples. One second warm-up
and five seconds measured per case. Each update reads an external uncompressed
float32 snapshot from the warm OS file cache. `POST_PIXEL` counts distinct updated
states drawn by normal viewport redraws, without forced-redraw operators in the
measurement interval. This is not physical monitor scanout or cold-storage speed.

| Representation | 100k total | 1m total |
|---|---:|---:|
| GPU sharp discs, fixed pixels | 59.9 fps | 26.3 fps |
| GPU sharp discs, world radius | 60.0 fps | 26.4 fps |
| GPU soft discs | 60.0 fps | 26.5 fps |
| Native points | 52.6 fps | 15.0 fps |
| 50% native + 50% GPU soft | 51.7 fps | 15.2 fps |
| 10% native + 90% GPU soft | 53.1 fps | 12.6 fps |
| 50% native + 50% GPU sharp | 47.2 fps | 11.8 fps |
| GPU sharp, hidden native kept current | 56.2 fps | 13.9 fps |

[Primary benchmark](round2.json), [additional mixed-sharp benchmark](round2-extra.json),
[derived summary](summary.json). These are short runs on one computer, not
supported-capacity promises. At 100k, several cases reach approximately 60 Hz;
the results do not establish their unconstrained maximum throughput.

At one million the sharp/soft distinction barely affected standalone throughput.
That supports using the fast rectangle pipeline for n-body viewing as well as
SPH-style appearance. It does not establish which individual Blender subsystem
accounts for the native overhead. Native points also use the GPU: the difference
is the full rendering/update path, not CPU rendering versus GPU rendering.

The mixed cases include per-frame component splitting, assigning two uniform
component colours, native attribute updates, GPU texture uploads and drawing.
The native fraction is not a linear predictor of speed. Neither mixing more GPU
particles nor using sharp discs necessarily made these combined cases faster.
There is no measured optimisation of that behaviour yet.

![Native stars and soft GPU gas, 100k total](play-mixed.png)

## Changing representations

All switch tests use the current snapshot already held in RAM. The source advances
before each switch, so a retained but inactive representation really is stale.
Numbers below include CPU switching work **plus the first forced viewport redraw**.
They are medians of four transitions in each direction. Repeated tests have warm
shader/driver caches. File loading and Blender startup are excluded.

| Policy at one million particles | GPU → native | Native → GPU |
|---|---:|---:|
| Build on demand, discard inactive | 56.1 ms | 36.0 ms |
| Retain both, refresh on selection | 48.9 ms | 27.1 ms |
| Retain and update both every frame | 27.4 ms | 12.6 ms |

At 100k, all three policies took approximately 16.6–17.0 ms including the redraw;
the display cadence largely masks their small CPU differences. The raw CPU/draw
split is retained in [the summary](summary.json).

Changing GPU sharp ↔ GPU soft retained exactly the same textures and shader.
Only display uniforms and blending/depth state changed. CPU switching was very
small; the complete request plus first redraw took about **16.5–16.9 ms** at one
million, without any need to prepare a second representation.

First use is different from repeated switching. In fresh Blender processes at
one million, the first switch to native took **244.5 ms** (70.0 ms CPU, 174.5 ms
first redraw). First switch from native to GPU took **45.3 ms**. These are single
first-use observations, not statistical bounds or genuinely cold driver-cache
tests. [Native](initial-native.json), [GPU](initial-gpu_points.json).

Explicit preparation creates and renders both paths. It took about **116 ms**
in the already-warm million-particle benchmark and **272 ms** in a fresh process.
The latter measured the preparation itself; the enclosing check adds one further
redraw. [Fresh preparation](initial-prepare.json).

Preparation shifts work earlier; it cannot eliminate the cost of loading a new
simulation snapshot or refreshing a hidden representation. Keeping both updated
eliminates that refresh at selection time, but the million-particle GPU playback
rate fell from **26.3 to 13.9 fps**. That is too large a cost to recommend as a
default merely to save a few tens of milliseconds during occasional switching.

## Memory requirements

The GPU buffers use two RGBA32F textures: approximately **32 MB per million
particles**, with row padding, apart from driver overhead. Sharp and soft styles
share them and do not require another particle allocation.

Keeping the native alternative resident adds its attributes, evaluated/render
resources and possible driver caches. In the fresh preparation test the process
working set increased by approximately **80 MiB**, and Windows private committed
memory by approximately **256 MiB**. Those are whole-process observations, not
isolated native-array sizes or VRAM measurements. They include first-use resources.
The in-process warm benchmark showed smaller deltas because allocators and caches
could reuse memory. Raw before/after readings are retained.

There is one current external snapshot, not an in-process cache of all simulation
frames. Preparing both represents the same logical particles twice in display
memory. It never means two million distinct particles were used in a test.

## Mixed displays and transparency

Both native + GPU-sharp and native + GPU-soft displays were exercised, including
normal animation and near/far occlusion. Native and hard GPU particles correctly
hide farther particle centres in the sparse checks. Native solids can extend
outside a circular GPU footprint and vice versa, so matching their centres is not
the same as matching their enlarged silhouettes.

A second sparse scene has native stars above GPU halos, each with particles in
front of and behind a transparent red plane and an opaque green plane. Native
stars retain the expected transparent-plane attenuation. GPU halos retain the
known limitation: they are added over a transparent plane, including when behind
it. Both respect the opaque occluder. Thus adding GPU gas did not break the native
points' useful transparency behaviour. [Mixed transparency image](mixed-transparency.png).
These planes are diagnostic surrogates, not an actual FRELLED FITS integration.

The custom path still does not automatically enter normal camera renders,
selection/picking, scientific colour management or FRELLED figure capture. Soft
profiles remain visual kernels rather than normalised SPH projection. Those
limitations from the first report remain in force.

## Implications for a strategic plan

- Treat sharp/soft appearance as styles of **one fast GPU renderer** sharing
  position/radius/colour buffers.
- Retain a **native representation** for FITS transparency and normal Blender
  rendering. Build it on demand or optionally prepare it when frequent switching
  is expected. Refresh it on selection rather than every animation frame by default.
- Allow representation choice **per component**, with a shared current snapshot
  and time. Mixed native stars and GPU gas are viable, with an observable
  performance cost at high total counts.
- Keep one million as the test ceiling. Start integration acceptance checks at
  100k, where the tested combinations remained responsive. Avoid treating the
  five-second results as long-sequence validation.

These are proposed directions. No integration changes have been made.

## Validation and reproduction

Sources: [experiment](../../../tools/phase4_round2.py),
[analysis](../../../tools/phase4_round2_analyse.py),
[shared launcher](../../../tools/Open_Phase4_Round2.cmd).
The experiment reuses the first study's isolated path/fixture helpers. Normal
user preferences are not saved. Selection outlines remain enabled, and native
objects remain selectable.

The benchmark completed at 100k and 1m. Screenshot checks verified depth order,
pixel/world size behaviour and mixed centre depths. All three actual `.cmd`
launchers were exercised with `100000 --smoke`, using the same operators and
property callbacks as their buttons. The switching smoke check also changed to
one million particles, entered/exited a mixed display, and verified that retained
full-size alternatives were restored. GUI screenshots were inspected.

An initial shader exceeded the portable push-constant size. Settings were packed
into three vectors plus the view matrix (112 bytes), and affected benchmarks were
rerun without the warning. An initial demo attempted to assign Blender's read-only
active-sidebar-category property; that was removed. The final controls use the
existing Tool category and all launchers were rerun. The first failed startup log
is retained as [debugging evidence](demo-startup-failure.log).

To rerun, create the isolated config and first-study fixtures as described in the
[first report](../README.md). Run `phase4_round2.py -- --benchmark` in GUI Blender,
then `--benchmark --extra-only` for mixed-sharp cases. Fresh-process measurements
use `--count 1000000 --initial-switch NATIVE`, `GPU_POINTS`, or `PREPARE`.
Run the analysis script with the output folder as its argument. Disposable outputs
are under `phase4-particles-round2` within `FRELLED_WORK_DIR`.

Only this Windows/OpenGL/NVIDIA configuration was tested. Long sequences, actual
FITS coexistence, other backends/hardware, export and real particle files remain
outside these tests.
