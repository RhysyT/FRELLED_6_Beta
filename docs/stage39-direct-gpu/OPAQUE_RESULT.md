# Bounded opaque-object integration

27 November 2026. Ready for visual review. General transparent ordering remains
deferred by Rhys. This implements the bounded opaque part of 39C, not the whole
milestone. Eevee remains the default.

## Behaviour and scope

`viewer/opaque_gpu.py` caches evaluated mesh triangles by window and object. Each
Direct GPU frame draws recognised opaque surfaces into a depth texture before
the existing floating-point cube pass. Cube fragments behind these surfaces
are rejected. Transforms and material eligibility are checked each frame.
Geometry updates invalidate cached batches. Hidden, wireframe, Bounds and
"In Front" objects do not act as blockers. With no eligible objects, the cube
target has no additional depth attachment. Reset, undo/load and teardown clear
the opaque cache. Closed windows and deleted objects are pruned.

Supported materials are direct Emission, Diffuse and Glossy outputs, Principled
outputs with constant alpha 1, non-node materials with alpha 1 and FRELLED's
opaque scientific-map output. Unknown node graphs and transparent materials are
skipped. This is deliberately bounded material recognition, not arbitrary Blender
material evaluation. Mesh modifiers use evaluated geometry. Curves, particle
passes and general transparent intersections are outside this change.

At Rhys's request, "Opaque" scientific maps now remain opaque at invalid pixels
as well. They display the mapped stored colour at those pixels. The native
material uses constant opacity 1, so Eevee and Direct GPU have the same intent.
Transparent maps retain their validity and intensity masks. Saved opaque maps
receive the new connection during map updates. Legacy image-alpha connections
are still recognised by the depth helper until those maps are updated.

The existing overlay colour-composition approximation and cursor/annotation
limitation remain. No new clipping, export or VR coverage is claimed. These
remain subsequent 39C work. No normal draw path reads GPU buffers back to the CPU.

## Validation and cost

The 14 controlled depth/map checks are in
[checks.json](evidence/opaque/checks.json). Perspective and orthographic cases
retain exactly 0/4/8 contributing slices for surfaces in front/inside/behind.
They check hidden/wire exclusions, cached geometry reuse, opaque maps at valid
and invalid pixels and switching back to transparent map output. The
[controlled screenshot](evidence/opaque/controlled.png) was visually inspected.

The [11 M33 production-path checks](evidence/opaque/cost-checks.json) cover visible
native surfaces, mesh-edit invalidation, Eevee restoration and cache reset.
Eight boxes use the production region material. Their
[screenshot](evidence/opaque/opaque-regions.png) was visually inspected. The
[51-check integration rerun](evidence/opaque/integration.json) passes switching,
copies, undo, contexts, capture suspension, packing/reopen and teardown.
The complete scientific regression suite was not run.

Bounded timings use Blender 5.2.1/OpenGL/RTX 2060 at 1196 by 745 output pixels
(598 by 373 at pixel size 2). Five alternating paired blocks each draw 100 cube
passes. A one-pixel synchronous read at the block boundaries establishes GPU
completion for this diagnostic only. Timing includes preparing cached opaque
commands and the cube accumulation, not native Eevee scene drawing, final
composition, UI scheduling or presented FPS. Initial target allocation is warmed
outside each block. Native object rendering is present in either mode.

| Objects | Pixel size | Existing pass | With depth | Extra time |
| --- | --- | --- | --- | --- |
| Overlapping M33 | 1 | 0.41 ms | 0.53 ms | 0.12 ms |
| Behind M33 | 1 | 0.42 ms | 0.58 ms | 0.16 ms |
| Overlapping M33 | 2 | 0.13 ms | 0.48 ms | 0.35 ms |
| Behind M33 | 2 | 0.14 ms | 0.48 ms | 0.34 ms |

[Raw paired timings](evidence/opaque/timings.json). This is small absolute cost
on this machine, although large relative to the very short pixel-size-2 pass.
It does not establish performance on TIMEYWIMEY/Gallifrey, large files or dense
surface meshes. The depth target adds about four bytes per output pixel, with
additional retained mesh batches. Exact driver memory overhead was not measured.

The earlier lifecycle fixture did not show the new native surfaces even in its
Eevee reference. Those timings are excluded. The final `dj` run instead uses
the original M33 reference fixture and requires red surface pixels in its
screenshot. Earlier attempts also corrected test context and collection/bounds
assumptions. Their outputs remain outside Git for diagnosis, without cleanup.
The 21 jobs (`d1`–`dl`) total about 179 MB. The saved-map material check initially
attempted to create a legend without a region owner. The final material-only
fixture omits legend construction while exercising the real map-update path.
All task-owned Blender sessions exited. Ordinary paths stayed at 108–109
characters (194 anticipated). No installation or package was built.

Next action: Rhys's visual review of opaque maps and solid regions in Direct
GPU. Then continue the remaining bounded 39C clipping/coexistence/export work
within an agreed scope. General transparent ordering remains deferred.
