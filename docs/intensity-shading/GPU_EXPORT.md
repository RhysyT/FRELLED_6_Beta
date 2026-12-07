# Direct GPU figures and animations — 7 December 2026

Rhys accepted the Stage 40 export behaviour after checking 3D still figures,
turntables, 2D heightfields and maps with annotations on Windows Blender 5.2.1.
His subsequent [four refinements](STAGE40_REFINEMENTS.md) have their own report.
The bounded offscreen check succeeded, so viewport capture was not needed as a
fallback for Direct GPU FITS. Existing native Eevee exports retain their route.

## Feasibility and implementation

The initial check used the retained P55 M33 project without saving it. An explicit
FITS pass composited over `GPUOffScreen.draw_view3d` produced finite images for
all six intensity methods and velocity shading: [21 checks](export/FEASIBILITY.json).
The initial prototype deliberately used a small camera crop. It established API
and shader feasibility, rather than figure framing or scientific parity.

`viewer/offscreen_capture.py` now shares native scene, FITS and GPU particle
composition between still figures, camera recording and display-animation frames.
It uses the figure camera's view, projection and clipping range, independently of
the viewport's image size or preview resolution. Native FITS drawing is suppressed
for this pass. The chosen intensity renderer or velocity shader then draws at the
requested dimensions, with the established bounded opaque-depth pass and clipping
planes. Native axes, annotations and other objects come from the scene draw.

The offscreen image holds scene-linear colour. `Image.save_render` applies scene
colour management once. The interactive compositor's display compensation is
excluded from this path. GPU particles retain their separate depth pass after
FITS, including sharp-before-fuzzy ordering and the accepted limited FITS/particle
occlusion.

`figure_export.capture_state` still owns region isolation, axes visibility,
backgrounds, temporary material clipping and render settings. It now chooses the
FITS projection from the figure camera and restores the preceding projection.
The interactive GPU draw and poll functions pause for explicit frame capture.
Camera recording keeps the selected GPU preview between frames without
discarding its prepared resources.
The offscreen helper restores GPU matrices, viewport/scissor rectangles, depth
and blend state, and temporary FITS display settings. Each owned image is removed
after writing or a write failure. The offscreen target is freed on every exit.

The existing PNG/JPEG/EPS figure flow and PNG/JPEG/MP4 camera-animation flow keep
their existing output and encoding code. `particle_animation.capture` delegates
to the shared helper, so both existing animation callers receive Direct GPU
frames. Display snapshots now explicitly retain the selected renderer in fixed
settings. Earlier recipes without that field keep the saved-scene choice.
The obsolete notices claiming all exports use Eevee/Standard were removed.

One related omission was corrected: still figures now include GPU particles,
which previously had an explicit offscreen pass only in animations. The shared
helper also restores projection and GPU state that the preceding particle helper
did not fully restore. No unrelated scientific behaviour was changed.

## Validation

The final integration suite passes [60 checks](export/RESULTS.json). Retained
examples include the [4K figure](export/4k.png), [velocity figure](export/velocity.png),
[Print figure](export/print.png) and [Figure setup panel](export/figure-panels.png).
The suite checks:

- Independent constant-radiance/alpha composition and a single sRGB conversion
  for orthographic and perspective cameras. Linear errors are below 0.002.
- A known opaque foreground patch with each camera type. The camera depth pass
  agrees with the native patch within 0.003.
- Distinct real M33 figures for all six intensity methods and velocity colours.
  Axes and a region text annotation are present.
- A real perspective FITS figure, "Clip FITS", Print/blackground and "Hide others",
  including restoration of another region and its annotation's visibility.
- PNG/JPEG/EPS figures, a 3840 × 2160 Maximum figure, and retained native Eevee
  capture. The 4K run is a capability check, not a general speed benchmark.
- Injected GPU drawing failures, a rejected oversized target, and a real image
  write failure. Capture state, owned images and FITS visibility are restored.
- Three-frame rotating camera images, velocity MP4 encoding, cancellation and
  resource retention across a capture pause.
- Display frames with changing opacity, explicit renderer restoration, and a
  real saved package rendered by the isolated child. Its two velocity frames
  agree with the local builder within a mean difference of 2 byte levels.
- Preservation of the retained P55 blend hash and release of export GPU targets
  on unregister. The Figure setup panel and saved examples were inspected.

The existing particle animation regression also passes
[58 checks](export/PARTICLE_REGRESSION.json), including its
[particle-only](export/PARTICLE_WORKER.json) and
[mixed FITS/particle](export/MIXED_WORKER.json) isolated workers.

Runs used numbered disposable folders below `../Beta Release Testing/P62/`.
The controller prepares explicit isolated Blender resource directories and,
for saving/worker checks, separate management settings and an image repository.
All saved packages belong to disposable projects. Existing cube PNG references
are shared, and no relocation or deletion is requested. The source P55 project,
FITS inputs, maintained template and ordinary Blender preferences are preserved.
The full logs, animation products and disposable packages remain outside Git.

To repeat the integration check on Windows:

```powershell
./tools/run_offscreen_export.ps1
```

The same controller accepts `-Check feasibility` and `-Check particles`.
Its P55 fixture path is a retained local prerequisite, not a portable fixture.

## Bounds and remaining review

Direct GPU FITS exports are limited to 4096 pixels on either side. A clear error
replaces an oversized request. This bound does not restrict particle-only or
native Eevee exports. Existing shader memory limits still apply. Offscreen
capture requires a graphical Blender context. The usual isolated worker supplies
one, even though its window is hidden.

The shader's existing scalar sampling and nearest-pixel transfer remain. Native
scene drawing follows the existing particle offscreen precedent. Export does not
introduce additional FITS supersampling. Small labels need sufficient output
resolution, as the retained 4K example illustrates.

Existing approximate-colour and particle/FITS occlusion limits remain accepted.
Native Linux, another GPU/backend, a long movie and every method at 4K were not
newly tested. This work does not resolve the earlier non-reproducible Vulkan
device-loss report. Rhys's review of the normal figure and animation workflow is
the next checkpoint. No installed extension, release ZIP or remote was updated.
