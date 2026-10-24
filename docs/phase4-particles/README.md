# Phase 4: particle feasibility

24 October 2026. **Investigation only. No maintained FRELLED viewer, template,
launcher, help, storage or science code was changed.** Synthetic data and isolated
Blender configurations were used. No simulation input from Rhys is needed yet.

The [follow-up study](round2/README.md) tests sharp GPU discs, prepared/unprepared
switching, mixed native/GPU displays and interactive demo controls. Its results
extend the initial recommendations below.
The [vector comparison demo](vectors/README.md) provides GPU/native arrows,
headless vectors and a side-by-side view, plus the latest planning discussion.

## Recommendation

Keep simulation snapshots external and reuse a small number of display buffers.
Use native Blender **PointCloud** objects for ordinary n-body particles. For fast
SPH-style display, draw camera-facing soft discs in one GPU batch. For large vector
fields, draw instanced line arrows with their orientations calculated on the GPU.
Retain native Geometry Nodes alternatives for solid arrows and ordinary camera
renders. This is a rendering recommendation, not a decision about FRELLED modes,
mats, controls, file formats or integration.

The native PointCloud is an actual modern Blender geometry type, not an old mesh
containing disconnected vertices. It stores position, radius and arbitrary
per-point attributes directly. Python bulk writes and resizing worked in the
installed 5.2.1 build. The old particle-system API is still present, but an emitter
and its simulation/cache lifecycle add no demonstrated advantage for replaying
external simulations. The proof of concept does not depend on them.

**100,000 particles is a comfortable starting target on this computer. One million
is feasible, but not uniformly smooth for every representation.** Counts alone
are insufficient: screen coverage, halo radius, vector density, transfer size,
resolution and GPU all affect performance. No maximum supported count is claimed.

## Measured continuous playback

Blender **5.2.1 LTS**, build `9e2066aef7ef`; NVIDIA GeForce **RTX 2060**, OpenGL,
driver string `4.6.0 NVIDIA 576.88`. Window 1400 × 1000, principal viewport
approximately 1147 × 851, Eevee Rendered mode, 16 viewport samples. Synthetic
flattened disc plus spherical component, with per-point colours and radii.

These are distinct updated states drawn by the real viewport, measured by a
`POST_PIXEL` callback. Each case warmed for one second and measured for five
seconds. Every update loaded a file, changed the buffers and requested a normal
redraw. No forced redraw operator or intentional target-frame-rate delay was used
in this playback measurement. This is not a measurement of physical monitor
presentation, mouse latency, or lengthy production playback.

| Representation | 100,000 particles/vectors | 1,000,000 particles/vectors |
|---|---:|---:|
| Native n-body point cloud | 46.2 frames/s | 14.1 frames/s |
| GPU soft discs with individual radii | 60.0 frames/s | 26.1 frames/s |
| GPU vectors with line arrowheads | 57.3 frames/s | 15.8 frames/s |

Evidence: [playback and checks](validation.json),
[million-point native playback](validation-extra.json). Small differences between
submitted and drawn counts arise from the warm-up boundary: a state submitted
just before the boundary can be drawn just after it.

Eight uncompressed float32 snapshots per count were repeatedly read. They contain
position, radius and RGBA: **3.2 MB per 100,000 particles, 32 MB per million**.
The dedicated warm-read test measured medians of 1.38 ms and 7.80 ms respectively.
These files had already been written/read, so **this is OS-cache performance, not
cold disk or network throughput**. Arbitrary velocity vectors were supplied for
the directional checks. Benchmark velocities were calculated from positions,
then uploaded as another GPU texture for the efficient arrow method.

The eight-frame loop is a throughput fixture, not a seamless physical simulation.
No snapshot interpolation, prefetch, worker threads, persistent texture updates,
adaptive sampling or GPU-only animation was used. In particular, the fast path
currently allocates new GPU textures on each update. There is room to optimise,
but additional speed is not promised.

## What the alternatives showed

A separate forced-redraw benchmark measured external read + update + one
`DRAW_WIN_SWAP`, after eight warm-up updates and over sixteen measured updates.
These timings must not be relabelled as sustained playback FPS.

| Approach | Count | Median update plus forced redraw |
|---|---:|---:|
| Native point cloud | 100k / 1m | 18.3 / 65.7 ms |
| Geometry Nodes instanced low-poly spheres | 10k / 100k | 22.7 / 118.3 ms |
| Native instanced soft billboards | 10k / 100k | 35.7 / 239.0 ms |
| GPU point sprites with soft edges | 100k / 1m | 26.9 / 72.9 ms |
| GPU instanced soft quads | 100k / 1m | 23.4 / 46.5 ms |
| CPU-expanded GPU line arrows | 100k / 1m | 59.7 / 542.8 ms |
| GPU-instanced line arrows | 100k / 1m | 26.2 / 70.6 ms |
| Native instanced solid arrows | 10k / 100k | 23.2 / 116.8 ms |
| Points to Volume, voxel amount 96 | 10k / 100k | 42.5 / 52.0 ms |

