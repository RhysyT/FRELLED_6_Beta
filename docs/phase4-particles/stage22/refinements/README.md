# Stage 22 refinements — animated component vectors and clean anchors

26 October 2026. Rhys reviewed the initial static vectors and requested removal
of the grey anchor points, a compact appearance row, and animated vectors in
"Particle display". He clarified that component vectors appear **alongside**
particles. The [initial Stage 22 report](../README.md) retains the static import,
region membership and GPU geometry contract.

## Interface and data

Each component list row now has its existing visibility button on the left and
a vector button on the right. Enabling the latter reveals vector controls below
the particle appearance controls. Disabling it hides those controls and the arrows,
keeping the particle display and source. The existing visibility button hides both.
Vector colours, length, thickness and head size belong to each component. The
three size controls share one row, with labels above, in both vector interfaces.
The region length tooltip uses Rhys's requested wording, with "component" replacing
"region" in the corresponding particle control.

Component vectors require at least six numeric columns, whose first six are
`x, y, z, dx, dy, dz`. They use the **same particle source and current frame**,
with no second path, sequence cache or independent timeline. Existing "Single"
constant-count grouping, "Particles"/NPARTICLES metadata, frame bounds, "Sequence"
variable counts, missing-frame holding, text/FITS readers and reload apply to both.
The component reader retains its existing requirement for numeric, finite particle
table columns. No vector direction-column selector was added. A source with fewer
than six columns shows a vector warning and keeps valid particles visible.

[The final Stage 22 adjustment](../../stage23/README.md) supersedes the original size-default behaviour:
new sources now default to "Custom" size for all components, including before
vectors are enabled. Manual size-column choices remain available and are preserved
when toggling vectors. This prevents dx from automatically becoming particle radii.

The particle frame callback packs both anchors and signed directions in the
shared `(x, z*stretch, y)` convention. Animated vectors have no region filter.
Region vectors remain static: "Generate" reads the whole file and retains only
rows whose anchors are inside that region. They acquire no timeline behaviour.
GPU and native N-body particles and SPH halos can all carry vector overlays.
Particle "Base opacity" controls particles. Arrows retain their own opaque colours,
as in the regional implementation.

## Rendering and lifecycle

`particle_runtime.py` retains one particle source per component and adds an optional
`vector_renderer`. It closes both representations on hide, deletion, load and
undo/redo restoration. Disabling vectors alone releases only their renderer.
Vector appearance changes use uniforms without reloading the file or current data.
`vector_render.py` now refreshes its two textures when frame data changes while
retaining its shader/batches. GPU resources are still created only during drawing.

The unwanted static grey points came from Blender drawing the loose vertices
that hold the regional snapshot. `vector_runtime.py` now attaches a shared
geometry-nodes modifier whose evaluated output is empty. Original mesh attributes
remain available to the GPU renderer and saves, while native anchor geometry is
absent. Restoration also applies this to existing Stage 22 projects, without
regeneration. Map selection, ownership and visibility remain functional. Removing
the last map also removes the unused suppression node group.

## Checks and evidence

- **67 background checks passed** ([checks](checks.json), [run](background-run.json),
  [log](background.log)). The expanded maintained `check_stage22_vectors.py`
  covers old-project upgrade, empty evaluated geometry, suppression-group cleanup,
  shared Single/FITS/Sequence data, signed components, changing counts, held frames,
  stretch through zero, warning recovery, independent appearance, visibility,
  native/SPH coexistence, save/reopen and resource cleanup.
- **34 viewport checks passed** ([checks/pixels](gui-checks.json), [selected result](viewport-result.json),
  [log](viewport.log)). The expanded `review_stage22_vectors.py` checks actual
  GPU output, Timeline frame changes and playback through both frames, toggles,
  visibility, native/SPH particles, undo/redo and trusted reopen. Reviewed screenshots:
  [static controls/no dots](vectors-heads.png), [frame 1](particle-vectors-frame1.png),
  [frame 2](particle-vectors-frame2.png), [vectors disabled](particle-vectors-disabled.png),
  [component hidden](particle-vectors-hidden.png), [native](particle-vectors-native.png),
  [SPH](particle-vectors-sph.png), [reopened](particle-vectors-reopened.png).
- The selected existing Stage 19 vector persistence, N-body/SPH background and
  particle sequence checks passed ([nearby run](nearby-run.json)). The final
  [particle regression run](particle-regressions.json) also passed the refinement/Single
  reader checks, sequence prerequisite and existing SPH viewport check.
  The inventory remains 377 tools and 120 entries,
  because existing checks were extended. The complete suite was not rerun.

These results precede the final Stage 22 default-only change. Its report records the
updated default assertions and subsequent focused rerun.

The viewport result is selected from a mixed run whose background entry failed
a new FITS comparison because it required exact
equality between float64 input and the float32 display buffer, including 5.01.
The comparison now uses numerical tolerance. No production change was needed for
that failure ([original run](precision-failure-run.json)). Its viewport entry
already passed, and the final background entry passed all 67 checks, including
preservation of valid particle radii when a four-column source cannot show vectors.

The saved practical demo is
`../User Stuff/Testing/Runs/2b707e7228ad/Stage22 vectors/Demo/Animated vectors.blend`.
It uses a four-particle, two-frame external text source with metadata. The static
demo is retained alongside it. Test preferences were isolated and autosaving was
disabled. Sources remain external, and vector figure export/prepared-animation
integration, large/long playback and other GPU backends remain unverified/deferred.
Full vector help remains a placeholder for Rhys.
