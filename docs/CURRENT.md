# Current handoff — Stage 40 figure refinements, 7 December 2026

## Scope and next action

Rhys tested and accepted the Direct GPU offscreen route with standard 3D still
figures, 3D turntables, 2D heightfields and maps with annotations. The bounded
feasibility check succeeded before integration. All six intensity methods and
velocity colours use their selected
GPU shader during export. Viewport capture was not needed as a Direct GPU
fallback. Output supports up to 4096 pixels on either side, with 3840 × 2160
checked. The usual figure cameras, clipping, axes, annotations, backgrounds and
animation output/encoding workflow remain the intended interface.

**Next checkpoint:** review the four requested refinements below. This batch is
ready for review and does not close Stage 40 ahead of Rhys's decision. No further
roadmap stage is authorised. Native
Linux and other GPU/backend checks remain unperformed for this change. The
[export report](intensity-shading/GPU_EXPORT.md) contains implementation, bounds,
receipts, repeat commands and examples. The
[preceding handoff](CURRENT_ARCHIVE_2026-12-07_PRE_EXPORT.md) preserves the
pre-export state and fuller velocity discussion.

## Export implementation

`viewer/offscreen_capture.py` composes the native offscreen scene, the selected
FITS GPU pass and the existing GPU particle passes. FITS rendering uses the figure
camera's matrices and near clipping distance, the established opaque-depth pass,
viewport clipping planes and optional region bounds. Scene-linear colour is
saved through Blender's existing colour management once. The interactive GPU
compositor's display compensation is not part of export.

`figure_export.capture_state` continues to manage axes, material clipping,
"Hide others", Print/blackground and temporary capture settings. It explicitly
chooses the camera's FITS projection and restores the preceding projection.
Interactive GPU drawing and polling pause only for explicit frame capture.
Recording keeps the selected GPU preview between frames, with existing
suppression restored before redraw. GPU state, temporary display settings,
owned images and the offscreen target have failure cleanup.

`particle_animation.capture` is the compatibility entry point used by both
`animation_recording.py` and `animation_frames.py`. Still figures also call the
shared helper. This corrects the related omission of GPU particles from still
figures and completes GPU-state restoration from the preceding particle helper.
Native Eevee export retains its existing viewport-operator route when no GPU
particle pass is needed. PNG/JPEG/EPS conversion and animation/movie encoding
retain their existing code. The figure and animation panels no longer claim
that saving forces Eevee or Standard accumulation.

`animation_setup.snapshot` explicitly records the selected renderer in fixed
display settings. `animation_frames.Frames` restores it. Earlier recipes without
that field retain their saved-scene choice. Intensity methods and velocity state
already belong to each volume's display bank.

## Four requested refinements

Turntable recording keeps Direct GPU active between captures, preserving the
selected intensity method in the live preview. Blackground depth now includes
evaluated visible map bounds while retaining the parent's projected silhouette.
Ordinary annotations and axes do not determine its depth. The existing sync path
updates placement after map generation, movement or visibility changes.

Altitude's stored UI range is repaired to match its declared degree range when
adopting or syncing cameras, including older saved settings. Native dragging
matches Azimuth in the focused check. The movie-path operator now uses the
existing project-folder gate and resumes its browser after project declaration
and saving. Cancellation and image-placement choices retain their existing flow.
[Implementation and evidence](intensity-shading/STAGE40_REFINEMENTS.md).

## Accepted display behaviour

Direct GPU remains the new-viewer default, with Standard accumulation as the
default intensity method. Explicit stored choices remain. The velocity checkbox
silently selects Standard and remembers the preceding intensity method per
volume and display mode, including save/reopen. Disabling velocity restores it.
Selecting another method asks "Disable velocity shading?" and cancellation
preserves both choices. Velocity remains unavailable with several loaded volumes.
Removing another volume can restore the retained volume's velocity directly on
GPU, subject to eye visibility. Advanced combinations with other methods remain
outside scope. [Velocity implementation](intensity-shading/VELOCITY_GPU.md).

2D uses Eevee, announces "Switched to Eevee for 2D" when leaving GPU, and restores
the remembered renderer on returning to 3D without a ready message. Its renderer
menu is disabled. GPU requires Blink mode and one visible volume. Eevee Blink is
optional. Multi component, half precision, simplified shading and VR retain their
existing incompatibility/return decisions. Renderer and shading changes retain
the first-ready-draw interface lock and explicit confirmations.
[Defaults and returns](intensity-shading/GPU_DEFAULT_AND_RETURNS.md),
[modes and Blink](intensity-shading/MODE_RENDERERS_AND_BLINK.md).

Standard retains ordered slices. Maximum, Sum, Mean, Median and Minimum retain
their established finite masks, full spatial sampling and reduction definitions.
Live levels, independent ranges, logarithmic mapping, brightness, contrast, tint
and clipping remain. Auto levels uses the central 98% of finite projected
intensities, with Maximum as the reference for Eevee and Standard.

## Validation and practical limits

The refinement batch passes **21 focused checks**, including native mouse drags,
real flux/peak maps, live recording redraws and project/browser continuation.
The **60 export checks** also pass against the final source. They cover known-value
camera composition, all methods, figure options, 4K output, cleanup and isolated
animation. Receipts and visually inspected examples are linked from both reports.
The initial offscreen feasibility check passed 21 assertions. The earlier
particle regression passed **58 checks**, including particle-only and mixed
FITS/particle workers. It was not repeated for this batch. The preceding
velocity/transition/return/mode suites passed 201 assertions at their own
checkpoint and were not all rerun here.

Tests use numbered disposable folders beneath `../Beta Release Testing/P62/`
and `P63/`,
isolated resource/configuration directories, and separate management settings and
repository for saving checks. The retained P55 blend is opened without saving it
and its hash is checked. New packages use disposable projects through the normal
saving API. FITS, existing PNG sets, project assets and ordinary Blender
preferences are preserved. Existing selection and outlines remain available in
viewers.

Existing approximate-colour and FITS/particle occlusion limits remain accepted.
Export requires a graphical Blender context, supplied by the normal hidden
animation worker. No new long-movie, all-methods-at-4K, native Linux, headset or
other-backend run was performed. The earlier non-reproducible Vulkan device-loss
report remains unresolved. Native scene antialiasing uses the existing offscreen
precedent. Additional FITS supersampling is not implemented.

## Release and continuity

Development remains on `phase3-project-assets`. This work authorises local
development commits, with no push, installed extension or release ZIP update.
The public beta is the sole origin. Phase 5 remains accepted at
`phase-5-complete`, and main retains Phase 2.
[Git scope](LOCAL_GIT.md), [storage](phase5-developer-tools/stage27/README.md).
