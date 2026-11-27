# Stage 39A renderer experiment handoff

27 November 2026. **Work stopped at Rhys's request so he can relocate his
computer. Resume 39A, which is not yet closed out.** The latest Windows run
passes 45 assertions and its 24 cube-only image comparisons, but native viewport
appearance still needs investigation. No production viewer code, default,
template, dependency or installer changed. No Gallifrey package was built.

## Accepted direction

Rhys authorises the [39A experiment](PLAN.md), prioritising performance. Incorrect
occlusion against other objects may be an acceptable limitation of the optional
renderer, just as it already is for particles. Expose the tradeoff for visual
review rather than blocking integration on a general transparency solution.
Rhys briefly observed the red-cube sequence and thought the occlusion promising.
This was not acceptance of the individual custom methods: retained captures show
volume over the opaque front face in both custom modes, whereas Eevee blocks it.

39B remains the planned saved option and two-column performance controls.
39C covers clipping/coexistence/captures, and 39D practical Gallifrey assessment.
Eevee remains the default. Only local commits are authorised.

## Authoritative experiment code

- [stage39a_renderer.py](../../tools/stage39a_renderer.py): reads actual production
  slice geometry, UVs, transforms and image associations. Packs unresampled scalar
  pages as R32F textures, reconstructs the PNG16 index and fetches the existing
  production RGBA lookup. Explicit triangle/page ordering works in either
  direction. Custom floating-point targets use GPUTexture/GPUFrameBuffer with
  premultiplied composition. There is no registration or normal-viewer hook.
- [check_stage39a.py](../../tools/check_stage39a.py): native timed driver, production
  M33 export/load, scalar and image assertions, screenshots and finite timings.
  It imports the current viewer and opens the trusted template without saving it.
  It switches the test window to an isolated scene linking the actual production
  object for cube-only comparisons, then returns to the full viewer for screenshots.
- [run_stage39a.py](../../tools/run_stage39a.py): Windows launch controller using
  `launch_profile.environment`, existing isolated resource directories and a
  prepared splash-free profile. `work_paths` output is under the job's `w/`.
  Test images/repositories and temporary/recovery files stay inside that job.

## Passing numerical and image evidence

Latest run: **`../Beta Release Testing/G39/a7/`**, exit 0, about 54 seconds.
[Retained report](evidence/a7/report.json) and [budget](evidence/a7/budget.json).
The RTX 2060/OpenGL/Blender 5.2.1 run records:

- All 65,536 scalar values and all lookup RGBA entries exactly match GPU output
  in a 32-bit target. The exact PNG8 subset is checked.
- Asymmetric tiles, forced page boundaries, reversed order and an independent
  alpha-composite calculation pass. A sparse `[0, 3, 8]` fixture preserves physical
  positions and transforms. Packed images work without external FITS access.
- Production M33 supplies all 80/270/300 slices. Every packed scalar matches its
  source image. Physical coordinates and spectral stretch are checked.
- **24** comparisons cover all three projections, both sides, orthographic and
  perspective views, greyscale and Viridis. Maximum mean absolute linear-RGB
  differences across cases are **0.0000729** over the image, **0.000609** in signal
  and **0.0000219** in faint signal. The largest individual channel difference is
  **0.0192**. Declared mean tolerances were 0.003/0.008/0.003 respectively, before
  capture. These compare the cube in controlled linear targets, not the final UI.
- Compared with a 32-bit accumulation reference, RGBA16F's faint-region mean error
  is about **0.0000061**, versus **0.00233** for RGBA8. This isolates precision loss
  in the present experiment, not the full cause of the earlier probe discrepancy.
- Live opacity, explicit sizes 1/2/4, “Automatic” (experiment treats it as size 1),
  target resizing, selection with transparent native surfaces and input preservation
  pass their assertions. Texture-size and 128 MiB scalar-page budget refusals pass.

Per-projection scalar pages use about **26 MB decimal**, plus a 1 MiB lookup and
8 bytes per target pixel for RGBA16F. The scalar budget excludes lookup, render
targets, native images and driver overhead. Only one projection renderer is kept
at a time. There is no per-frame upload/readback in `Renderer.draw`; synchronous
readbacks belong to test assertions and timings.

## Remaining appearance and performance questions

**Native viewport parity is pending.** On black, the float method's displayed RGB
differs from Eevee by a whole-crop mean of **0.00576** and a maximum of **0.0941**
(0–1 display scale). On the tested grey background the mean falls to **0.000215**.
The custom black-background image is brighter on average in the checked signal
mask. This suggests the composition/display pipeline deserves attention, but its
cause has not been isolated. Do not mark this resolved from the passing linear
targets. Compare [Eevee](evidence/a7/viewport-0.0-eevee.png),
[direct framebuffer](evidence/a7/viewport-0.0-active.png) and
[float composition](evidence/a7/viewport-0.0-float.png), plus the retained grey views.

The direct framebuffer path requests LESS_EQUAL depth, but that does not establish
native opaque-depth sharing. The float pass has no scene depth. The
[front Eevee](evidence/a7/depth-front-eevee.png) and
[front float](evidence/a7/depth-front-float.png) captures expose the difference.
This remains an allowed performance tradeoff for Rhys's review.

Preliminary **480 × 360 offscreen pipeline intervals**, including Eevee base
drawing and a synchronous readback, are **8.27/8.24 ms** for the two Eevee series,
**11.55 ms** for direct drawing with transparent native slices, **8.72 ms** for
float composition with those slices, **7.82 ms** with native object display set to
WIRE, and **7.23 ms** with the native cube hidden. Each median uses five samples
after two warm-ups. These are neither presented FPS nor proof of an interactive
gain. WIRE and hidden bases contain no cube colour in the isolated reference,
showing surface suppression can remove native work. Selection/outline behaviour
of WIRE suppression still needs checking in the full viewer. Do not use these
short RTX samples to predict Gallifrey.

## Test-driver corrections and retained output

Jobs `a1`–`a6` remain alongside `a7`. Corrections include an integer expected-array
cast, explicit “Automatic” handling, native/custom viewing direction, contamination
of the cube-only reference by wire drawing, RGBA8 readback normalisation, and
explicit view-layer ownership after switching scenes. Creating GPUOffScreen in a
viewport callback disturbed its first composed frame, so custom targets now use
explicit textures/framebuffers. Job **a5 exited 11** during a context-only scene
override for Eevee capture. The final driver switches the actual window scene
and completes. These are experiment/driver changes, not production bug fixes.

Recorded job budgets total about **175 MB decimal**. `a7` is about **37.4 MB**,
with a measured longest path of **133 characters** against a preflight sample of
194. No cleanup was performed. Selected evidence is retained here, while all
captures, logs, scalar sets and isolated recovery files remain in the external
jobs. All seven recorded task-owned Blender PIDs were absent at handoff.

## Suggested resumption

First inspect the retained native black/grey comparisons and trace colour/alpha
composition at POST_VIEW. Avoid rerunning the numerical suite merely to rediscover
the passing scalar result. A new native run is justified after a targeted change.
For a fresh unique Windows job name, the controller command is:

```powershell
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_stage39a.py --job a8
```

This launches a GUI and writes outside the checkout, so the sandbox may require
approval. No normal preferences should be used. Once native appearance is
understood, decide whether a small Gallifrey comparison against the **current
lookup shader** would settle a hardware/performance question before 39B. No
additional implementation beyond 39A was requested in this chat.
