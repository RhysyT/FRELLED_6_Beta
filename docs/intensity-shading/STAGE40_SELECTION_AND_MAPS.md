# Stage 40 map controls, slice visibility and FITS selection — 7 December 2026

Rhys accepted the preceding four refinements, including Altitude dragging,
project selection from the movie browser, the live intensity-shading preview
and blackground placement. This batch addresses his next three requests.

**8 December review:** Rhys accepts the parent-slice map visibility fix. Normalised
dragging is much improved and has now been halved again at his request. FITS
editing across intensity shaders remains inconsistent and is deferred to a new
conversation for his detailed reproduction. The editing implementation and
earlier check results below are provisional evidence, not acceptance.

**8 December follow-up:** Rhys supplied the default-load/Edit Mode reproduction.
The [appearance-routing repair](STAGE40_EDIT_TRANSITIONS.md) addresses an unwanted
native accumulation draw and supersedes the deferred-investigation status above.
Manual acceptance remains pending.

## Normalised map controls

`mapping.py` supplies separate normalised aliases for the minimum/maximum fields
of image maps, contours and surfaces. They share the original saved values and
callbacks, with a soft range of 0–1. The initial UI step reduction from 3 to 1 was
followed by a further reduction to 0.5 on 8 December. "Actual" mode keeps
its preceding controls. These are soft limits: typed values are not clamped by
the new aliases, and existing generation validation is unchanged.

The initial native mouse check moved each image-map endpoint by 0.16 for a
24-pixel drag. The follow-up moves it by 0.08. The
[slider-only run](selection/STEP_HALF_RESULTS.json) passes nine checks, covering
all six aliases, soft limits and native drags. Its
[log](selection/STEP_HALF.log) records the measured values. It does not exercise
object editing. The preceding full suite also checked saved values and reopen.

## Region maps in 2D

`regions.update_visibility` records the existing frame-dependent region result
separately from manual figure hiding. `component_visibility.py` applies that
result as a shared gate to region-owned maps. Ownership is resolved from the
object or its collection, so region axes, colour bars and other map components
are included. The original slice computation, sparse-index handling and reveal
behaviour are retained.

Colour-bar visibility and main-axis replacement also use the parent slice gate.
When it changes, legend and axis drawing updates synchronously. This avoids
waiting for an interactive timer when an animation worker changes frame.
Ordinary annotations and the separate master visibility controls keep their
preceding policies.

The native check generates real M33 peak and axes maps, then moves inside and
outside the region in XY, XZ and ZY. It checks viewport and render hiding,
immediate colour-bar restoration, main-axis replacement and preserved master-map
choices. The existing behaviour with FITS display disabled is also checked.

## FITS mouse selection and edit mode

Two distinct causes were reproduced:

- Native FITS drawing was suppressed by using "Bounds" for every GPU object.
  Blender's normal surface-picking pass consequently missed the volume interior,
  even with selection enabled. The diagnostic records a failed interior pick
  with `hide_select=False`, followed by a successful pick using a transparent
  native material.
- Modern Blender keeps a BMesh while editing. The ordinary mesh reported loops
  but an empty UV collection, producing the `foreach_get` size mismatch shown
  in Rhys's screenshot. Updating from edit mode did not fill that collection.
  An evaluated copy exposed UVs but failed the live-coordinate check.

`native_fits.py` now supplies a reversible transparent output in the native FITS
appearance group. Selectable or edited FITS meshes keep their ordinary display
type, preserving native picking, vertices and selection outlines. Locked meshes
retain the preceding cheaper "Bounds" path. `direct_gpu.py` reconciles the
suppression method with the actual selection lock and restores native appearance
for Eevee, captures, saves and unregistering.

`slice_mesh.py` snapshots live BMesh coordinates, face/material associations and
UVs into plain Python records. It creates no Blender mesh datablocks. Standard,
velocity and reduction source readers use that snapshot in edit mode. The GPU
geometry stamp reads live edit data and invalidates on actual geometry changes.
Automatic viewport updates retain the edited stack during orbiting. Normal
projection selection resumes on leaving edit mode when view updates are enabled.

Native checks cover enabled/disabled mouse picking, 3D/2D/3D, generated maps,
all six intensity methods and velocity shading, live vertex changes, orbiting,
return to object mode, image output remaining nonempty, and save/reopen. The
original quad-slice geometry contract remains: arbitrary topology changes are
not newly supported.

## Validation and retained evidence

The focused suite passes [93 checks](selection/RESULTS.json). Related regressions
pass [60 export](selection/EXPORT.json), [75 velocity](selection/VELOCITY.json),
[19 GPU-failure confirmation](selection/CONFIRMATION.json) and
[43 renderer/multi-volume mode](selection/MODES.json) checks, giving 290 checks.

Inspected screenshots show the [normalised controls](selection/map-controls.png),
[Maximum in edit mode](selection/edit-maximum.png) and maps
[inside](selection/maps-inside.png) and [outside](selection/maps-outside.png)
the parent slice. The [initial diagnostic](selection/PROBE.log),
[evaluated-coordinate probe](selection/EVALUATED_PROBE.log) and
[final focused log](selection/CHECKS.log) retain the evidence behind the chosen
read/picking paths. The failure dialog's existing policy is retained. The repair
prevents the edit-mode UV fault from reaching it.

Numbered disposable runs are in `../Beta Release Testing/P64/`. Each uses
explicit isolated Blender resources, management settings and an image repository.
The retained P55 blend is opened without saving over it, and its hash is checked.
Generated maps and the saved/reopened viewer belong to a disposable project,
saved through `viewer.saving.save_project`. Existing FITS, PNG sets, normal
preferences and the maintained viewer template are preserved.

Related regression runs cover export, velocity, failure-dialog cancellation and
renderer/multi-volume Blink policy. Two failure-dialog assertions now test the
suppression contract rather than requiring "Bounds" for selectable objects.
Existing colour and FITS/particle occlusion limits remain accepted. No new large
cube FPS, native Linux, other-backend or installed-extension run was performed.
No package or remote was updated.

To repeat the focused Windows check:

```powershell
./tools/run_offscreen_export.ps1 -Check selection
```

The same isolated controller accepts `integration` (the default), `velocity`,
`confirmation` and `policy` for the related regression scripts. Its retained
local P55 project is a prerequisite. The bounded slider-only check uses
`-Check map_steps`. The subsequent editing investigation and its pixel comparisons
are recorded in the follow-up report linked above. Stage 40 remains open.
