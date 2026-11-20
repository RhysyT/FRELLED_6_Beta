# Gallifrey performance assessment and next tests

Follow-up: the [drawing-path probe](PATH_PROBE.md) has since been built and
checked on Windows. That report also records Rhys's subsequent Gallifrey results
and the finding that zero Eevee samples means unlimited refinement. The
assessment below retains the evidence and proposals available before that build.

20 November 2026. This is an investigation of Rhys's supplied results and the
current implementation, not a measured performance fix. No runtime code,
installation, drivers or supplied test notes were changed. No new Blender
performance benchmark was run during this assessment.

## Conclusion

Gallifrey is currently a poor match for FRELLED 6's Eevee volume display at the
desired resolution. It is too early to conclude that it cannot support a useful
FRELLED 6 display through a different drawing path. The strongest next experiment
is a controlled comparison between Eevee and direct GPU drawing of the same
transparent slice stack. A successful simple test would justify adding real M33
textures and its transfer function before considering production integration.

Gallifrey's GT 640 is below Blender 5's published supported NVIDIA baseline.
That is a real compatibility limitation, but not a measurement of its ability to
draw this particular workload. Its successful older FRELLED display is relevant
evidence that warrants a bounded investigation.

## Evidence read

The source folder is `../User Stuff/Performance Testing/` relative to this
checkout. Rhys's `Test Results.md`, all five accompanying system-info files, and
the benchmark discussion and Table 2 in `FRELLED First Main Release.pdf` were
consulted. The table's page was also rendered and visually inspected. Source
files remain untouched. The [minimal-probe report](README.md) and its builder
establish what the six A/B scenes actually test.

| Machine | Graphics and software evidence | Interpretation |
| --- | --- | --- |
| TIMEYWIMEY | RTX 2060, NVIDIA 576.88, Windows, OpenGL | Responsive development reference. Visual smoothness is not a measured FPS value. |
| Gallifrey before update | GT 640, NVIDIA 470.141.03, Linux 5.4.0-132, X11, OpenGL | Slow FRELLED 6, capable older FRELLED. |
| Gallifrey after update | GT 640, NVIDIA 470.256.02, Linux 5.4.0-216, X11, OpenGL | Better practical results in some cases, still slow at the desired settings. Several packages changed, so improvement cannot be assigned to the driver alone. |
| Vojta's laptop | UHD 620, Mesa 25.2.8, Linux/Wayland/OpenGL record, similar reported Windows behaviour | Not evidence for a Linux-only fault. Existing desktop lag also needs separating from cube drawing. |
| Robert | Radeon Pro WX 3200, Mesa 23.1.4, Linux/Wayland/OpenGL | Apparently responsive by remote inspection. Navigation and initial pointer symptoms remain separate unresolved issues. |
| Vojta's workstation | No usable system-info record, EGL_BAD_ALLOC and other graphics symptoms | Unclassified. The error alone does not establish exhausted VRAM or the same bottleneck as Gallifrey. |

The PDF identifies the older HP Elite machine as an i7-3770 with a 4 GB GT 640.
Table 2 reports over 25 FPS for the 128-cubed case, and roughly 7 to over 25 FPS
for the much larger Galactic-plane cube depending on configuration/projection.
The text explicitly says zoom and orientation affect speed. These are strong
historical feasibility evidence, not matched modern benchmarks. They should not
be labelled fresh FRELLED 5 measurements.

## What the results distinguish

1. **Screen coverage matters.** Smaller windows and larger viewport pixels help
   considerably on updated Gallifrey. This implicates work that scales with the
   number of screen pixels, including repeated transparent shading and blending.
   It does not uniquely identify memory bandwidth, shader arithmetic or a driver
   bottleneck. File size and VRAM capacity are poor proxies for this workload.
2. **Layer count matters.** The probe has 80 XY, 270 XZ and 300 ZY planes.
   Those are different workloads despite representing the same cube. Each scene
   contains only one projection, with no automatic switching. The substantially
   different responsiveness is therefore not evidence that all 650 planes are
   drawn simultaneously. Orientation and projected area also differ, so this is
   not yet a controlled scaling curve.
3. **Textures are not required to reproduce the problem.** The minimal probe
   contains neither FITS textures nor the full transfer shader. Its long stacks
   remain slow. Texture capacity, image decoding, FRELLED handlers and transfer
   arithmetic cannot be the sole explanation. They can still add costs in the
   full application. Half precision having little effect further lowers the
   priority of texture-capacity work, without excluding bandwidth costs.
