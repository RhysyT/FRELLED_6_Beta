# Stage 39 optional direct GPU renderer

27 November 2026. **Implementation plan, following Rhys's acceptance of Stage
38.** This work is divided into four milestones. The renderer default remains
Eevee. **39C is accepted following Rhys's Windows review.**
The [39B result](RESULT_39B.md) records scope, fallbacks, checks and the next useful
Gallifrey review. The [39A result](RESULT_39A.md) retains the drawing approach and
colour diagnosis. The milestones below retain their acceptance scope.

**Latest decision boundary:** Rhys reports excellent large-cube performance and
accepts retaining Direct GPU regardless of Gallifrey gains or full occlusion.
The [occlusion investigation](OCCLUSION.md) establishes a possible opaque depth
pass and bounded transparent-plane ordering. It does not change production code.
Rhys then authorised the [bounded opaque integration](OPAQUE_RESULT.md) and cost
check. Rhys accepts its practical result and confirms Eevee should remain the
default with Direct GPU retained as an option. [39C](RESULT_39C.md) now adds
clipping, an explicit Eevee export policy and capture-recovery evidence. General
transparent ordering, mesh artifacts and cursor occlusion remain accepted limits.
Further platform testing/packages are separate scope, not needed to decide the
already accepted default/optional choice. Rhys confirms smooth clipping/scaling
of VC1 and correct camera views. The remaining 39D comparison is his Gallifrey
review. No probe or package preparation is requested now.

**Accepted priority, 27 November:** Rhys authorises 39A/39B and prioritises performance.
Imperfect occlusion against other scene objects is not an automatic blocker for
this optional renderer. As with the accepted particle limitation, visual review
will determine whether that tradeoff is useful. The checks below should expose
and document depth differences without requiring an expensive general solution.

The aim is a faster optional cube display within the existing viewer, retaining
its scientific coordinates, live appearance controls and interaction. Eevee stays
the default while correctness and practical performance are assessed. The earlier
probe establishes feasibility on Gallifrey, but does not establish parity with
the current production lookup renderer.

## Evidence and integration constraints

- The [M33 probe](../phase6-installation/render-probe/M33_TEXTURE_PROBE.md)
  demonstrated useful responsiveness on Gallifrey using scalar texture atlases
  and ordered GPU triangles. Its custom pass ignores other objects' depth and
  composites a separate buffer over a Solid view. Faint-emission differences
  remain unexplained. That drawing recipe cannot simply replace production.
- The [production lookup](../phase6-installation/render-probe/PRODUCTION_LOOKUP.md)
  already calculates colour and final alpha for all PNG16 values, including the
  exact PNG8 subset. Reusing it avoids a second implementation of the transfer
  calculation. Its existing eligibility rules provide a sensible initial scope.
- Production slices have physical indices, transforms and projection ordering
  supplied by `geometry.py`, `spectral.py`, `modes.py` and `volumes.py`. The probe's
  hard-coded M33 coordinates must not be carried into the viewer.
- View clipping and figure clipping currently wrap Eevee materials. Figures use
  `figure_export.capture_state` and `bpy.ops.render.opengl`, with overlays hidden.
  A normal viewport callback alone does not establish capture compatibility.
- The particle renderer provides GPU state restoration and lifecycle patterns.
  Its separate floating-point pass also records a mixed-scene depth limitation.
  Reusing that pass would not resolve cube occlusion automatically.

Sources are under [the viewer](../../FRELLED%206/viewer/) and
[the probe controller](../../tools/m33_texture_probe.py). These constraints come
from the current implementation. The architecture below remains to be tested.

## Proposed renderer contract

Use a saved per-scene choice, **Eevee** or **Direct GPU**, defaulting to Eevee.
“Eevee” retains its current automatic lookup/existing-shader selection.
“Direct GPU” initially applies to single-volume, full-precision PNG8/PNG16 3D
display with the existing lookup appearance. Other combinations use Eevee and
show the active renderer and a concise reason. The saved preference and active
renderer are distinct, so temporarily entering 2D does not lose the preference.

Place “Renderer” and “Viewport pixel size” in two labelled columns in
“Encoding and performance controls”. The pixel dropdown occupies one column.
Check normal and narrow sidebars for readable labels. Reuse Blender's pixel-size
setting, with explicit behaviour for “Automatic”. Whether the direct pass can
honour its resolution choices is part of 39A, rather than an assumed Eevee effect.

Keep the existing meshes, materials and source images available for selection,
fallback and captures. Suppressing native cube drawing must preserve selection
outlines and selectable objects. Build runtime GPU resources from the images
already loaded by FRELLED, including packed images. Do not require FITS access,
new persistent atlas files or a new durable image-repository format.

Prefer paged scalar textures with nearest sampling and a shared transfer lookup.
Choose page dimensions from device limits and a bounded memory budget. Preserve
slice order across page boundaries in both viewing directions. Prepare resources
when data change, rather than uploading pixels or reading buffers every redraw.
GPU capability, allocation or compilation failures must restore Eevee with a
visible status, without repeated allocation attempts on every frame.

