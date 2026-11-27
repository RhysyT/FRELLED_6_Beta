# Direct GPU occlusion investigation

Follow-up: Rhys authorised [bounded opaque integration](OPAQUE_RESULT.md).
The text below retains the preceding investigation's scope and results.

27 November 2026. Investigation against `87bbfff`. Production viewer code is
unchanged. Rhys reports excellent large-cube responsiveness, including reduced
or absent GUI lag, and accepts keeping this option without Gallifrey gains or
full occlusion. Further implementation awaits his decision.

## Opaque objects: feasible

A native Blender experiment uses the unchanged production `slice_gpu.Renderer`
with an additional depth texture. It draws opaque objects' geometry into that
depth buffer before accumulating cube slices. Drawing stays on the GPU.
Diagnostic readbacks are only for assertions, not the proposed display path.

Three red rectangles sit in front of, halfway through and behind eight blue
volume slices. The current approach covers all three with all eight slices.
With the depth pass, the three pixels contain exactly zero, four and eight
contributing slices. Perspective and orthographic views pass analytic alpha and
colour checks within 0.002 on the 0–1 scale. The foreground rectangle matches
the Eevee screenshot within 0.01 per channel.

The [current approach](evidence/o3/ORTHO-baseline.png) and
[experimental depth pass](evidence/o3/ORTHO-depth.png) were visually inspected.
This establishes feasibility for simple opaque geometry, not a completed map
integration or performance on complex surfaces.

## Current cause and API constraints

`direct_gpu.draw` accumulates the cube in an RGBA16F target without a depth
attachment. `composite` places that completed image into Blender's overlay with
depth testing disabled. Neither operation consults other objects. The cursor
being covered is consistent with this composition order. It does not mean that
the cube writes useful scene depth. Visible wireframes do not establish surface
occlusion either.

Enabling depth testing on the final screen-sized image cannot restore individual
slice depths. Blender 5.2.1's public
[framebuffer API implementation](https://raw.githubusercontent.com/blender/blender/v5.2.1/source/blender/python/gpu/gpu_py_framebuffer.cc)
also exposes no attachment getter or GPU-to-GPU depth copy. Runtime inspection
confirms the available methods. Sampled POST_VIEW depths did not contain the
three distinct object depths (all about 0.5 in orthographic and zero in
perspective). Reading a whole depth image to the CPU and uploading it every
frame is neither an established solution here nor attractive for performance.

The experimental pass draws cached geometry again without evaluating colour
materials. It adds a depth target (about four bytes per output pixel) and
geometry work. Empty mixed scenes could skip it. Its cost has **not been timed**.
Integration needs evaluated geometry, transforms, visibility, clipping, opacity
classification and cache invalidation/lifecycle handling. Alpha-cutout images
cannot be treated as fully opaque rectangles.

## Transparent objects and remaining limits

With the rectangles 50% transparent, using opaque depth blockers incorrectly
removes data behind them: [depth-only attempt](evidence/o3/transparent-depth.png).
A second experiment inserts these planar surfaces between cube slices in one
floating-point pass. Its [ordered result](evidence/o3/transparent-ordered.png)
matches the analytic RGBA reference at all three positions, maximum error
0.000182. This is feasibility for bounded geometry, not general ordering for
intersecting surfaces, arbitrary materials, particles or independent transparent
renderers. Those need a common drawing strategy, geometric splitting or extra
passes, potentially costing much more. Transparent ordering was tested only in
orthographic view.

The opaque pass retains the scene/overlay colour merge. The inside rectangle
differs from Eevee by up to about 0.010 displayed RGB. Correct depth therefore
does not imply exact colour parity. Cursor/annotation drawing above the final
cube image is a separate overlay task, not solved or tested here.

## Evidence and next decision

[Probe](../../tools/probe_stage39c_occlusion.py),
[seven passing checks](evidence/o3/report.json), [output budget](evidence/o3/budget.json).
Blender 5.2.1, OpenGL, RTX 2060. Eight tiny synthetic scalar slices and cached
rectangle batches. No large-cube timing or full viewer regression was run.

Isolated jobs `G39/o1`, `o2`, `o3` total about 8.65 MB. The first stopped before
drawing because the new test lacked its tools import path. After correction,
`o2` passed six opaque checks and `o3` passed those plus transparent ordering.
Maximum actual path length was 108 characters (194 anticipated). All three
task-owned Blender processes exited. No install/package was built.

Recommended next scope: integrate the bounded opaque depth pass, then assess its
cost with representative maps before general transparency. Retain the accepted
performance-first tradeoff for unsupported mixed scenes. Stage 39C's clipping,
visibility matrix and Eevee export policy remain useful independently of full
transparent occlusion. Rhys chooses the next scope.
