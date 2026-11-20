# Eevee and direct GPU transparency comparison

Follow-up: [Gallifrey results and the real-M33 texture probe](M33_TEXTURE_PROBE.md)
record the supplied JSON/UX observations and the next checked transfer package.

20 November 2026. This standalone diagnostic follows the
[Gallifrey assessment](ASSESSMENT_2026-11-20.md). It changes no FRELLED runtime,
installation, scientific input or normal Blender preferences.

## Opening and comparing

The transfer package is `../Beta Release Testing/Packages/FRELLED_Transparency_Path_r1.zip`
relative to the checkout. After extracting it, open `Transparency_Path_Probe.blend`
in Blender 5.2.1. The large text editor presents `START_PROBE.py`. To start the
probe, use its visible triangle **Run Script** button, or Alt+P with the mouse
over that editor. The editor becomes the 3D viewport and the **Probe** sidebar
opens. This route requires no terminal command or global script-trust change.

The three drawing methods are:

- **A: Eevee, separate materials** uses one minimal material per plane.
- **B: Eevee, shared material** uses one material for the whole stack.
- **C: Direct GPU** draws ordered triangles with a small shader, bypassing Eevee
  for the stack.

The first useful comparison is A/B/C at 80 planes, pixel size 1 and one Eevee
sample. The same comparison at 300 planes is useful if temperature permits.
The 0-plane option provides an empty-display baseline. Counts 40 and 160 provide
intermediate workloads. **Reset view** restores the same framing for every
method. **Pause drawing** stops a short sample, hides the stack and switches the
viewport out of Eevee refinement.

Manual observations are enough for the first Gallifrey result. The optional
**Record short sample** button makes eight small rotations, restores the view,
and retains six measurements after two warm-ups. There is no automatic repeat,
deep zoom or sweep through all settings. A slow sample stops after a completed
callback takes over one second, or after five seconds without a callback.
These thresholds are checked when Blender next services the timer. They cannot
interrupt a GPU/driver operation that is already blocking the application.

**Save report** opens a file chooser for a JSON file containing hardware, view,
settings, notes and samples. Existing files are refused rather than overwritten.
The blend does not need saving. Results remain in memory only until exported or
the probe is restarted/closed. The complete instructions accompany the package.

Optional Gallifrey command from the extracted folder:

```bash
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec Transparency_Path_Probe.blend --python transparency_path_probe.py
```

## Controlled workload and interpretation

All counts fill the same 300 by 300 by 270 box, sliced along the same axis.
Plane centres are spaced uniformly through the fixed extent. These counts are
controlled synthetic workloads, not different projections of M33. There is no
projection switching. All methods use the same vertices, blue emission colour
and alpha 0.02. More planes deliberately make the stack more opaque. No depth
rejection between layers, backface culling or early opacity termination removes
layers. Uniform colour is order invariant, so this test does not prove correct
compositing order for a future textured cube.

A/B use Blended materials, overlap enabled, no shadows, nearest/default
untextured geometry and Standard colour management. C blends into RGBA16F and
copies that buffer over a Solid viewport before Blender's display conversion.
This extra composition pass is included in C's workload. The empty baselines
therefore differ: A/B retain Eevee's base cost, while C retains Workbench and its
own buffer/composition cost. This is a comparison of practical drawing paths,
not an isolated measurement of alpha-blending throughput.

Pixel size 1 is the primary comparison. Sizes 2 and 4 use native Eevee resolution
scaling for A/B and a smaller offscreen buffer for C. Their edge/upscaling
treatment need not match. Tests record actual viewport dimensions and pose.

**Eevee samples defaults to 1.** The choices 16 and Unlimited are explicit.
Blender 5.2.1's RNA describes `taa_samples=0` as unlimited. Both the existing
FRELLED defaults and the preceding minimal probe use 0. The new default isolates
a single drawing sample and avoids deliberate continuous refinement. Unlimited
remains available to test whether it contributes to stationary GPU use. Its
effect on Gallifrey is unmeasured, and the FRELLED default has not been changed.

Short-sample timings run from requesting a view change to the POST_VIEW callback,
including a synchronous one-pixel framebuffer readback. That waits for preceding
GPU work, but Blender's later viewport composition and presentation are excluded.
Event scheduling and readback overhead are included. The interval between
requests is excluded. These are supporting drawing-path measurements, not
GPU-only timings, presented-frame FPS or mouse-input latency. Manual response
and repeated unchanged-setting samples remain important.