Raw evidence: [initial native cases](native-initial.json),
[first GPU/vector comparisons](viewport-gpu_points-gpu_halos-gpu_splats-gpu_vectors_noheads-gpu_vectors-native_vectors-volume_96.json),
[refined comparisons](viewport-native_halos-gpu_halos-gpu_splats-gpu_arrows-volume_96.json).

The first native 100k billboard run took 252.0 ms. The 1m native billboard case
failed to produce a completed timing after several minutes and was stopped. The
process working set was observed near 4.9 GB, **not** a measured VRAM peak or a
proven memory limit. [Partial log](native-initial.log) and the completed cases
were retained. That case was excluded from subsequent runs.

Initial GPU soft-disc timings were faster than the refined forced-redraw run
(13.0/36.0 ms for 100k/1m quads). The preliminary shader also used an inappropriate
blend mode for premultiplied colour. It was corrected to `ADDITIVE_PREMULT`, and
the brightness was adjusted. Prefer the final continuous-playback results over
either provisional latency measurement. A shader push-constant portability
warning was resolved by passing two view basis vectors instead of a second
matrix. Final visual/playback validation ran with that correction.

## Appearance and scientific meaning

**N-body.** Both uniform colours and per-particle colours work. The synthetic
disc uses a radial property-to-colour mapping and the spherical component has a
uniform violet colour. A constant colour attribute also worked in the sparse
checks. Native points appear as small low-poly solids in Eevee. When enlarged
they look faceted, not like perfect circles. GPU discs can provide another visual
style if desired. Native sphere instancing adds substantial overhead without a
benefit at small on-screen sizes.

**SPH.** A single shared quad is instanced in a GPU draw call. The vertex shader
fetches each particle's position, radius and colour and faces the quad towards
the current view. The fragment shader supplies a soft radial profile. There is
no radius binning and no Blender object per particle. Orbit and perspective views
were checked. Quads also avoid the hardware size cap and centre-clipping behaviour
associated with point sprites.

The input radius is the displayed support radius in this prototype. Actual SPH
formats may define smoothing length differently, such as support extending to
2h. The present profile is a smooth visual kernel, **not a scientifically
normalised SPH reconstruction or a projected physical density**. Equal central
brightness gives larger particles more integrated light. A quantitative map
would need the chosen kernel, its projection/normalisation, particle mass or
weights, units and a defined colour-weighting rule. Simple additive coloured
halos can saturate and their overlaps do not represent an averaged property.

Four input radii in the ratio 1:2:4:8 produced measured widths of 15, 30, 61 and
121 pixels in the actual composited viewport. See [pixel check](image-checks.json),
[radius view](radii-screen.png) and [perspective view](radii-perspective-screen.png).
The largest perspective halo continues across the viewport boundary.

![100,000 soft particles in the actual Blender viewport](play_splats_100k-screen.png)

**Vectors.** Both headless lines and arrows were displayed. Endpoints follow
position + scale × vector. Positive and negative X/Y/Z, oblique vectors and zero
vectors were checked. The efficient shader calculates the arrow basis on the
GPU. Its two-line head lies in a plane through the 3D direction, so a nearly
edge-on head can become hard to see. Native solid arrow instances give a more
legible three-dimensional head at a higher cost. Drawing a million arrows is
possible but very cluttered: sampling, filtering and length scaling are likely
more useful than rendering all of them.

See [GPU directions](vectors-screen.png), [solid directions](vectors_native-screen.png)
and [the numerical checks](validation.json). The zero-vector entry is deliberately
invisible. The native fallback uses instances without realising them into a huge
mesh.

**Volume alternative.** Points to Volume generated a visible fog field using
individual radii. At a voxel amount of 96 the result is coarse and loses the
smallest particle structure ([image](volume_96.png)). Per-particle colours were
not transferred to this volume. Higher-resolution volumes and proper SPH
gridding were not benchmarked. This is a possible later route for an actual
continuous field, not the first choice for responsive particle inspection.

## FITS coexistence and rendering

The compatibility test used a transparent red plane and an opaque green plane,
with one particle behind and one in front of each. It is a diagnostic surrogate
for transparent slices, **not an integration test with a FRELLED FITS cube**.

- [Native points](transparency_native-screen.png): the particle behind the red
  plane is attenuated/tinted, the one in front is not. The green plane hides the
  rear particle. This is encouraging for FITS coexistence.
- [GPU halos](transparency_gpu-screen.png): the opaque plane correctly hides the
  rear halo. The transparent plane does not attenuate the rear halo; both halos
  are added over it. Thus the fast overlay is not correctly interleaved with
  FRELLED's transparent FITS stack.

