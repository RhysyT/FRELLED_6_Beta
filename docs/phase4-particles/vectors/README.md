# Interactive vector comparison

24 October 2026. Isolated follow-up to the [particle study](../README.md) and
[sharp-particle/switching study](../round2/README.md). No maintained FRELLED code,
template, launcher, science data or preferences were changed.

## Demo

Double-click [Open_Phase4_Vectors.cmd](../../../tools/Open_Phase4_Vectors.cmd).
The **Tool** tab of the N sidebar contains **Vector comparison**. The controls are:

- **GPU line arrows**, **Native solid arrows**, or **Both: GPU left, native right**.
- Animation and optional arrowheads.
- Length scale, GPU line width and native solid width.
- Uniform base colour or colour from vector magnitude.

MMB orbits and the wheel zooms. Pausing holds the same snapshot across method
changes. The comparison places identical data in two translated copies, allowing
the representations to be compared under the same view. Length scale multiplies
the supplied vector. Width controls change appearance without moving the tip.
Magnitude colouring uses the original vector, before display length scaling.

The fixed field contains **363 vectors** on three layers, with 48 external
synthetic frames describing a changing vortex and a vertical component. The
central vector has zero length and is intentionally invisible. This is a readable
appearance demonstration, not a particle-count or throughput benchmark. There
are no count controls; those remain deferred to Phase 5 as requested.

![Identical field, GPU left and native right](both.png)

The GPU method draws an instanced set of line segments, with two additional
segments for each arrowhead. Its head lies in a plane containing the vector and
can become difficult to distinguish when viewed edge-on. The native method
instances closed twelve-sided shafts and conical heads, retaining a solid
silhouette from different viewing directions. With heads disabled it uses plain
shafts. Native geometry also provides ordinary mutual depth occlusion. The custom
GPU line overlay does not write depth, so intersecting GPU lines do not acquire
complete mutual occlusion from their physical distances.

Both use unlit colours for this comparison. Native materials and the GPU overlay
still pass through different rendering paths, so exact scientific colour matching
is not established. The synthetic magnitude range is fixed at 0–0.38 in arbitrary
units for the demo. It is not an import contract or a science colour scale.

## Checks actually run

The actual `.cmd` launcher was run with `--smoke`. The check used the demo's
operators and property callbacks to animate, switch methods, pause, toggle heads,
change length/width, select magnitude colouring and rotate the comparison view.
Six screenshots were captured and inspected:

- [GPU arrows](gpu-heads.png) and [native arrows](native-heads.png).
- [Native shafts](native-no-heads.png) and [GPU headless lines](gpu-no-heads.png).
- [Side-by-side field](both.png) and [rotated comparison](both-orbit.png).

[Validation record](validation.json) confirms completion without an exception.
Native attribute readback checked positive/negative Cartesian directions, an
oblique vector and zero vector against the source and display length scale.
The generated files were checked for finite data and expected shape. The zero
vector also passed through the actual GPU/native animation field. This does not
constitute a pixel-level numerical measurement of every projected endpoint.

The final test completed in Blender 5.2.1 on the RTX 2060/OpenGL setup used by the
earlier studies. No new performance benchmarks, actual FITS overlay checks,
camera exports, other backends or production animation tests were run. Earlier
vector performance evidence remains in the first report.

## Planning decisions and open points

Rhys's hands-on review favours GPU rectangles as the primary particle display.
He reports native-point ghosting while orbiting, absent from the custom GPU sharp
and soft displays. This is recorded as his visual observation; its cause has not
been isolated. Keep native n-body points available for their demonstrated
transparent-slice behaviour. Do not keep both alternative representations updated
continuously during animation merely to reduce switching latency.

For the initial integration, **build on demand** is the simpler default candidate:
less retained memory and fewer stale resources, with already-small measured
switching delays. Retaining the inactive representation and refreshing on selection
offers modest repeat-switch savings and could be an optional cache later. The
measurements do not establish a compelling user-visible advantage for that cache.
Preparation stayed below one second in these tests, not as a universal guarantee.

The proposed component model looks feasible:

- Independent n-body and fuzzy components can each retain a source and display
  settings. Shared source tables need not imply shared display settings.
- Fuzzies can use GPU rectangles, base/property colour, selectable visual halo
  profiles and fixed size or supplied kernel size times a multiplier.
- N-body components can use GPU/native display with size, colour and opacity.
  Overall opacity needs implementation checks for blending/depth behaviour,
  particularly with native particles and transparent FITS slices. It has not yet
  been validated by the opaque-point tests.

Two component lists within a dedicated particle panel appear clearer than making
the components FITS-derived maps. This is a planning recommendation; the GUI
location, precise layout, profile conventions, table import format and production
opacity behaviour remain undecided. No implementation has been authorised here.

## Reproduction

Source: [phase4_vector_demo.py](../../../tools/phase4_vector_demo.py).
The launcher uses the adjacent Blender or `FRELLED_BLENDER`, with an isolated
configuration under `%TEMP%\FRELLED-phase4\config` by default. `FRELLED_WORK_DIR`
can override the working root. The script asserts the active configuration and
disables preference autosaving through the shared helper. Selection outlines
remain enabled and native geometry remains selectable.

The script creates its small versioned synthetic arrays inside
`phase4-vector-demo`, resolved with `viewer/work_paths.py`, and then reads frames
from those external files. No `.blend` is saved and no dependency on the first
study's large particle fixtures is required. Earlier fixture versions are left
alone. Run the same launcher with `--smoke` for the bounded automatic checks;
ordinary launch leaves the demo open.
