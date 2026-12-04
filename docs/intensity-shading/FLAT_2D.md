# Direct GPU for flat 2D slices — 3 December 2026

**Superseded on 4 December 2026:** Rhys's source-finding tests exposed cursor,
axes, wireframe and selection problems beyond the bounded checks below. The
viewer now uses Eevee in 2D and remembers the 3D renderer for its return.
[Current policy and Blink mode](MODE_RENDERERS_AND_BLINK.md). This report retains
the experimental implementation and its original validation scope.

Flat, single-volume 2D viewing is implemented in the development source and is
ready for Rhys's review. It uses the selected channel image, rather than a
line-of-sight reduction. Eevee remains the default renderer. The existing 3D
intensity methods and their defaults are unchanged.

## Supported scope

"Direct GPU" can remain selected when entering "2D" for one loaded FITS cube.
XY, XZ and ZY retain their existing channel selection, sparse original indices,
physical slice positions, spectral stretch and timeline playback. The display is
opaque, as in native 2D. Encoded zero remains at the colour-scale minimum even
when brightness is increased. Colour schemes, tint, brightness, contrast and
the existing linear/logarithmic and independent colour ranges are retained.

The "Intensity shading" menu is hidden in 2D. Its stored value remains in the
mode's existing appearance bank, and the 3D value is restored on returning to
"3D". Switching modes releases the preceding GPU renderers and restores native
object display types before preparing the destination.

Heightfields, more than one loaded cube in 2D, velocity colouring and half
precision textures still require Eevee. Figures and animations retain the
existing Eevee capture route. No help entry, installed extension, release ZIP,
renderer default or remote branch was updated.

In **3D**, several cubes can be loaded with Direct GPU, but only one is visible
at a time. Switching the visible cube is supported. Simultaneous multi-volume
overlays require Eevee. This policy was inspected, not changed.

## Transparency boundary found during testing

The post-view compositor cannot correctly place native transparent geometry
over an opaque GPU plane. A controlled green transparent quad in front of the
slice appeared in Eevee but was covered by the unguarded GPU plane. The same
quad behind the plane was correctly hidden. This was reproduced in orthographic
and perspective views. The [unguarded measurements](flat2d-evidence/unguarded-composition.json)
and [Eevee](flat2d-evidence/transparent-front-eevee.png) /
[unguarded GPU](flat2d-evidence/transparent-front-unguarded.png) screenshots retain
the failure evidence.

The implementation therefore conservatively requires Eevee in 2D when a visible
native mesh has a material that the existing opaque-material recogniser cannot
handle. This covers transparency and unrecognised node graphs, even if an object
happens to be behind or outside the plane. Wire and bounds displays are excluded.
This avoids view-dependent activation of an incorrect composition.

The mode button and renderer menu explain the incompatibility before switching.
A direct API change or subsequent scene edit also uses the existing explicit
Eevee fallback. Cancelling leaves GPU selected with FITS suppressed, rather than
drawing the incorrect order. Hiding the incompatible objects or selecting Eevee
allows viewing to continue. No corresponding restriction was added in 3D.

## Implementation

- [slice_gpu.py](../../FRELLED%206/viewer/slice_gpu.py) adds an optional opaque
  continuous transfer to the existing slice renderer. PNG8/PNG16 use that same
  continuous transfer in 2D, avoiding changes to native lookup routing. TIFF32
  and EXR32 follow their existing scalar encoding. A channel update replaces one
  scalar texture while retaining its shader, quad batches and render target.
- [direct_gpu.py](../../FRELLED%206/viewer/direct_gpu.py) selects current-mode
  geometry. Only the active 2D projection is prepared. Each visited projection
  retains its current plane, at most three planes per viewport. The 2D depth pass
  recognises opaque meshes without materials. 3D Standard retains its accepted
  legacy recognition policy.
- [modes.py](../../FRELLED%206/viewer/modes.py) invalidates the image binding when
  a channel changes and clears GPU state on mode changes. Its existing image,
  coordinate, timeline and appearance machinery remains authoritative.
- [ui.py](../../FRELLED%206/viewer/ui.py) and
  [encoding_controls.py](../../FRELLED%206/viewer/encoding_controls.py) permit
  flat 2D and route the heightfield toggle through explicit Eevee confirmation.

## Validation

Blender 5.2.1 / RTX 2060 / OpenGL, using the established development executable
with an isolated P59 profile:

| Check | Result |
| --- | --- |
| Known-value plane and production M33 lifecycle | 112 assertions passed |
| Existing numerical volume reductions and finite masks | 397 assertions passed |
| Existing GPU failure/confirmation suite | 19 assertions passed |
| Existing renderer/interface transition suite | 26 assertions passed |
| Native heightfield control and pending confirmation | 2 assertions passed |

The 112 checks include 27 isolated shader/resource checks, all three production
projections, first/middle/last/revisited channels, physical positions, actual
playback, renderer changes, mode-bank restoration and 3D Maximum/Standard return
checks. They also cover the conservative transparency fallback, including cancel.
Opaque materialled and unmaterialled quads were compared against Eevee both in
front of and behind a uniform slice, in both projection types. Centre-patch
differences were below one display-code value. These are bounded occlusion
comparisons, not a general pixel-perfect equivalence claim.

Retained receipts: [2D checks](flat2d-evidence/results.json),
[volume regression](flat2d-evidence/volume-regression.json),
[scene composition](flat2d-evidence/composition.json),
[confirmation](flat2d-evidence/confirmation.json),
[transitions](flat2d-evidence/transition.json) and
[integration log](flat2d-evidence/integration.log).
The [M33 2D screenshot](flat2d-evidence/XY-gpu.png) was inspected with the intensity
menu absent and normal 2D controls retained. The
[heightfield control](flat2d-evidence/heightfields-gpu.png) and its
[native Eevee confirmation](flat2d-evidence/heightfields-confirmation.png) were
also inspected. [UI receipt](flat2d-evidence/height-ui.json).

Early harness runs corrected an unavailable test colour-scheme name, a
confirmation-button wording expectation and final test-renderer restoration.
An initial occlusion comparison sampled structured M33 data and confused
nearest-pixel differences with occlusion. Replacing that comparison with a uniform
slice isolated depth ordering and exposed the actual transparency limitation.
These are harness corrections, not additional production bug fixes.

No new viewport FPS benchmark, native Linux or Vulkan check was run. Existing
Vulkan device-loss uncertainty remains unresolved. The checks do not establish
export support through Direct GPU.

## Reproduction and isolation

From the checkout, the test controller supports:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_flat_gpu.ps1 -Check probe
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_flat_gpu.ps1 -Check integration
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_flat_gpu.ps1 -Check confirmation
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_flat_gpu.ps1 -Check transition
powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_flat_gpu.ps1 -Check height-ui
```

The execution-policy override applies only to that PowerShell process. The
controller uses `../blender-5.2.1-windows-x64/blender.exe`, prepares isolated
resource directories before startup and checks path length. Outputs use
`work_paths` under `../Beta Release Testing/P59/`. Later runs receive numbered
directories and logs. Successful integration evidence is from `integration-r3`.
The retained P55 project was opened with trusted startup enabled and was not
saved. FITS inputs, shared PNGs, project assets and normal preferences were not
rewritten. Earlier test outputs remain under P59.