Custom GPU drawing is a viewport path. It does not automatically participate in
ordinary Eevee/Cycles camera renders, object picking, Blender materials, shadows,
colour management or FRELLED figure export. Those need explicit work if adopted.
Native geometry has the normal rendering path. Separate conventional Eevee camera
renders were checked for native points, soft billboards and solid vectors; see
[render results](camera-renders.json). The soft billboard must face the render
camera, rather than the interactive viewport.

The FRELLED slice renderer uses `BLENDED` materials. Full mixed transparency is a
separate rendering problem, so accept the user's optional-coexistence allowance
for the first fast SPH/vector implementation. The custom paths also do not
currently write particle depth against each other. Their opaque-scene depth test
is useful, but it is not complete mutual occlusion or transparency sorting.

## External animation approach

Prefer one current snapshot buffer, optionally a bounded cache of adjacent
snapshots. Native attributes support bulk writes, including changing particle
count; resizing through 5, 2, 0 and 8 points was checked. Avoid a separate mesh and
visibility keyframes for every simulation snapshot. The prototype leaves every
snapshot external and never saves a `.blend`.

Stable particle identifiers are needed if rows can change order, and for temporal
interpolation or tracking. Births/deaths need a policy. Interpolating positions
between snapshots could improve motion smoothness, but was not implemented or
validated. Recentring/scaling coordinates before float32 GPU upload will be
important for large astronomical coordinates. Preserve original scientific
precision separately. External formats, missing-frame handling, asynchronous
loading and a persistent production cache remain undecided.

## Reproduction and limits

Source: [benchmark/prototype](../../tools/phase4_feasibility.py),
[visual/playback checks](../../tools/phase4_validate.py),
[pixel check](../../tools/phase4_analyse_images.py),
[native camera renders](../../tools/phase4_render.py),
[API probe](../../tools/phase4_probe.py).

`FRELLED_WORK_DIR` was set to `%TEMP%\FRELLED-phase4`, resolved through
`viewer/work_paths.py` without importing the viewer. Its `config` directory was
created first and asserted as Blender's active configuration. Preference autosave
was disabled. Only that isolated directory received prepared preferences. Final
screen captures explicitly disabled the splash; early timing runs had the splash
present and are exploratory comparisons. No normal user preferences were saved.

[Open_Phase4_Demo.cmd](../../tools/Open_Phase4_Demo.cmd) starts a standalone
100k-halo experiment. It regenerates the synthetic fixtures if needed (about
284 MB), using the adjacent Blender or `FRELLED_BLENDER`. Optional command-line
arguments are mode and count, for example `native_points 1000000` or
`gpu_arrows 100000`. Supported fixture counts are 10000, 100000 and 1000000.
It leaves Blender open, animating an eight-frame loop. Close that experiment
window normally. Its throttled demo timer is not the playback benchmark.
The wrapper was inspected; the underlying construction/animation paths were run
by the tests. It was not itself separately launched.

To rerun checks, set the same work/config variables and invoke Blender with
`--python tools/phase4_feasibility.py -- --prepare` in background first. The main
script without `--prepare` runs forced-redraw cases in a GUI. `--only` accepts a
comma-separated mode list. `phase4_validate.py` runs natural-redraw checks;
`--only play_native_1m` runs its additional million-point case. Use the isolated
configuration and avoid concurrent benchmarks.

Only this Windows/OpenGL/NVIDIA machine was tested. Vulkan, other GPUs/operating
systems, multi-view behaviour, long sequences, cold storage, animation export,
production file loading and real SPH data remain untested. No working FRELLED
code should be changed until Rhys chooses the next scope. A useful next experiment
would compare a small real SPH snapshot against its expected kernel appearance,
then decide whether the fast additive display is sufficient.

## Primary references

The installed executable and actual tests take precedence where documentation
is older or describes another release. In particular, older developer text
claiming point clouds cannot be directly edited is out of date for this build.

- [Point cloud properties, Blender 5.2](https://docs.blender.org/manual/en/latest/modeling/point_cloud/properties.html): position, radius, colour and velocity attributes.
- [Point cloud rendering internals](https://developer.blender.org/docs/features/objects/pointcloud/): native point support in Eevee/Cycles and differences in primitive representation.
- [GPU types, Blender 5.2](https://docs.blender.org/api/5.2/gpu.types.html): shader construction, textures and instanced drawing.
- [GPU point-size state, Blender 5.2](https://docs.blender.org/api/5.2/gpu.state.html): programmable point sizes.
- [Eevee material settings, Blender 5.2](https://docs.blender.org/manual/th/5.2/render/eevee/material_settings.html): limitations of blended transparency sorting (English content on this indexed locale page).
- [Points to Volume](https://docs.blender.org/manual/en/5.0/modeling/geometry_nodes/point/points_to_volume.html): radius and voxel resolution controls. The installed 5.2 node was separately inspected and executed.
