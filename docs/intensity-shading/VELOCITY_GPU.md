# Direct GPU velocity shading — 4 December 2026

## Behaviour and scope

The existing "Velocity colour map" checkbox now works with Direct GPU for a
single volume. Enabling it silently selects "Standard accumulation" and stores
the previous intensity method. Disabling it silently restores that method.
Choosing another intensity method while velocity shading is enabled opens
"Disable velocity shading?". "Cancel" leaves both settings and the stored method
alone. "Disable velocity shading", on the right, disables velocity shading and
applies the requested intensity method. Selecting Standard again does nothing.

No renderer change or renderer-return offer accompanies these operations.
Eevee uses the same reversible intensity policy. The established automatic 2D
Eevee / remembered 3D renderer policy remains. Each mode and volume owns its
remembered intensity choice, and that choice is saved in the project.

Velocity remains unavailable with several loaded volumes, as before. Removing
another volume can restore the retained volume's velocity display directly on
GPU. This work does not add velocity colouring to Maximum, Sum, Mean, Median or
Minimum, multi-component display, GPU figure export, or GPU 2D rendering.

## Implementation

- `viewer/velocity.py` manages the reversible intensity state. The saved
  `velocity_intensity` and `velocity_intensity_saved` fields distinguish a
  remembered choice from an inactive/default field. Repeated enable assignments
  retain the original choice.
- `viewer/modes.py` includes those fields in display snapshots and restores old
  banks with explicit defaults. Older enabled velocity settings adopt Standard
  and remember their preceding method. Inactive old banks cannot inherit the
  active mode's remembered choice.
- `viewer/ui.py` keeps the standard checkbox and invokes the intensity menu
  operator. `auto_data_levels.py` requests confirmation before the change, and
  `renderer_transition.py` applies the approved change through the existing
  first-ready-draw interface lock. The shared native dialog footer supplies the
  existing green buttons, with the affirmative action on the right.
- `viewer/direct_gpu.py` no longer treats velocity as an Eevee-only setting.
  Velocity uses the continuous scalar transfer for PNG8/PNG16 as well as float
  TIFF/EXR. Native Eevee's velocity branch remains authoritative and connected.
- `viewer/slice_gpu.py` reads the existing `FrelledSpectral` UVs in polygon order.
  Its velocity shader uses `floor(q * Nz)`, clamped to the original channel
  count, followed by the same `channel / Nz` categorical colour lookup as Eevee.
  These UVs are independent of spectral stretch and sparse sampling. Intensity
  supplies opacity, including encoded-zero masking, range/log mapping,
  brightness/contrast when "Affect transparency" is enabled, and "Clip Alpha".
  The channel colour replaces the normal colour and tint, matching Eevee's 3D
  velocity material. Changes to the velocity colour scheme refresh its small
  GPU texture. Closing the renderer releases that texture and its attributes.

No FITS values, export encodings, scalar images, scientific map calculations or
saved user preferences are changed by velocity shading.

## Validation

Blender 5.2.1 / RTX 2060 / OpenGL results:

| Check | Result |
| --- | --- |
| Dedicated velocity suite, including 24 independent numerical cases and three native Eevee renders | [75 passed](velocity-evidence/velocity.json) |
| Existing GPU failure and confirmation checks | [19 passed](velocity-evidence/confirmation.json) |
| Existing renderer/intensity transition and input-lock checks | [26 passed](velocity-evidence/transition.json) |
| Updated temporary-renderer return checks | [38 passed](velocity-evidence/returns.json) |
| Updated 2D/3D renderer policy, native controls and Blink checks | [43 passed](velocity-evidence/policy.json) |

**Total: 201 assertions passed.**

The independent numerical cases pass their absolute tolerance of 0.00003.
The native material comparisons differ by less than 0.00035 in scene-linear
RGBA, consistent with the precision of the native render. The production M33
lifecycle uses its retained PNG16 images. Float scalar values and logarithmic
storage/opacity are exercised through the common continuous shader probes.
No separate production TIFF/EXR reload was performed in this assignment.

The [dedicated log](velocity-evidence/velocity.log) includes the native sample
values. Successful sources are P61 `velocity-r10`, `confirmation-r1`,
`transition-r1`, `returns-r1` and `policy-r1`. The controller accepts
`-Check velocity`, `confirmation`, `transition`, `returns` or `policy`.

Reviewed final controls:
[confirmation](velocity-evidence/confirmation.png),
[velocity and intensity panels](velocity-evidence/panels.png).
Aligned M33 comparisons:
[XY GPU](velocity-evidence/XY-gpu.png), [XY Eevee](velocity-evidence/XY-eevee.png),
[XZ GPU](velocity-evidence/XZ-gpu.png), [XZ Eevee](velocity-evidence/XZ-eevee.png),
[ZY GPU](velocity-evidence/ZY-gpu.png), [ZY Eevee](velocity-evidence/ZY-eevee.png).

The dedicated suite is `tools/check_velocity_gpu.py`, launched through
`tools/run_velocity_gpu.ps1`. It uses the established external Blender with
isolated resource directories and numbered runs beneath
`../Beta Release Testing/P61/`. The retained P55 M33 project is opened without
saving it. Save/reopen uses a new disposable `v.blend` through
`viewer.saving.save_project`.

Known-value tests exercise all three channel-coordinate patterns, two colour
schemes, both slice orders, linear/logarithmic storage and live opacity mapping,
non-neutral brightness/contrast/tint, Clip Alpha and encoded zero. Three tiny
Eevee renders compare the real native material graph with GPU slice accumulation.
Live M33 checks cover all six starting intensity methods, repeated enable,
restoration, original channel UVs under stretch, live colour changes, 2D/3D,
native confirmation buttons, save/reopen, old banks, remaining-volume restoration
and GPU resource cleanup.

The initial native fixture assigned its scalar pixels before setting the image
colour space, which reset that generated buffer. Correcting the fixture made
the native comparison meaningful. Other intermediate checks were corrected to
wait for redraw after a repeated assignment, inspect the drawn projection's
updated colour texture, and keep the surviving Blink volume visible during its
removal check. Early logs remain in P61. A shared transfer method also needed
to tolerate the reduction renderer, which has no velocity attributes.

## Practical limits

Velocity follows original channel order, as in Eevee. It does not interpret WCS
velocity direction. Existing transparent sorting, occlusion and colour-management
limits still apply. Dense/high-opacity native viewport comparisons can differ
more visibly than the small material-reference renders. Settled, aligned M33
comparisons at opacity 0.1 were inspected in XY, XZ and ZY. These are bounded
appearance checks, not a new FPS or scientific-analysis benchmark.

No native Linux or headset check, installed extension, release ZIP or remote
branch update is part of this assignment.
