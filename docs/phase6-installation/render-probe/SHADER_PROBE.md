# M33 full-shader comparison

Gallifrey's [returned A/F/A result](GALLIFREY_SHADER_RESULT.md) shows a substantial
production-shader penalty and identifies the next optimisation experiment.

20 November 2026. This probe tests whether the production FRELLED appearance
graph accounts for a substantial part of Gallifrey's slowdown. It follows the
[usable real-texture result](M33_TEXTURE_PROBE.md) and changes no production
runtime code or defaults.

## Package and comparison

The package is `../Beta Release Testing/Packages/FRELLED_M33_Shader_r1.zip`.
After extraction, open `M33_Shader_Probe.blend` in Blender 5.2.1 and use the
triangle **Run Script** button above `START_PROBE.py`. The **Probe** sidebar
offers:

| Method | What it draws |
| --- | --- |
| A | Eevee with the preceding probe's minimal greyscale/opacity shader. |
| F | Eevee with the actual production FRELLED appearance graph. |
| C | The preceding direct GPU texture path, retained as a reference. |

The primary comparison is **A versus F**, initially at pixel size 1, one Eevee
sample and maximum opacity 0.1. ZY (300 planes) is the most useful first workload,
with XY (80) providing a lighter comparison. The view and settings stay unchanged
when switching method. Initial shader compilation needs to settle before judging
sustained motion. Brief moderate-zoom rotations are enough. There is no need to
reproduce Gallifrey's hot deep-zoom condition.

One optional short sample in A, then F, then A again provides a simple check for
drift. Callback times retain the preceding probe's limitations: scheduling and a
GPU readback are included, final composition/presentation excluded, and they are
not presented-frame FPS. The current note is copied into each sample at its
start. **Save report** exports all samples/notes plus the current settings. The
complete README accompanies the package. No further prior tests need repeating.

If F is much slower than A here, the full graph is expensive even without other
viewer features. If their responsiveness remains similar, the next investigation
needs to add other full-viewer features/settings in controlled steps. Several
costs may contribute together. C is a performance reference with its existing
faint-emission differences, not a new full-graph GPU implementation.

Optional Gallifrey command from the extracted folder:

```bash
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec M33_Shader_Probe.blend --python m33_shader_probe.py
```

## Controls and construction

A and F use the **same three mesh objects, same 650 slice materials and images,
same geometry/submission order, same Eevee scene, same view and same settings**.
Switching changes only which shader output connects to each material's Surface
input. Both shader branches remain resident, but only the selected output is
connected. No second copy of the cube or material bank is made. Each selected
projection retains all 80/270/300 slices. Both sides retain ordered compositing.

The builder calls the authoritative `geometry.appearance_group`,
`shader_transfer.configure` and `display_parameters.update` functions. The graph
is then saved inside the blend, so the test machine needs no source installation.
The construction modules are imported under a private package without executing
the viewer's registration entry point. The source hashes are retained in the
blend, build record and exported sample settings. The production graph has
199 nodes and 282 links before Blender's compilation/optimisation. This count
is not a count of actual GPU instructions.

The full graph retains its parameter texture, scalar decoding, independent live
colour/opacity remapping, logarithmic calculations, brightness/contrast, validity
mask, alpha clipping, base colour and optional palette/velocity branches. The
matched configuration uses white greyscale, full encoding range, neutral
brightness/contrast, no alpha cutoff, and disabled optional colour/velocity modes.
The logarithmic image encoding is decoded and remapped through the normal full
graph. The intended displayed result is the minimal shader's scalar intensity
and scalar-times-opacity alpha, with float arithmetic differences permitted.
This exercises the production graph at one neutral greyscale configuration,
not every combination of display controls or multivolume behaviour.

Maximum opacity updates the minimal materials and the production parameter
texture. No full viewer handlers, axes, clipping, maps, analysis, or depth/export
integration are added. The original M33 fixture remains unchanged and its input
hash is checked before/after building. New disposable outputs and profiles use
`viewer.work_paths` beneath `../Beta Release Testing/MS1/`, with normal paths
below 240 characters. Existing probes and evidence are preserved.

Authoritative sources are the [builder](../../../tools/build_m33_shader_probe.py),
[controller](../../../tools/m33_shader_probe.py) and extended
[GUI checker](../../../tools/check_m33_texture_probe.py). The controller composes
the unchanged preceding probe helpers, which are also supplied and embedded.
All embedded automatic-execution flags remain disabled.

## Validation and limits

The unobscured Windows GUI check passed **97 checks** on the RTX 2060/OpenGL
development machine. Its [audit](evidence/shader-r1/audit.json) covers 19 drawing
cases, both viewing sides of each projection, active output connections, source
identity, required graph branches, short F/A/F samples, notes/export, pause and
cleanup when loading another blend. The [startup](evidence/shader-r1/startup.png),
[controls](evidence/shader-r1/controls.png), and
[A](evidence/shader-r1/300_1_A_1_0.1.png)/[F](evidence/shader-r1/300_1_F_1_0.1.png)
images were visually inspected. No test-owned Blender process remained.

At pixel size 1 and opacity 0.1, all six A/F comparisons were effectively identical:
signal-mask mean absolute channel differences ranged from zero to about 8e-8
on the 0--1 scale. The [additional opacity check](evidence/shader-r1/opacity-comparisons.json)
also confirms a matching full-resolution image at opacity 0.2. These are screenshots
at one greyscale transfer configuration, not all-controls rendering parity.

**Use pixel size 1 for the shader comparison.** The optional size-2/4 captures
at opacity 0.2 have increasingly visible A/F differences, averaging about 0.0018
and 0.0044 over the full crop. They exercise the controls but do not establish
equivalent coarse-resolution sampling. The cause is not isolated. Coarse captures
were visually inspected and the differences retained without asserting parity.
This does not affect the matched size-1 comparison requested for Gallifrey.

Local 300-plane short samples gave median callback times of 36.3 ms (F),
29.3 ms (A), then 36.5 ms (F). The full graph's intervals were about 24--25%
longer in this bounded local check. That is preliminary evidence of shader cost,
not a repeated benchmark or a prediction for Gallifrey. The
[build record](evidence/shader-r1/build.json) preserves source identities and
configuration. The [delivery receipt](evidence/shader-r1/delivery.json) records
the ZIP hash, six-member enclosing folder and verified actual extraction.
Gallifrey results for this comparison are recorded in the follow-up above.

Earlier attempts caught an arbitrary node-count assumption in the checker
(the graph has 199 nodes, not over 200). The checker now verifies required graph
branches. Visual inspection also caught the new isolated profile's first-run
screen obscuring the initial screenshots. Those captures do not establish image
parity. The final GUI route loads the prepared isolated preferences without
`--factory-startup`; factory startup resets the splash preference. The builder
prepares splash preferences only in the asserted isolated profile for future runs.
The checker now refuses a GUI run with splash preparation missing.
