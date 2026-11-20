# M33 texture probe and Gallifrey's uniform-probe results

Follow-up: the [full-shader comparison](SHADER_PROBE.md) is now packaged and
checked on Windows for the next A/F test on Gallifrey.

20 November 2026. The real-texture diagnostic follows the successful practical
Gallifrey result with the [uniform-transparency probe](PATH_PROBE.md). This is
still a separate display experiment. FRELLED runtime code is unchanged.

## Gallifrey result received

Rhys supplied `probe-results-20261120-140411.json` and `Transparency Probe Notes.txt`
from `../User Stuff/Performance Testing/`. Retained copies are in
[the JSON evidence](evidence/m33-r1/gallifrey-uniform.json) and
[the UX notes](evidence/m33-r1/gallifrey-uniform-notes.txt).
The retained text copy trims trailing whitespace. The original is untouched.
These are observations and measurements, not instructions to the controller.

The three completed samples used the same 160 planes, perspective view, pose,
distance, 1574 by 906 viewport, pixel size 1 and one Eevee sample on Gallifrey's
GT 640/NVIDIA 470.256.02/OpenGL. Median drawing-callback times were:

| Method | Median |
| --- | --- |
| A, separate Eevee materials | 70.06 ms |
| B, shared Eevee material | 68.49 ms |
| C, direct GPU | 56.57 ms |

C's measured interval is about 19% shorter than A's and 17% shorter than B's.
This is one short sample per method under the previously documented callback
protocol, not a measured FPS or a repeated benchmark. The shared-material change
alone gives a very small difference.

Rhys's broader manual observations are more encouraging for practical use:
A/B are acceptable through 160 planes at pixel size 1, becoming laggy at deep
zoom. At 300 planes, size 1 would be barely usable and size 2 acceptable. C is
fully usable at 300 planes and size 1. Size 4 gives unacceptable artifacts.
The effect of Eevee sample count appears marginal in these trials. The supplied
JSON has no recorded 300-plane sample, so the 300-plane conclusion remains a
manual observation. These results justify adding real textures. They do not
establish full-FRELLED performance or remove the GPU support limitation.

## What Direct GPU means

Eevee also runs on the GPU. The distinction is who prepares the drawing work.
The current FRELLED slices are Blender meshes and node materials submitted to
Eevee. The diagnostic instead registers a viewport drawing callback, supplies
triangle buffers and a small shader through Blender's `gpu` API, and sets the
blending state explicitly. Blender provides the viewport, navigation, graphics
context and display conversion. It draws a Solid/Workbench base view, then the
custom routine draws the volume through a separate buffer and composition pass.

