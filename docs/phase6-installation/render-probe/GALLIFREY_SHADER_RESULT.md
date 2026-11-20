# Gallifrey shader result and proposed optimisation

Follow-up: the [lookup prototype](LOOKUP_PROBE.md) is built and checked locally,
with the transfer package ready for Gallifrey. Production integration is pending.

20 November 2026. Gallifrey's [returned JSON](evidence/shader-r1/gallifrey-result.json)
and Rhys's accompanying observations establish a substantial shader cost in the
[controlled A/F probe](SHADER_PROBE.md). No production renderer change or new
optimisation prototype is implemented by this assessment.

## Result

The three completed samples are A/F/A in ZY, 300 planes, pixel size 1, one Eevee
sample and opacity 0.1. View rotation, position, distance 750, orthographic view,
1574 by 906 viewport, input identity and encoding all match. No error is recorded.

| Sequence | Median drawing-callback interval |
| --- | --- |
| A, minimal | 68.08 ms |
| F, production graph | 136.20 ms |
| A, minimal again | 76.62 ms |

F's interval is 1.78--2.00 times the two A intervals, or about 1.88 times their
mean. The A return varies somewhat, but the full graph's penalty remains large
relative to that variation. This is a short callback measurement including
scheduling and synchronous readback, not presented-frame FPS or a repeated
performance benchmark.

Rhys reports significant additional lag with F at all viewing angles, worst when
looking approximately perpendicular to each plane stack (for example face-on XY).
This angle dependence is a manual observation beyond the saved oblique samples.
It is consistent with repeated shader work across large overlapping screen areas.

Because A and F share the same probe infrastructure, geometry, images, material
datablocks and scene, the shader change alone is sufficient to produce a large
penalty. Full FRELLED's timers/axes and other machinery are not required to
reproduce it. This does not measure what fraction of full-deployment lag comes
from the shader or exclude additional viewer costs. Optimising the shader is
now the justified first implementation target.

## Proposed next bounded task

Build a transfer-lookup prototype in the existing controlled fixture, retaining
A and F as references. A new method would sample the scalar image, use that
encoded scalar to address a small colour/opacity table, and use the table's RGB
and alpha for emission/transparency. Compute the table when display settings
change, rather than repeating transfer arithmetic at every fragment of every
slice. Keep the same Eevee geometry, view, settings and ordering.

The present shader reads live settings from a tiny parameter image to avoid
shader rebuilding during slider changes. Those values are not compile-time
constants. Its arithmetic mixes between transfer paths need not let the compiler
eliminate inactive/default calculations. This is a plausible source of excess
work, not a measurement of individual GPU instructions or a demonstrated defect.
A lookup would reduce repeated decoding/remapping calculations regardless of
which individual operation is most costly.

For PNG16, enumerate all 65,536 encoded scalar values in a 256 by 256 RGBA32F
table (1 MiB). With correct nearest/index addressing, this avoids coarsening the
finite input scalar grid. PNG8 can similarly enumerate its finite input values.
That construction does not itself prove colour/opacity equivalence: float
arithmetic, table addressing, clipping and zero/invalid conventions need checks.
Float-image encodings cannot be exhaustively represented by the same table and
should retain their current route unless an explicitly validated alternative is
developed. Do not silently approximate all encodings with a low-resolution table.

Validate the actual full graph against lookup output over the scalar domain and
representative settings, including logarithmic/linear ranges, inversions, clipping,
brightness/contrast, independent colour/opacity ranges and colour schemes. Use
the current graph as the rendering reference, with scientific numerical checks
where needed. Preserve velocity colouring and independent component semantics
when extending beyond the first single-component test. A neutral-only fast path
must not be presented as full feature coverage.

Measure both sustained navigation and display-control updates. Recomputing and
uploading a table can have a cost, so fast navigation alone would be insufficient
if sliders became sluggish. Retain the stable full graph as the fallback while
testing. After local validation, send one bounded lookup-versus-F probe to
Gallifrey at full viewport resolution before integrating into the production UI.

The same lookup data could later feed a direct GPU shader, retaining that path's
additional batching benefits. That remains a useful second stage, with depth,
clipping, selection and export integration still required. The present evidence
does not yet require replacing Eevee throughout FRELLED or buying new hardware.

## Status

Evidence is recorded and the proposed implementation scope is ready for review.
No further hardware/settings matrix is needed before building the local lookup
experiment. Production source, scientific inputs, dependencies and original user
results remain unchanged.