The GPU controller is embedded verbatim and also supplied as a Python file.
No embedded text has automatic execution enabled. GPU resources are created
only in a real drawing context. Restarting the controller replaces the prior
one. Opening another blend removes its timer, drawing handler, classes and
properties. A/B meshes remain selectable with selection outlines available.
The custom-drawn C volume has no native object selection. It is not a production
viewer or a replacement for the established FRELLED renderer.

## Source and validation

- [Controller](../../../tools/transparency_path_probe.py)
- [Builder and packaged instructions](../../../tools/build_transparency_path_probe.py)
- [Saved-file and GUI checker](../../../tools/check_transparency_path_probe.py)

Builds and isolated configuration use `viewer.work_paths` beneath
`../Beta Release Testing/TP1/`. Resource directories exist before launch.
The ordinary output paths remain below 240 characters. Earlier build/check
attempts are preserved there. No package installation or dependency changes are
required by this probe.

The final `build5` candidate passed **130 checks** in a visible Blender 5.2.1
window on the RTX 2060/OpenGL development machine. The
[audit](evidence/path-r1/gui-audit.json) covers saved geometry/material counts,
manual startup with automatic execution disabled, 21 drawing cases, unchanged
views across method switches, image comparisons, bounded samples in all three
paths, pause/unlimited settings, JSON export, the actual file chooser, repeated
startup and automatic cleanup when opening a different file. The test window
exited and no Blender processes remained at the subsequent check.

A/B viewport crops were pixel-identical at all five counts. C's central colour
passed a 0.025 absolute-channel tolerance against B, with matching measured
illuminated footprints. Full-crop mean absolute differences were about
0.001--0.0014 on the 0--1 channel scale for nonempty stacks. The viewport crops
include some UI pixels and are appearance checks, not scientific accuracy tests.
The [startup screen](evidence/path-r1/startup.png),
[controls](evidence/path-r1/controls.png), and
[B](evidence/path-r1/B_80_1.png)/[C](evidence/path-r1/C_80_1.png) images were
visually inspected. Labels are readable and the initial framing clears the
sidebar. The 300-plane direct image was also inspected.

One short local sample per method at 80 planes gave median drawing-callback
times of approximately 21.5 ms (A), 20.2 ms (B) and 7.9 ms (C). These are a
functional check and encouraging preliminary observations under the protocol
above, not a repeated benchmark or a prediction for Gallifrey.

The [delivery receipt](evidence/path-r1/delivery.json) records the 410,515-byte
ZIP, its enclosing folder and hashes. Its four members were checked, extracted
to a new folder, and verified against the manifest and tested controller source.
Linux execution and Gallifrey performance remain pending.

Earlier attempts corrected inactive-editor setup and delayed sidebar selection.
The first image check read Blender's intermediate framebuffer rather than its
final displayed image. Final checks use window screenshots. An extra display
conversion in the prototype direct pass was removed after the screenshot
comparison exposed it. Lifecycle checks also exposed and corrected unregistering
classes by the wrong name. These were defects in this new diagnostic, not changes
to the FRELLED runtime. Earlier artifacts/logs remain under TP1.

## New Gallifrey observations

Rhys reports that warmed rotation within and across projections has no meaningful
lag difference. Switching stalls therefore remain a secondary suspect. Pixel size
2 improves response and is preferable to 4 for image quality, but axes text remains
unreadable. This also means persistent low-resolution rendering is an unsatisfactory
general solution.

GPU utilisation varies with screen coverage, reaching approximately 100% for a
deeply zoomed maximised view and dropping towards 50% when the cube occupies a
smaller part of the screen. Rotation itself does not appear to alter utilisation.
Temperatures exceed 80 C and reportedly exceed 100 C under sustained deep zoom,
then fall rapidly when coverage/window size is reduced. Clock readings and a
throttling indication have not been supplied, so thermal throttling is possible
but not established. The probe does not require reproducing that hot condition.
Brief moderate-zoom trials and pauses are sufficient. If those still produce
excessive temperatures, cooling should be assessed before further load testing.

Rhys also repeated Cycles using Rendered shading and found it unsuitable for
the present real-time viewing task. Further Cycles tuning is not the priority
for this diagnostic.