This is a supported scripting mechanism documented in
[Blender's GPU API examples](https://docs.blender.org/api/5.2/gpu.html).
It bypasses Eevee's volume-slice material processing, not Blender, the graphics
driver or the physical GPU. The established particle display already uses the
same family of APIs. It does not automatically supply selection, depth blending
with other transparent maps, clipping or ordinary render/export integration.
Those remain engineering work if this approach proceeds into FRELLED.

## Package and use

The package is `../Beta Release Testing/Packages/FRELLED_M33_Texture_r1.zip`.
After extraction, open `M33_Texture_Probe.blend` in Blender 5.2.1 and use the
visible triangle **Run Script** button above `START_PROBE.py`. The main editor
becomes the viewport and opens the **Probe** controls. No terminal, installed
FRELLED or external FITS/image file is needed.

- **A** uses Eevee with separate scalar PNG images/materials per slice.
- **C** uses a custom GPU shader with the same scalars in one texture atlas per
  projection. Each atlas contains full-resolution tiles without resampling.
- **XY**, **XZ** and **ZY** select all 80, 270 and 300 slices respectively. There
  is no automatic projection switching. Slice ordering updates for either side.
- **Maximum opacity** changes live in both methods. Pixel sizes 1/2/4 and Eevee
  samples 1/16/Unlimited are retained. Pixel size 1 is the primary comparison.

The initial display is C/XY, pixel size 1, opacity 0.1 and one Eevee sample.
The first useful Gallifrey comparison is A versus C at unchanged view/settings,
then the two longer projections. Brief manual rotations and moderate zoom are
sufficient. The full README includes cooling pauses, optional short samples,
report export and the remaining display limitations.

Notes now have two forms: the shared field remains available for labelled
observations, and each recorded sample also copies its current note into that
sample's settings. Subsequent edits preserve earlier sample notes. The report
contains both the latest shared note and all recorded sample notes. Observations
without a sample still need labelled text or a separate note file.

Optional command, from the extracted folder on Gallifrey:

```bash
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec M33_Texture_Probe.blend --python m33_texture_probe.py
```

## Display recipe and scope

The supplied read-only M33 input has shape 80 by 270 by 300. Its SHA-256 is retained
in the [build record](evidence/m33-r1/build.json), and checked again after building.
The existing small-cube feasibility recipe encodes finite values logarithmically
from 0.001 to 1, rounds to unsigned 16-bit scalars, and clips outside that range.
Both methods use greyscale emission equal to the encoded scalar `s`, and alpha
`s * maximum_opacity`. Texture colour/alpha is not baked, and opacity remains a
live control. This is not the full modern FRELLED transfer graph or a claim that
every current loading default is reproduced.

The geometry retains the x/z/y display mapping, physical slice indices and 3.75
spectral stretch. Only the selected projection is drawn. No backface culling,
depth rejection between layers, early opacity termination or sparse sampling
removes data. C uses nearest atlas sampling and RGBA16F compositing before
Blender's Standard display conversion. Its optimisations include both the custom
path and texture batching, so the test does not isolate their separate effects.
All three atlases are at most 3000 by 2400, below an ordinary 4096 texture limit.

The custom volume ignores the depth of other objects. This diagnostic does not
implement analysis, axes, regions, multivolume integration, maps or ordinary
render/export. M33's scientific FITS input and durable image repositories remain
untouched. Only disposable copies and outputs are produced under
`../Beta Release Testing/MT1/` using `viewer.work_paths`.

## Validation

Authoritative sources are the [controller](../../../tools/m33_texture_probe.py),
[builder](../../../tools/build_m33_texture_probe.py) and
[checker](../../../tools/check_m33_texture_probe.py). The controller composes the
unchanged uniform-probe helpers with its texture-specific drawing, controls and
report fields. Both sources are embedded verbatim and supplied beside the blend.
Automatic execution flags remain off. The isolated profile and disposable paths
are prepared before launch, with generated paths below 240 characters.

The final `MT1/build2` GUI passed **66 checks**, including 18 drawing cases,
saved packed-image presence, source identity, visibility, six A/C image comparisons
(all projections from two opposite oblique sides), a six-measurement short sample,
notes persistence/export, pause and cleanup on loading another file. Pixel sizes
2/4 and opacity 0.2 were exercised in both paths. Their images were captured,
but the numerical A/C image tolerance was applied to size 1 and opacity 0.1.
The [GUI audit](evidence/m33-r1/audit.json) retains actual results. The
[startup](evidence/m33-r1/startup.png), [controls](evidence/m33-r1/controls.png),
and [A](evidence/m33-r1/80_1_A_1_0.1.png)/[C](evidence/m33-r1/80_1_C_1_0.1.png)
images were visually inspected, as was the 300-plane C image.

Building checked every scalar in all 650 PNG slices against its encoded FITS
plane, with maximum float32 discrepancy about 3e-8. A separate fresh-process
[saved-scalar audit](evidence/m33-r1/saved-scalars.json) checks all atlas tiles
against their corresponding packed PNGs after reopening, including row order.
These are data checks, not a guarantee of exact GPU compositing.

The window images are similar but not identical. In the captured nontrivial
signal mask, average absolute A/C channel differences were about 0.016 on a
0--1 scale, and about 0.0033 averaged over the full crop. Faint emission shows
visible differences. The tolerance was 0.025 in the signal mask and 0.008 over
the whole image. The cause of these rendering differences is not isolated and
should be resolved before claiming production rendering parity. This package
is suitable for judging texture-path responsiveness, not scientific screenshot
equivalence.

The initial build omitted the retention flag for custom-GPU-only atlas images.
The reopen check exposed the missing images, and `build2` retains them with
fake users. This was a defect in the new test builder, not a FRELLED runtime fix.
Earlier artifacts/logs remain under MT1.

The [delivery receipt](evidence/m33-r1/delivery.json) records the 20,336,615-byte
ZIP, hashes and verified five-member enclosing folder. An actual extraction was
checked against the manifest and current controller sources. No task-owned
Blender processes remained after validation.

## Gallifrey textured results received

Rhys supplied `probe-results-20261120-143848.json` and `Transparency Notes 2.txt`,
retained as [the textured report](evidence/m33-r1/gallifrey-textured.json) and
[UX notes](evidence/m33-r1/gallifrey-textured-notes.txt). The note copy trims
trailing whitespace. Originals remain untouched. Rhys also confirms that the
live opacity slider worked perfectly and that direct GPU drawing was noticeably
and significantly more responsive even though Eevee was entirely usable.

The JSON contains 19 completed samples, no recorded error, matching M33 source
identity and the expected GT 640/NVIDIA 470.256.02/OpenGL/Linux environment.
The centred orthographic comparisons share the same rotation, distance 750,
1574 by 906 viewport and maximum opacity 0.1. Their median callback times are:

| Projection | A, pixel 1 | C, pixel 1 | A, pixel 2 | C, pixel 2 | A, pixel 4 | C, pixel 4 |
| --- | --- | --- | --- | --- | --- | --- |
| XY, 80 planes | 80.0 ms | 50.5 ms (two samples) | 49.4 ms | 50.5 ms (two samples) | 46.2 ms | 46.0 ms |
| XZ, 270 planes | 119.7 ms | Not sampled | 55.7 ms | 50.0 ms | 51.7 ms | 46.9 ms |
| ZY, 300 planes | 150.4 ms | Not sampled | 77.7 ms | 50.4 ms | 55.2 ms | 50.1 ms |

A used 16 Eevee samples in these rows. C records the same setting but does not
use Eevee sampling. An initial A/XY sample at one Eevee sample had a different
perspective, location and distance, so its 58.8 ms median is not a controlled
sample-count comparison. Rhys reports little perceptible effect from sample
count in manual use. No numerical sample-count conclusion is established here.

At full resolution XY's measured callback interval is about 37% shorter with C.
At pixel size 2, C's interval is about 10% shorter for XZ and 35% shorter for ZY.
These are single short series with a few repeats, not GPU-only times or presented
FPS. C's approximately 46--50 ms values across several different workloads suggest
a scheduling/synchronisation floor in this protocol may be masking drawing
differences. Its source is not established, so the reciprocal should not be used
as an interactive frame-rate estimate. No revised timer was implemented.

The full-resolution XZ/ZY result is established by manual observations rather
than matching saved C/pixel-1 samples: all three C projections are fully usable.
Eevee is also much more responsive than full FRELLED, with the two longer
projections somewhat laggier than XY but entirely usable. Pixel size 2 has marginal
artifacts, while size 4 has obvious ones. Direct drawing's coarser-pixel artifacts
are more prominent. Axes would make readability easier to judge in a later
integrated test, but no axes were added in response to these observations.

This demonstrates useful real-texture display on Gallifrey under this limited
recipe. It strongly motivates further renderer work rather than declaring the
machine unsuitable. The simple Eevee result also raises the priority of isolating
FRELLED's extra display costs. It does not prove that the full transfer graph is
the sole cause: axes, clipping, live updates, settings and other scene differences
remain possible contributors. The current transfer implementation in
`viewer/geometry.py` and `viewer/shader_transfer.py` includes separate colour and
opacity remapping, logarithmic conversions and dynamic display parameters absent
from the minimal shader.

The recommended next bounded comparison is the actual FRELLED appearance graph
versus the minimal shader inside otherwise identical probe geometry, images,
view and settings. If the graph accounts for most of the penalty, its active
paths can be simplified or reproduced in a direct shader with numerical and
image checks. If not, add the remaining full-viewer features in controlled steps.
Faint-emission rendering differences and depth/export integration remain open.
No production renderer/defaults changed, and no further user test is required
just to record these results.
