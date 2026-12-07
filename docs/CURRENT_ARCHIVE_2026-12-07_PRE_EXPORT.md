# Current handoff — Direct GPU export scope, 7 December 2026

## Scope and next action

Rhys accepts Direct GPU as the default renderer, the multi-volume renderer
dropdown, Blink mode, automatic Eevee in 2D with the remembered renderer restored
in 3D, and explicit choices for remaining incompatible settings. Rhys has also
reviewed Direct GPU velocity shading and accepts it without changes.

The existing "Velocity colour map" checkbox silently selects "Standard
accumulation" and remembers the preceding intensity method. Disabling velocity
shading silently restores that method. Selecting another intensity method asks
"Disable velocity shading?". "Cancel" leaves both settings and the saved choice
alone. "Disable velocity shading", on the right, disables velocity shading and
applies the requested method through the existing first-ready-draw interface
lock. Selecting Standard again makes no change. No renderer switch or renderer
return prompt accompanies velocity toggles.

The remembered method belongs to each display mode and volume and survives
save/reopen. Older enabled velocity settings adopt Standard and remember their
preceding method. Explicit defaults keep inactive old banks from inheriting
another mode's remembered choice. Velocity remains unavailable with several
loaded volumes. Removing another volume can restore the retained volume's
velocity display directly on GPU, subject to its existing eye visibility.

**Next assignment:** the final part of Stage 40 is saving Direct GPU figures
and animations with the selected intensity method or velocity shading. Rhys
prefers offscreen GPU rendering, with viewport capture as a fallback. Output
beyond approximately 4K is unnecessary. Existing limitations on occlusion between
particles and FITS volumes remain accepted. Preserve the usual figure cameras,
clipping, axes, annotations and animation workflow. Advanced combinations of
velocity colours with other intensity methods remain outside scope.

Begin with a bounded offscreen feasibility check, then integrate the supported
route. The existing GPU particle capture in `viewer/particle_animation.py` is a
useful precedent. Shared capture state is in `figure_export.py`, with frame
capture in `animation_recording.py` and `animation_frames.py`. FITS shaders already
produce offscreen textures. Camera matrices, scene composition, colour management,
antialiasing and cleanup still need validation. No export implementation or new
export tests were performed during the options discussion.
[Velocity implementation and checks](intensity-shading/VELOCITY_GPU.md).

## Implementation and accepted behaviour

`viewer/velocity.py` manages the reversible intensity state. `modes.py` snapshots
the two hidden saved-state fields. `ui.py` retains the standard checkbox and
invokes the intensity menu operator. `auto_data_levels.py` requests confirmation.
`renderer_transition.py` applies the approved change, and the shared native
dialog footer retains the established green buttons and right-hand action.

`direct_gpu.py` no longer treats velocity as an Eevee-only setting. Velocity uses
the continuous scalar transfer for PNG8/PNG16 and float TIFF/EXR. `slice_gpu.py`
passes the existing original-channel `FrelledSpectral` UVs to the GPU shader,
using the same discrete channel colour lookup as Eevee. Spectral stretch and
sparse sampling do not redefine those channels. Intensity supplies opacity,
including range/log mapping, encoded-zero masking, Clip Alpha and
brightness/contrast when "Affect transparency" is enabled. Channel colour
replaces the normal colour/tint. Colour-scheme changes refresh the small GPU
texture, which is released with the renderer.

**Direct GPU remains the new-viewer default**, with Standard as the default
intensity method. Explicit stored renderer/intensity choices remain, except
while velocity shading temporarily requires Standard. The maintained empty
template has neither choice stored, so it needs no edit.
[Defaults, controls and renderer returns](intensity-shading/GPU_DEFAULT_AND_RETURNS.md).

2D uses Eevee and shows "Switched to Eevee for 2D" in "Main data controls" when
leaving GPU. Returning to 3D restores its renderer without a ready message.
Accepted approximate colour is retained. The renderer menu is disabled in 2D.
Empty viewers follow the same policy. GPU drawing and return prompts do not
activate in ordinary Blender scenes.

Blink mode is optional in Eevee and forced under GPU. One visible volume is
retained, preferring the active visible one. Selecting another eye hides the
preceding volume. Disabling Eevee Blink mode retains present choices and permits
overlays. "Multi component" requires Eevee and disables GPU selection.
[Mode/status and Blink implementation](intensity-shading/MODE_RENDERERS_AND_BLINK.md).

Half precision, simplified viewport shading and VR retain their entry
confirmations. Accepted temporary switches remember their reason. Removing the
blocker can offer "Restore Direct GPU?" with "Continue with Eevee" and "Restore
Direct GPU". Outside clicks and Escape leave that choice pending. Other blockers
defer it. Explicit renderer choices clear the remembered return. Load/undo/redo,
unregistration and scene removal invalidate stale callbacks.

Standard retains ordered slices. Maximum selects the largest encoded scalar
with existing geometry and applies the display transfer. Other reductions retain
rays, exact Median, unweighted Sum, finite masks and full spatial resolution.
Perspective opaque depth uses scaled reciprocal camera distance.
[Occlusion and Maximum](intensity-shading/OCCLUSION_AND_MAXIMUM.md),
[perspective repair](intensity-shading/PERSPECTIVE_FIXES.md).

## Validation and practical limits

The dedicated velocity suite passes **75 assertions** on Blender 5.2.1 / RTX 2060 /
OpenGL. It includes independent channel/opacity values, three native Eevee
material-reference renders, all six starting methods, repeated enable, live
colour changes, stretched original UVs, 2D/3D, both native popup buttons,
save/reopen, old banks, remaining-volume restoration and GPU resource cleanup.
The tiny native references agree closely. Settled M33 XY/XZ/ZY comparisons and
the popup/panels were inspected. Dense/high-opacity native viewport comparisons
can differ more visibly because of existing transparency behaviour. The related
GPU-failure (19), transition (26), renderer-return (38) and mode/Blink (43)
regressions also pass, giving **201 assertions**. Receipts are in the report.

Tests use isolated resources and numbered outputs beneath
`../Beta Release Testing/P61/`. The retained P55 project is opened without
saving it. A disposable project copy exercises save/reopen through
`viewer.saving.save_project`. FITS, shared PNGs, project assets and normal
preferences are preserved. No new FPS, native Linux or headset run was performed.
Earlier simulated VR checks do not replace a real headset/server-stop check.

Live levels, independent ranges, logarithmic mapping, brightness, contrast, tint
and clipping remain. Auto data levels uses the central 98% of finite projected
intensities, with Maximum as the reference for Eevee and Standard. Figures and
animations retain their temporary Eevee capture route. The non-reproducible
VLAGPS Maximum-to-Standard Vulkan device-loss report remains unresolved.

## Release and continuity

Development remains on `phase3-project-assets`. No push, installed extension or
release ZIP update is authorised here. The public beta is the sole origin.
Phase 5 remains accepted at `phase-5-complete`, and main retains Phase 2.
[Git scope](LOCAL_GIT.md), [storage](phase5-developer-tools/stage27/README.md).
The [preceding handoff](CURRENT_ARCHIVE_2026-12-04_PRE_VELOCITY.md) preserves the
pre-velocity state. Preserve FITS, immutable PNGs, project assets and selection.
