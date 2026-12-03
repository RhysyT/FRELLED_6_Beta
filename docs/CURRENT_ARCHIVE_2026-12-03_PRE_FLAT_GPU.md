# Current handoff — renderer transition lock, 2026-12-02

## Scope and next action

Rhys confirms that the repair after production intensity checkpoint `3837680`
removed the severe perspective/zoom artifacts. He reports good basic viewing on
M33 and VC1, including maps, contours, surfaces and newly visible isosurfaces.
He also confirms that the subsequent surface-occlusion repair appears complete,
and Maximum performs indistinguishably from Standard on VC1. VLAGPS improves.
He reports useful enhancement of faint detections, and is considering Maximum
as default after further checks. **The default is not changed.**

**Unresolved Vulkan report:** switching VLAGPS from Maximum to Standard once
produced continuous `VK_ERROR_DEVICE_LOST` messages, requiring Blender to close.
The sequence is not reproducible. Resource lifetime, transient memory pressure
or a driver/backend fault remain hypotheses. The new interface lock isolates
user input, not a diagnosed Vulkan cause. Automated evidence uses OpenGL.

Perspective opaque depth now uses scaled reciprocal camera distance, retaining
precision with the existing 0.001/10000 clipping range. Standard keeps its ordered
slice renderer and the `f74b59f` blocker-recognition policy. Maximum now selects
the largest encoded scalar by drawing existing slice geometry, followed by the
unchanged display transfer. It shares scalar pages and finite masks. Other
reductions retain rays. No occlusion toggle was introduced.

**Next:** Rhys will begin a new conversation for Direct GPU figures and flat 2D
support after reviewing the interface lock. Neither feature is implemented here.
He explicitly retains the export range policy and manual negative-range override.
[Loading policy](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md).
Eevee remains the default renderer and Standard the default intensity method.
No installed extension, release archive, public documentation or remote branch
was updated. [Implementation and evidence](intensity-shading/OCCLUSION_AND_MAXIMUM.md).

## Rendering paths and accepted controls

`renderer_transition.py` guards renderer/intensity menu changes through the first
ready draw in the initiating window. It reuses the disabled FRELLED panel state
and consumes mouse/wheel/keyboard input. Confirmed Eevee changes are covered too.
Cancellation/failure/loading/unregistration release its timer, callback and cursor.
Median now warns, "Warning : can be much slower than the other shaders."
[Implementation and checks](intensity-shading/TRANSITION_LOCK.md).

`viewer/projection_gpu.py` retains paged ray reductions over actual sparse plane
positions. `projection_raster.py` implements accelerated Maximum using the same
textures and quads. It uses float32 scalar depth selection, distinct from opaque
object depth, then decodes and transfers the winner. Forward screen equations
avoid inaccurate interpolated UVs. Added targets are bounded, with large targets
retaining rays. Count diagnostics still use rays. There is no spatial-resolution
reduction or statistical approximation. Ray Maximum/Minimum decode only their
winning scalar. Sum/Mean decode every sample and Median retains exact ranks.

`opaque_gpu.py` caches recognised opaque geometry, scientific-map alpha holes
and clipping coefficients. Perspective stores reciprocal camera distance.
`slice_gpu.py` compares it before transferring Standard's fragments. Orthographic
views retain ordinary depth. Reductions recognise meshes without material slots,
while Standard deliberately skips those, matching `f74b59f`. That commit already
had a depth pass. Restoring its recognition policy was not evidence of a separate
cheaper occlusion algorithm.

The opaque-object pass stops FITS behind a surface from covering it. FITS in
front may still cover it. The pass is unnecessary for an isolated FITS volume.
Its cost depends on opaque geometry, target size and mesh-cache rebuilds. General
transparent sorting, exact mixed-colour parity and overlay occlusion remain limited.
New Maximum's scalar-selection depth buffer serves a different purpose.

Display controls retains Maximum, Sum, Mean, Median, Minimum and Standard beside
"Colour scheme" for Direct GPU. Display transfers, independent colour/opacity
levels, logarithmic mapping, brightness, contrast, tint, opacity and clip alpha
remain. Sum is unweighted and has expanded live limits. "Auto data levels" uses
the central 98% of finite projected intensities. Rhys selected projected Maximum
as the fitting reference for Eevee and Standard. Help additions remain placeholders.

`projection_data.py` retains compressed original finite masks on image datablocks,
including packed/offline reuse. No shared PNG or bundle is rewritten. Older data
without masks needs the original FITS source once. Existing encoding limits remain.

Unexpected GPU failures offer "Switch to Eevee" or "Cancel". Accepting explicitly
selects Eevee and Standard. Cancel keeps GPU and restores the preceding working
method where possible. Otherwise FITS stays suppressed with "GPU unavailable"
and a reason. Approximate colour retains its existing proceed-anyway confirmation.
Automatic perspective switching remains disabled for the session and restored
on teardown. Explicit projection toggling remains available.

## Validation and practical limits

The small opaque-box oracle reproduces pre-repair errors of up to 37 slices.
Afterward, 32 comparisons differ by at most one slice in under 0.1% of rays per
view. Sixteen checks cover accelerated Maximum visibility/values. Orthographic
and perspective views, two near distances, two camera distances and aligned/rotated
boxes are covered. Native rasterisation and ray sampling are not pixel-identical.

The preceding rendering suite records 397 assertions, including 270 reduction
comparisons, eighteen finite-mask checks and 108 accelerated Maximum value/mask
assertions. Production M33 passes 45 perspective comparisons and eighteen
renderer/navigation/lifecycle assertions. The nineteen GPU confirmation checks
also pass. Solid region-material screenshots were inspected in Standard, Maximum
and Mean. Five further Maximum transfer/automatic-level/resource checks pass.

This UI task passes 26 native transition checks and reruns the nineteen GPU
confirmation checks successfully. Disabled/enabled panels were inspected.
An initial timer-event compatibility issue was corrected. Outputs/configuration
are isolated under P58. Shader correctness and timings were not rerun here.

Full-resolution VC1 timing uses all 1,543 XY planes on the local RTX 2060/OpenGL.
Maximum's GPU stage improved by about 3.8–7.9 times, excluding native scene drawing
and composition. These are not viewport FPS. Face outputs match exactly. A few oblique pixels differ
only within independently checked nearest-pixel ambiguity. Linux, Gallifrey and
general transparent-scene performance remain untested.

Outputs and profiles are isolated under `../Beta Release Testing/P57/`. The retained
P55 project was opened without saving. FITS inputs, shared PNGs, project assets and
normal preferences were preserved. Reports retain raw checks, timings, screenshots
and failed fixture/prototype details. Previous [integration](intensity-shading/README.md)
and [perspective/navigation repair](intensity-shading/PERSPECTIVE_FIXES.md) reports
retain preceding checks. Figures/animations still export through Eevee/Standard.

## Release and continuity

Development remains on `phase3-project-assets`, with Phase 5 accepted at
`phase-5-complete`. Main retains Phase 2. The public beta repository is the sole
origin. No push is authorised here. [Git scope](LOCAL_GIT.md).
The public-release work and local Help remain unchanged by this follow-up.
[Release report](stage49-public-release/README.md), [local Help](local-help-menu/README.md).
Preserve scientific/selection behaviour, supplied FITS, immutable PNGs and project
assets. [Storage](phase5-developer-tools/stage27/README.md).