## Milestones and acceptance

### 39A validate drawing and compositing

Build a bounded renderer experiment using production-loaded M33, the production
lookup and production geometry. Compare against **current Eevee lookup**, at
matched view, appearance and pixel size. Include both sides of all projections,
orthographic and perspective views, greyscale and colour, faint emission and live
opacity. Check exact scalar reconstruction and lookup indexing independently of
the final image. Include synthetic asymmetric tiles to expose flipped or adjacent
atlas samples, page boundaries and sparse physical slice indices.

Determine where the pass runs relative to depth, colour conversion and overlays.
Compare drawing into the active framebuffer with floating-point accumulation
before committing to either approach. Check an opaque object in front of, inside
and behind the cube, background composition, selection outlines and resizing.
Resolve or isolate the earlier faint-emission discrepancy. Define and justify
image tolerances before accepting comparisons, including faint-signal regions.

**Exit:** a documented drawing approach with numerical and visual evidence, known
depth/precision constraints, device-limit handling and an initial memory budget.
Document depth differences for visual review. Rhys's performance priority allows
imperfect occlusion as an optional tradeoff before production integration.
A small Gallifrey package is useful here only if driver behaviour or the retained
performance advantage is uncertain. It is not yet a full-viewer acceptance test.

### 39B integrate the optional single-volume renderer

Add the saved choice, two-column controls, active status and eligibility/fallback
logic. Connect appearance updates, projection changes, sparse sampling, spectral
stretch, “Show FITS”, mode changes and component visibility. Respect the existing
view-update controls. Verify no duplicate native/custom cube drawing.

Own resources by dataset and GPU context as needed, keeping scene appearance
independent when images are shared. Handle scene switches/copies, multiple views,
file loading, undo/redo, dataset replacement/disposal and unregistering. Verify
packed save/reopen through `saving.save_project`, including missing external
images. Handle resource invalidation without saving GPU handles or stale pointers.

**Exit:** an opt-in production viewer for the eligible simple scene, with tested
switching and failure recovery. Unsupported scientific transfer/mode combinations
must trigger a visible fallback. Known occlusion differences may remain available
as a documented performance tradeoff, subject to Rhys's visual review.

### 39C integrate clipping and mixed scenes

Support viewport and region/camera clipping using the existing definitions.
Check axes, regions, annotations, maps, contours, surfaces, survey images,
particles and vectors, with opaque and transparent objects on both sides of the
cube. Opaque depth testing alone does not establish correct transparent ordering.
Document differences from independently composed transparent passes. Imperfect
occlusion alone need not force Eevee when Rhys accepts the visual tradeoff.

Establish an explicit figure/animation policy. Direct rendering may remain an
interactive option while exports temporarily use Eevee, provided that route is
visible, captures match the accepted appearance and all state is restored on
success, cancellation and failure. Test figures, clipped regions and a short
animation through their actual production paths.

VR initially uses Eevee until eye matrices, projection choice and callback
behaviour have dedicated evidence. No headset optimisation is implied by this
stage. Float images, half precision, velocity colours, paired components and
multiple volumes may likewise retain their existing renderer. Expanding shader
coverage is separate work unless needed to make the optional path useful.

**Exit:** a tested support/fallback matrix, preserved scientific selection and
interaction, correct supported coexistence and reliable captures.

### 39D assess Gallifrey performance and choose the default

Provide one bounded full-viewer package after local correctness checks. Compare
Direct GPU against production Eevee lookup using M33 and a representative cube
chosen by Rhys, matched view/settings and the useful pixel sizes 1 and 2. Include
rotation, pan, moderate zoom, projection transitions and live appearance changes.
Use short repeated comparisons with pauses, recording visual quality, perceived
responsiveness, loading/switching cost, memory and any errors. Avoid stress cubes.

Separate callback timing, GPU work and presented-frame measurements. The earlier
probe callback includes scheduling/readback and is not a measured FPS. Do not add
synchronous readbacks to the normal display path merely to obtain a timing.

**Exit:** retain the option, revise it or recommend a default based on correctness,
coverage and sustained practical benefit. Any default change follows Rhys's review
of those results. A substantial gain over the old full graph alone is insufficient.

## Execution and handoff

Implement one milestone at a time, with focused checks and a local commit for
each reviewable boundary. Gallifrey testing is most valuable after 39C, with an
earlier 39A checkpoint only when it can settle a specific uncertainty.

Use `work_paths` under a short root such as `../Beta Release Testing/G39/` for
future disposable checks. Check expected generated path lengths first and prepare
separate existing user-resource directories before launching Blender. Record test
output size separately from source changes. Retain existing inputs, repositories,
packages and evidence. No installation rebuild or publication is part of this plan.

**Current validation:** see the [39C result](RESULT_39C.md). 27 new 39C checks,
the updated 51-check integration suite and 14 controlled opaque/map checks pass.
Bounds retains selection. Rhys's large-cube/opaque review is positive. Integrated
Gallifrey performance remains unmeasured. The support matrix records remaining
occlusion, overlay and display-transform limits.