4. **Material overhead is only part of the candidate explanation.** Shared
   materials improve XZ somewhat, but shared long stacks remain slow. A texture
   atlas could help, but there is no evidence that an atlas alone would suffice.
   Uniform translucent planes are not pixel-identical to sparse astronomical
   data, so their absolute speed cannot be directly substituted for M33's speed.
5. **Rotation needs two separate checks.** Slow small rotations within a fixed
   projection indicate continuous drawing cost. Pauses confined to projection
   or viewing-side changes indicate an additional switching/reordering cost.
   The standalone probe already shows a problem without those FRELLED operations.

Rhys confirmed in this conversation that the Cycles comparisons changed only
the scene render engine. FRELLED selects Material Preview, which uses Eevee even
when Cycles is selected. Those entries therefore do not establish Cycles
performance. Workbench's smoothness is a useful simpler-display control, but
does not establish that it reproduces FRELLED's transfer function and overlapping
transparent slices. [Blender viewport shading documentation](https://docs.blender.org/manual/en/5.2/editors/3dview/display/shading.html).

## Implementation and hardware findings

The current `viewer/geometry.py` builds one mesh per projection, with one image
material per slice. Only the chosen projection is visible. Each material uses
nearest image sampling and a shared appearance group, with Blended rendering,
transparency overlap enabled, backface culling disabled and transparent shadows
disabled. `viewer/runtime.py` also disables Eevee shadows and anisotropic
filtering. Consequently, advice simply to join the planes, turn off shadows or
disable anisotropic filtering does not provide a new optimisation.

Disabling transparency overlap or enabling backface culling could improve a
test by removing wanted data. These are not valid general fixes. Blender's
[material documentation](https://docs.blender.org/manual/nb/5.2/render/eevee/material_settings.html)
also documents the ordering limitations of Blended rendering. Any new batching
method must retain correct order from both sides, including multivolume display.

Gallifrey's CUDA capability record is 3.0, consistent with Kepler. It exposes
OpenGL 4.6 and both `GL_ARB_shader_draw_parameters` and `GL_ARB_clip_control`.
The installed renderer is NVIDIA, not a reported software renderer. Thus a
missing OpenGL version or those extensions is not the apparent problem.
Nevertheless, [Blender's published requirements](https://www.blender.org/download/requirements/)
place the supported NVIDIA baseline at GeForce 900 and newer, and identify
Blender 4.5 LTS as supporting older NVIDIA hardware.

[NVIDIA identifies 470 as the final Linux branch for Kepler](https://nvidia.custhelp.com/app/answers/detail/a_id/3142).
Updating Mint cannot turn this GPU into a device supported by a current NVIDIA
driver branch. [Ubuntu's 470 retirement notice](https://discourse.ubuntu.com/t/action-required-ubuntu-to-retire-legacy-nvidia-graphics-drivers-470/77725)
also makes a general OS upgrade an unsuitable first performance experiment.
The present X11 session already rules out a Gallifrey-specific Wayland issue.
Compositor scheduling, clocks and throttling remain possible contributors.

## Prioritised next tests

### Available now on Gallifrey

For useful comparisons, keep window dimensions, cube framing and projection
fixed, allow compilation to finish, and compare sustained motion after warming
the display. Rough responsiveness remains useful. Short recordings can show
pauses without pretending to provide accurate GPU timings.

- Compare small rotations that stay within one projection with rotations that
  cross a projection boundary in real FRELLED. Compare against the matching
  fixed-projection minimal scene. This separates continuous lag from switching
  stalls without requiring all earlier tests to be repeated.
- Compare explicit viewport pixel sizes 1, 2 and 4 on one slow shared-material
  scene, then on real M33. Size 2 is an unreported possible compromise. A size of
  4 reduces the shaded pixel count to roughly one sixteenth of size 1, so good
  responsiveness at size 4 alone is not evidence of a nearly solved problem.
  [Blender performance settings](https://docs.blender.org/manual/en/5.2/render/eevee/render_settings/performance.html).
- During sustained rotation, capture GPU utilisation, graphics/memory clocks,
  temperature and memory use through NVIDIA's existing monitoring tools if
  available. The system-info file's capability clocks are not measurements under
  load. Low clocks while busy would motivate power-state investigation. Busy GPU
  readings alone do not distinguish shader, blending and bandwidth costs.
- A temporary desktop-compositing comparison is worthwhile if easily available
  in the current desktop, after recording the baseline. No system-wide driver,
  kernel or display-server changes are proposed for this first pass.

There is little value in repeating all texture-precision, anisotropic-filtering
or Cycles tests now. Dithered rendering deserves a controlled test only if the
setting is applied to every slice material and image quality is checked. Changing
one selected material would not compare the whole cube.

### Next diagnostic to build

This diagnostic is proposed, not implemented or packaged by this assessment.
Use one orientation and footprint with 40, 80, 160 and 300 planes and three paths:

1. Eevee, one minimal material per plane.
2. Eevee, one shared minimal material.
3. Direct GPU drawing with a minimal shader, ordered triangles and conventional
   alpha blending, bypassing Eevee for the volume.

Include an empty display baseline, fixed viewport dimensions, explicit pixel
size, warm-up and repeated identical camera motions. Record shading mode,
backend, dimensions and hardware alongside results. Separate compilation,
projection-switch pauses and steady drawing. Timer callback frequency must not
be presented as completed-frame FPS. Synchronous readback timings, if used,
must state their extra synchronisation/transfer cost.

If direct drawing is substantially faster on Gallifrey, the next check adds M33
textures and the actual transfer function, retaining the same view and complete
slice set. Existing `viewer/particle_render.py` demonstrates that FRELLED already
uses Blender's GPU API, but its particle renderer is not a volume implementation.
If direct uniform drawing is also slow, test a textured/baked legacy-like path
before declaring defeat: the uniform probe has different coverage, and raw
blending cost still leaves possible savings from skipping empty regions.

An optional plain-scene comparison in a separate Blender 4.5 installation can
test whether the older supported baseline improves the same workload. A
compatible diagnostic should be generated there, not assumed readable from a
5.2 blend. This is not permission to migrate FRELLED or its dependencies to 4.5.

## Candidate solutions after the diagnostic

| Option | Potential benefit | Practical limit |
| --- | --- | --- |
| Adaptive viewport resolution | Coarser display only while navigating, full quality on stopping | Improves interaction without permanently coarse inspection, but movement still loses detail. |
| Shared texture atlas or array | Fewer material changes/submissions | Does not remove per-pixel layer blending. Atlas padding, filtering, limits and ordering need checks. |
| Direct GPU slice drawing | Simpler shaders and explicit ordered batching, closest to existing slice semantics | Must integrate clipping, coordinates, selection, other maps, multivolume ordering and exports. Transparent depth integration is substantive work. |
| Bake colour/opacity or use a lookup texture | Reduce per-fragment transfer work | Baking may delay display-control changes. A lookup approximation needs accuracy checks. Minimal-probe lag means this alone is not a guaranteed cure. |
| Skip empty tiles or bricks | Avoid shading regions with no visible contribution | Must account for changing transfer ranges and negative/faint emission, rather than permanently discarding low-valued data. |
| 3D texture with view-aligned slices or ray marching | Flexible sampling, fewer submissions and potential empty-space skipping | Ray marching is not inherently faster on an old GPU. Early termination helps opaque rays more than very transparent volumes. Sampling and compositing parity need validation. |

Texture-based volume drawing and sampling-dependent opacity correction are
established techniques, described in [NVIDIA GPU Gems, Chapter 39](https://developer.nvidia.com/gpugems/gpugems/part-vi-beyond-triangles/chapter-39-volume-rendering-techniques).
Simply dropping half the slices is a useful diagnostic, but not an equivalent
full-quality volume display. Even corrected opacity cannot restore omitted
structure. Sparse sampling should remain an explicit compromise.

## Machine priorities and decision point

Gallifrey should receive the next controlled renderer comparison, with
TIMEYWIMEY as its validated control. The mini PC is worthwhile once its GPU is
identified, particularly if it provides a modern integrated-GPU comparison.
The focused probe is more useful there than the complete settings matrix.
Vojta's workstation first needs hardware identification and confirmation of
basic Blender stability. His laptop becomes useful for checking whether a
successful alternative generalises. Robert need not repeat the suite now.

A direct textured M33 prototype that remains unusable after eliminating avoidable
work would make a GPU replacement, a supported older Blender route, or explicitly
reduced interactive quality practical options for Gallifrey. One failed minimal
shader test would not prove every renderer impossible. At present the justified
status is **unsupported GPU with unacceptable current Eevee performance,
alternative rendering feasibility still open**.
