# Perspective object occlusion and faster Maximum

2 December 2026. Follow-up to `7109d99`, ready for Rhys's production review.
Rhys confirmed that the previous repair removed the large FITS artifacts and
reported correct basic viewing on M33 and VC1. The remaining problems were
patches on opaque region surfaces in perspective and slower Maximum viewing.

## `viewer/opaque_gpu.py`

The original Direct GPU renderer already drew recognised opaque meshes into a
depth buffer before drawing FITS slices. The projection demo added ray termination
at those surfaces and recognition of meshes without material slots. Production
retained a near clipping distance of **0.001**, compared with **0.1** in the demo.
Restoring Standard's `f74b59f` blocker policy in the preceding follow-up changed
which meshes it recognises, not the numerical depth representation.

The small box test reproduced large perspective depth errors at the production
range. Ordinary window depth approaches 1 at distant surfaces, losing precision.
Some rays included up to 37 slices behind the reference box. Raising the near
plane reduced the problem, matching the demo.

Perspective blockers now store **scaled reciprocal camera distance** instead,
with nearer surfaces winning the greater-depth comparison. This retains useful
float32 precision at distant surfaces. Viewport clipping distances, geometry,
scientific-map alpha holes and user clipping are preserved. Orthographic views
retain ordinary depth. Mesh caching and both blocker-recognition policies remain.

This opaque-object pass prevents FITS *behind* an opaque surface from covering it.
FITS in front can still cover it through the selected transfer. The pass is
unnecessary for drawing an isolated FITS volume. Its cost depends mainly on opaque
geometry, target size and mesh-cache rebuilds. General transparent sorting remains
unsupported. No occlusion toggle was added.

## `viewer/slice_gpu.py`

Standard retains its ordered-slice accumulation and `f74b59f` blocker policy.
Perspective fragments compare reciprocal camera distance with the separate opaque
depth texture before scalar sampling/transfer. That texture is detached from the
colour framebuffer during sampling. Orthographic views retain hardware depth tests.

## `viewer/projection_gpu.py` and `viewer/projection_raster.py`

The ray renderer decodes only the winning encoded value for Maximum and Minimum.
Monotonic encoding makes this equivalent to reducing decoded values. Sum and Mean
still decode every sample. Median retains exact encoded rank selection and decoding
of its selected middle values. This optimisation alone was insufficient for VC1.

Accelerated Maximum now draws the existing slice quads and uses a separate float32
depth buffer to select the largest encoded scalar. A screen pass decodes the winner
and applies the unchanged display transfer. This scalar-selection buffer is distinct
from the opaque-object pass above.

It shares existing scalar textures, finite masks and actual sparse positions.
It neither duplicates the volume textures nor generates another PNG cache. Valid
encoded zeroes remain distinct from invalid samples. There is no spatial-resolution
reduction or statistical approximation. Additional framebuffer memory is bounded,
with oversized targets retaining rays. Count diagnostics and other reductions use rays.

The first prototype's interpolated texture coordinates failed strict nearest-pixel
checks because of raster subpixel rounding. Production instead solves the forward
screen-plane equations at each slice fragment. Clipping and opaque termination
apply to this path too.

## `tools/check_opaque_perspective.py`

The independent float64 box-intersection reference covers orthographic/perspective
views, near distances 0.001/0.1, camera distances 600/1800, and aligned/rotated boxes.
Thirty-two comparisons check Standard counts recovered from uniform-alpha
accumulation and the ray renderer's direct counts. Sixteen further checks exercise
accelerated Maximum validity and values against that reference.

After the repair the largest discrepancy is one slice, affecting at most eleven
of 12,065 rays in a view (under 0.1%), compared with errors of dozens of slices
before. Native triangle rasterisation and ray sampling are not claimed to be
pixel-identical. Raw results are retained:
[before](occlusion-evidence/depth-before.json),
[after](occlusion-evidence/depth-after.json).

## `tools/check_intensity_shading.py` and production checks

The native suite passes **397 assertions**: 270 independent reduction comparisons,
eighteen finite-mask checks and their aggregate assertion, plus 108 accelerated
Maximum value/validity assertions. Coverage includes PNG8/PNG16/float32, linear/log
encoding, XY/XZ/ZY, sparse and multiple pages, reversed/oblique/perspective views,
clipping and opaque depth. The largest existing reduction error stays below 0.00000346.

`check_intensity_perspective.py` passes 45 production M33 comparisons and eighteen
renderer/navigation/lifecycle assertions. Perspective images with an opaque region
material were inspected in Standard, Maximum and Mean. The GPU confirmation suite
also passes nineteen checks with the new resources.
`check_maximum_transfer.py` passes five further checks for the Maximum screen
pass, including independent colour/opacity ranges, logarithmic mapping, brightness,
contrast, tint, clip alpha, automatic levels and resource clearing.
[Transfer checks](occlusion-evidence/transfer.json).

One run crashed in Blender's native toolbar re-registration callback during full
unregister from the timer fixture. The fixture now supplies its window/area context
explicitly. The final unregister/re-register check completes and the final processes
exit normally. Production toolbar registration was not changed.
[Native crash record](occlusion-evidence/teardown-crash.txt).

[Numerical checks](occlusion-evidence/numerical.json),
[production checks](occlusion-evidence/production.json),
[confirmation checks](occlusion-evidence/confirmation.json).
[Standard image](occlusion-evidence/opaque-accumulation.png),
[Maximum](occlusion-evidence/opaque-maximum.png),
[Mean](occlusion-evidence/opaque-mean.png).

## `tools/measure_intensity_cost.py`

The retained VC1 cache supplies all **1,543 XY planes**, each 620 × 139 pixels.
Encoded samples are read directly for timing. Finite-mask preparation is excluded
and validity is tested separately. No opaque blockers are present, demonstrating
that the former Maximum slowdown existed independently of their depth pass.

NVIDIA RTX 2060, Blender 5.2.1, OpenGL. Seven alternating blocks of three completed
draws follow warmup, with one-pixel completion reads. Uploads, native scene drawing
and final composition are excluded. The before shader comes from immutable
checkpoint `7109d99`. These are **GPU-stage intervals, not viewport FPS**.

| View / pixels | Previous Maximum | New Maximum | Standard |
| --- | ---: | ---: | ---: |
| Face / 600 × 400 | 62 ms | 14 ms | 12 ms |
| Face / 1,200 × 800 | 220 ms | 57 ms | 41 ms |
| Oblique / 600 × 400 | 97 ms | 12 ms | 11 ms |
| Oblique / 1,200 × 800 | 260 ms | 51 ms | 38 ms |

Maximum is about **3.8–7.9 times faster** in these cases. Its remaining extra cost
over Standard is roughly 9–41%. This is a local-device result, not a Gallifrey,
Linux or complete interactive-frame-rate measurement.

Face-on outputs match exactly. Oblique outputs differ at 3 of 240,000 pixels and
46 of 960,000 pixels. An independent float64 oracle checks both implementations
against allowed nearest-pixel choices within 0.001 source pixel of a boundary.
Every differing value lies within those bounds. Individual boundary pixels can
differ substantially in colour, so byte-identical oblique images are not claimed.
[Timings and comparisons](occlusion-evidence/vc1-cost.json).

All runs used isolated resources under `../Beta Release Testing/P57/`, with short
output paths. The retained P55 M33 project was opened without saving. Source FITS,
immutable PNG caches, project assets, normal preferences and the installed extension
were not modified. No package or remote branch was updated.
