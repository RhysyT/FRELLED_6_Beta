# Perspective rendering, Standard accumulation and navigation

2 December 2026. Follow-up to production checkpoint `3837680`. Ready for
Rhys's visual review of the rendering and navigation changes. Larger-cube
performance remains unmeasured.

The later [occlusion and Maximum follow-up](OCCLUSION_AND_MAXIMUM.md) repairs
opaque-surface perspective precision and measures accelerated Maximum on VC1.
The checks below describe this earlier repair checkpoint.

## `viewer/projection_gpu.py`

The production M33 project reproduced the large rectangular artifacts in
perspective, including the zoomed-out case. FRELLED uses a near/far clipping
range of 0.001/10000. Inverting that combined view/projection matrix in float32
and unprojecting its endpoints loses the precision needed for individual pixel
samples. The original small perspective tests did not exercise this range.

The shader now intersects the two screen planes directly using the forward
view/projection matrix. Its ray starts at coordinate zero along the active slice
axis, near the volume rather than at a distant clipping endpoint. The original
near/far, positive camera depth, opaque depth and user clipping planes bound
that ray. Reduction, finite masks, encoded pages and display transfer are unchanged.

## `viewer/direct_gpu.py` and `viewer/opaque_gpu.py`

Standard accumulation uses the original ordered-slice Direct GPU renderer.
It remained on Direct GPU in the retained M33 reproduction, including repeated
switching from other intensity methods. Rhys's reported Standard fallback was
not reproduced, so no particular runtime exception is claimed as its cause.

Standard now explicitly selects the blocker-recognition policy at `f74b59f`.
That commit already used cached opaque-mesh depth drawing. The subsequent change
added recognition of meshes without material slots. Standard again skips those
objects, while reductions retain the newer policy. Both paths recognise supported
opaque material graphs and scientific-map alpha holes. The ordered-slice source
itself is unchanged from `f74b59f`. This is not evidence that the two policies
have substantially different performance. The reductions also perform different
rendering work, independently of occlusion.

## `viewer/runtime.py` and `viewer/__init__.py`

FRELLED disables Blender's automatic perspective switching for its session.
Native orbit preserves both orthographic and perspective mode. Explicit projection
toggling remains available. Preference autosaving stays disabled, and unregister
restores the original automatic-perspective setting. Registration/setup can run
again without losing that original value.

## `viewer/encoding_controls.py` and failure handling in `viewer/direct_gpu.py`

Rhys clarified that a genuine Direct GPU failure should offer "Switch to Eevee"
and "Cancel", following the existing incompatible-setting confirmations.
Unexpected drawing errors and persistent unsupported viewport conditions now
queue that confirmation outside the draw callback. Accepting explicitly selects
Eevee and Standard accumulation. Cancelling keeps Direct GPU and restores the
last successfully drawn intensity method when available. If no working method
is available, FITS stays suppressed and the renderer menu reads "GPU unavailable"
with the reason below it. Native Eevee materials are not silently restored.

Requests are deduplicated and stale dialog responses are rejected. A cancelled
condition is not repeatedly presented while the same problem persists, including
when rejection has restored a different method. Correcting an unsupported
viewport setting or explicitly retrying the renderer can recover GPU drawing.
The existing "Use Direct GPU anyway" colour-approximation confirmation is retained.
Transient loading/preparation and intentional image capture/background rendering
retain their existing paths. This change concerns viewport failure handling.

`tools/check_gpu_confirmation.py` passes nineteen focused checks, including
injected draw/capacity failures, Cancel recovery, explicit Eevee selection,
unrecoverable suppression, deduplication, stale responses, incompatible viewport
recovery and the existing approximate-colour prompt. The native confirmation and
affected renderer panel were inspected. The first test fixture injected its error
before initial projection warming completed. That fixture was corrected to prepare
the projection renderers before exercising the error handler.

[Confirmation results](perspective-evidence/confirmation.json),
[native popup and unavailable renderer panel](perspective-evidence/confirmation.png).

## `tools/check_intensity_perspective.py`

The production M33 fixture is the retained
`../Beta Release Testing/P55/intensity/Project/Intensity.blend`. It was opened with
trusted startup and never saved by these checks. Configuration, scripts, datafiles,
extensions and outputs were isolated under `../Beta Release Testing/P56/`.
Generated output paths were checked below 240 characters. Supplied FITS,
normal preferences, shared images and project assets were not changed.

The unchanged renderer first failed all 30 comparisons at the original two zoom
distances. The initial maximum errors included 0.64 for Maximum at normal zoom
and 0.34 when zoomed out, against a source display interval of 0.001 to 1.

With the replacement calculation:

- 45 comparisons cover all five reductions, all three production projection
  stacks, and perspective distances of 0.4, 1 and 4 times the framed distance.
  Every ray count agrees exactly with an independent float64 NumPy reference.
- Values agree away from nearest-pixel boundaries. A sample within 0.001 pixel
  of an integer image coordinate is excluded from that value comparison because
  nearest-pixel sampling is discontinuous there. At most 184 of 1147 rays were
  excluded in a view. The largest retained absolute error is 0.00000215.
  Unfiltered errors are retained in the record rather than hidden.
- The existing independent suite passes 270 reduction comparisons and eighteen
  finite-mask checks (289 assertions including its aggregate check). Its largest
  absolute value error is 0.00000346. This includes orthographic, reversed,
  clipped, sparse and opaque-terminated rays across all supported encodings.
- Eighteen additional assertions cover Standard renderer selection, old/new
  blocker recognition, production mode switching, native orbit, explicit
  projection toggling, preference preservation and re-registration.

[Perspective and navigation record](perspective-evidence/results.json),
[existing numerical suite](perspective-evidence/regression.json).
The normal-distance and zoomed-out native screenshots were inspected:
[normal distance](perspective-evidence/perspective-1.0.png),
[zoomed out](perspective-evidence/perspective-4.0.png).

No larger-cube benchmark, Linux run or general transparent-scene claim is made.
The prior save/reopen suite remains historical evidence and was not rerun here.
