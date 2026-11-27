# Stage 39C clipping and capture result

27 November 2026. **Accepted within the performance-first support matrix below.**
Rhys confirms smooth region clipping of large VC1 data even during real-time
scaling, and correct camera views. Rhys accepts the opaque implementation: no appreciable performance
difference on his machine, correct cuboid regions and useful opaque/transparent
plane maps. Isosurfaces remain hidden by the cube in his review, and Eevee is
unaffected. **Eevee remains the default. Direct GPU is retained as an option.**
General transparent ordering remains explicitly deferred.

Small follow-up: enabling "Region clip" switches the single active selected
region to "Wire" once. The user can change its display afterwards. Disabling
clipping does not restore an old display choice. Enabling with multiple selected
regions makes no display change. The tooltip describes this behaviour.
[Five background Blender checks](evidence/39c/wire-check.json) pass, including
manual override, disabling/re-enabling and multiple selection. The isolated
`G39/c1g` job wrote a small log and report, then exited.

## Clipping

Direct GPU now uses the existing viewport, selected-region and figure-camera
definitions instead of switching the entire scene to Eevee for clipped views.
`gpu_clipping.py` converts world-space planes into each object's local coordinates
and caches a small uniform buffer. The volume shader discards fragments outside
up to six viewport and six region planes. No clipping loops run when the active
plane count is zero. Native source geometry, selection and saved settings remain.

Viewport planes use the same signed-distance tolerance as `view_clipping.py`.
Region/camera planes come directly from `figure_capture.box_parameters`, including
the evaluated bounding box, transform and tolerance. Combined clipping intersects
the two definitions. Region/camera clipping affects FITS only. Viewport clipping
also clips opaque depth blockers, avoiding invisible surfaces hiding the cube.
The depth helper recognises the existing viewport-clipping material wrapper.

Four matched native/direct M33 comparisons pass their predeclared whole-image
mean RGB limit of 0.008 on the 0–1 scale. Recorded means are about 0.00050 for
viewport, 0.00017 for rotated-region, 0.00011 for combined and 0.00041 for camera
clipping. These image averages do not establish exact boundary-pixel equality.
The transformed-plane numerical check also passes. See
[metrics](evidence/39c/metrics.json) and the visually inspected
[native](evidence/39c/combined-eevee.png)/[Direct GPU](evidence/39c/combined-gpu.png)
combined views.

## Captures and coexistence

Still images and animations explicitly use Eevee while Direct GPU is requested.
The figure and animation panels now say so. The existing capture suspension
restores native drawing and the saved renderer request. A clipped still image
passes a direct comparison with an Eevee-requested production export (mean RGB
limit 0.002). A two-frame rotating camera animation saves two different frames
through `animation_recording`, rather than a separate test renderer. Viewport,
camera, image/render settings, sampling and current frame are checked after
success, cancellation and an injected frame-capture failure. Direct GPU resumes.
The [still](evidence/39c/clipped.png) and
[second frame](evidence/39c/short_0002.png) were visually inspected.

| Component/path | Supported behaviour and limits |
| --- | --- |
| Single full-precision PNG8/PNG16 3D | Existing scalar/lookup scope and neutral Standard/sRGB remain |
| Viewport, selected-region and camera clipping | Direct GPU active, including combined viewport/region clipping |
| Solid regions and recognised opaque mesh materials | Cached depth blocking, with inherited colour-composition and edge differences |
| Opaque scientific maps | Valid and invalid pixels remain opaque, as accepted in the preceding change |
| Opaque surveys | Their direct Emission output is recognised for depth. Offline material check passes |
| Transparent plane maps/surveys | Useful in Rhys's review. Not a claim of general interleaved transparent ordering. Transparent survey output is excluded from opaque depth |
| Mesh annotations | Recognised opaque materials can block the cube. Arrow fixture draws |
| Native axes, text annotations, curve contours and wire regions | Remain native. Curves/text/wires are not opaque mesh blockers and may be attenuated/covered. Existing axes and text/arrow fixtures were reviewed |
| Isosurfaces/complex materials | Rhys reports isosurfaces hidden until FITS is disabled. Retain the accepted limitation rather than implement general transparent sorting |
| Particles and vectors | Actual GPU render classes draw without fallback in the offline mixed fixture. Independent passes do not establish mutual transparent occlusion or full capture parity |
| Figures and animations | Eevee capture route, tested restoration on success/cancellation/failure |
| VR, other formats/precision, velocity colouring, paired/multiple volumes, unsupported colour management | Existing explicit Eevee fallbacks retained |

The [mixed fixture](evidence/39c/mixed-products.png) uses actual annotation,
survey, particle and vector classes with tiny offline arrays. It exercises
drawing coexistence, not network survey retrieval or a particle-application
regression. The earlier 51-check integration suite passes again with its clipping
expectation updated to require Direct GPU activation. Selection, copies, undo,
packing/reopen, multiple views, capture suspension and teardown retain evidence.

## Optional artifact and cursor investigation

Six monkey captures cover three view rotations at pixel sizes 1 and 2. The
[pixel-size-1](evidence/39c/monkey-1-0.png) and
[pixel-size-2](evidence/39c/monkey-2-0.png) views were inspected. They show the
expected sampling/silhouette differences, but do not establish a single cause
for Rhys's variable mesh artifacts. Native anti-aliasing and the independently
sampled depth/volume image can disagree near edges. The existing mixed colour
composition can also differ within a surface. No speculative depth bias or
expensive anti-aliasing pass was added. The reported artifacts remain a known,
accepted limitation rather than a fixed bug.

The cursor is still below the final custom composition. Its apparent loss at high
opacity follows that draw order, not a meaningful cursor depth test. There was
no small verified way to redraw Blender's exact native cursor above this pass.
Moving the entire pass earlier risks the accepted colour/precision path, and a
replacement cursor would introduce another UI drawing implementation. Neither
was included. This remains Rhys's non-critical nice-to-have.

## Validation and delivery

[27 Stage 39C checks](evidence/39c/report.json),
[51 integration checks](evidence/39c/integration.json), plus the 14 controlled
opaque/map assertions with the new uniform-buffer shader in job `c1a` pass.
No large-file, Gallifrey, TIMEYWIMEY, VR or full scientific regression run is
claimed. Rhys's manual observations above are distinct from automated evidence.

Six isolated jobs `G39/c1a`–`c1f` retain about 72 MB. `c1b` stopped on a test-region
name that lacked the required numeric suffix. It passed after correction.
Later runs add stronger moving-frame, mixed-product and capture-state checks.
Maximum actual ordinary path length was 110 characters (195 anticipated). All
six task-owned Blender processes exited. No installer, package or push.

Next action: Rhys's Gallifrey comparison (39D), when he is next in the office.
No probe or package preparation is requested now.
The default/optional choice is accepted and does not require another benchmark
to decide it. A future cross-platform performance package is separate scope.
