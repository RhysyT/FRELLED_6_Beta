# Simulation-scale viewport clipping — 27 October 2026

## Change

Rhys reported missing/distorted GADGET particles when orbiting a wide view.
Orthographic axis views and close views behaved better. Sample gas spans roughly
13,000 units, and type 2 spans 64,000 units per axis, exceeding the viewer's fixed
10,000-unit viewport clip end.

A synthetic 54,000-unit volume at GADGET-like coordinates reproduced disappearance
in perspective. Settled-frame readback gave:

| Range | Red signal pixels | Near | Far |
| --- | ---: | ---: | ---: |
| Old | 70 (mostly cursor) | 0.001 | 10,000 |
| Far end increased | 10,425 | 0.001 | 800,000 |
| Adaptive | 10,425 | 11 | 800,000 |

The demonstrated cause is the far-plane limit. Near-plane adaptation is a
depth-precision precaution, not a separately proven cause of this reproduction.

`viewer/particle_clipping.py` now scales ordinary viewport ranges for visible
loaded particles. Cached bounds include displayed radii. Far clipping covers all
visible components with a generous orbit/orthographic margin. It grows immediately
and shrinks only below half its present value. Near clipping scales with zoom,
with a far-range precision floor capped at 1% of orbit distance and the existing
0.001 minimum. Position bounds are reused for appearance edits.

`particle_runtime.py` supplies bounds, drawing updates and cleanup. `runtime.py`
polls all 3D areas belonging to the scene. View matrices refresh when needed in
graphical mode. The previous range returns when the last visible component is
hidden/unloaded or on cleanup. Camera views retain camera-specific clipping.
No orbit, zoom, coordinate, size, shader, GUI, template or launcher changes were
made. FITS/particle occlusion is unchanged. Alt+B planes remain separate.

## Checks

[Background checks](background-checks.json) passed **20 assertions**: radius
padding, scale and close-view limits, coordinate mapping, cache reuse, size/frame
changes, orbit/zoom preservation, restoration, native/SPH bounds and camera
independence.

[Viewport readback](viewport-checks.json) passed **seven groups**. The synthetic
volume remained visible in perspective, orthographic and oblique views. Actual
GADGET gas at size 10 and opacity 0.01 gave 78,745 red signal pixels before orbit
and 82,711 afterwards. Close inspection at distance 10 remained visible with near
0.049. Adding the million-particle type-2 component gave 11,862 signal pixels with
near 11.200 and far 665,473. These are visibility counts, not performance timings.
The close-up uses a lower signal threshold. The final case loads two million
particles. No full 3.45-million-particle or mouse-event benchmark was run. Orbit
checks use Blender's operator and oblique perspective orientations.

Inspected screenshots: [old range](old-range.png),
[adaptive perspective](adaptive-perspective.png), [gas](gadget-gas.png),
[gas plus boundary](gas-and-boundary.png).

The [initial regression selection](initial-regression-results.json) passed tracking,
sequence generation, N-body readers/lifecycle, SPH lifecycle, Single controls and
SPH viewport/depth/profile checks. The clipping test exposed a native Blender
crash at `RegionView3D.update()` in background mode. A graphical-mode guard was
added, and the [clipping recheck](clipping-recheck.json) passed. All seven selected
entries passed across those runs. The complete 122-entry suite was not run. The
inventory audit passes at 385 tools.

An early diagnostic latched a transitional redraw and misreported the far-only
result. Repeated settled-frame readback corrected it. Final evidence above
supersedes the first measurement. Disposable products remain under
`../User Stuff/Testing/Stage24 particle clipping/`. A mixed-encoding en dash left
by the preceding handoff edit was repaired to UTF-8 in `docs/CURRENT.md`.
Rhys subsequently accepted dynamic clipping using GADGET gas/type-2 particles
with the M33 FITS volume, reporting no performance loss or visual artifacts.
