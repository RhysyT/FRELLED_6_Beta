# Stage 29 — channel visibility and single-mesh renzograms

7 November 2026. Implemented for review, Stage 29 remains open.

## Behaviour and decision

New renzograms have **one mesh object per region**, containing all that region's
contour paths. In 2D XY, only the currently displayed original FITS channel is
drawn. Sparse exports use their original channel indices rather than timeline
frame numbers. Reversing the XY view preserves the filter. XZ, ZY and 3D show
all contours. An unavailable XY slice suppresses the contours until recovery.

The investigation supports the user's preferred standard combined-object mode.
There is no additional object-count limit, confirmation dialogue or inaccurate
visibility fallback. The existing contour/surface vertex budget still applies.
Old saved per-channel curves remain supported and receive channel visibility
without automatic conversion. Regenerating a region produces the new mesh.

Thickness, spectral stretch, colour schemes, single colour, the three colour
ranges, legends, region selection, map visibility and ownership remain available.
Different regions retain independent appearance. Failed generation preserves
previous products and cleans staged meshes, materials and node groups.

Basic-query selection already used region-name ordering in `regions.selected`.
The HTML writer now independently sorts region sections by case-insensitive name,
with the original spelling breaking ties. This also handles callers supplying
unsorted iterables and leaves their order unchanged. Text remains HTML-escaped.

## Implementation

`viewer/renzogram_geometry.py` stores contour centre lines as disconnected mesh
edges, with original channel and colour attributes on their vertices. An owned
Geometry Nodes modifier filters vertices by channel, stretches the spectral axis,
converts edges to curves, and generates four-sided contour tubes at the requested
width. Filtering acts on evaluated geometry. The editable source mesh retains all
paths, including closed loops and open boundaries. Colour attributes survive the
conversion and feed one opaque emission material.

This uses Blender's documented [Delete Geometry node](https://docs.blender.org/api/master/bpy.types.GeometryNodeDeleteGeometry.html),
verified directly in the installed Blender 5.2.1. It avoids Python rebuilding of
the contour mesh during channel changes. Socket values are changed only when
necessary, including float32 comparison for non-binary spectral stretches.

`renzograms.py` handles both new meshes and old curves. The existing
`geometry.apply_projection` path updates renzograms after projection/slice changes,
so frame handlers and renders do not depend on the live-update timer. Legacy
curves reuse the shared visibility helper's additional channel gate.
`query_links.index` owns HTML section ordering.

## Investigation and validation

Three synthetic feasibility cases used closed contours, with no image cubes:

| Channels | Points/channel | Build + full evaluation | Median channel evaluation | Maximum |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 100 | 0.157 s | 0.81 ms | 1.92 ms |
| 1,000 | 100 | 0.205 s | 0.93 ms | 3.13 ms |
| 100 | 1,000 | 0.202 s | 1.44 ms | 2.92 ms |

Each case evaluated 20 channel changes and checked output vertex counts, depth
and colour-attribute preservation. These are one-run background observations on
the development machine. They establish feasibility at these sizes rather than
a universal performance bound. No comparison against the former architecture's
wall-clock timing was made.

The five background groups passed **252 assertions**:

- 48 focused assertions: real sparse FITS export and frame handling, XY reversal,
  XZ/ZY/3D restoration, unavailable-slice recovery, colours, width/stretch,
  idle updates, visibility gates, independent regions, rollback/resource cleanup,
  legacy curves, save/reopen, owner deletion and HTML sorting/escaping.
- 67 existing renzogram assertions, adapted for the new representation, including
  analytic/scaled/invalid FITS, scientific thresholds, budgets, M33 bilinear
  intensity checks, saving/reopening and registration.
- 40 legend, 15 panel and 82 query-link assertions.

The initial combined regression run passed four groups but failed the focused
fixture's reopen expectation: its second region's world-space size did not account
for spectral stretch and legitimately omitted later channels. Correcting the
fixture produced the final independent 48-assertion pass. Other preliminary
fixture corrections concerned region naming, save-directory creation and API
entry points. No production fix was inferred from those fixture failures.

Five native checkpoints passed using an isolated configuration, preference
autosaving disabled and the focused saved viewer. The script was adjusted to wait
for post-load windows and explicitly select the reviewed XY projection. Native
frame/evaluation times for three sparse channels were approximately 6–12 ms for
the small complete fixture. Screenshots were inspected for channels 0, 6 and 9,
XZ and 3D. The M33 XY/oblique emission renders were also inspected.

Evidence: [focused assertions](renzogram-evidence/focused.json),
[performance observations](renzogram-evidence/investigation.json),
[native checkpoints](renzogram-evidence/native.json),
[regression summary](renzogram-evidence/validation.json),
[M33 checks](renzogram-evidence/renzograms.json),
[legend](renzogram-evidence/legend.json), [panel](renzogram-evidence/panel.json)
and [query links](renzogram-evidence/query-links.json).
Screenshots: [XY channel 0](renzogram-evidence/xy-channel-0.png),
[XY channel 6](renzogram-evidence/xy-channel-6.png),
[XY channel 9](renzogram-evidence/xy-channel-9.png),
[XZ](renzogram-evidence/xz-all-channels.png),
[3D](renzogram-evidence/3d-all-channels.png),
[M33 XY](renzogram-evidence/m33-xy.png) and
[M33 oblique](renzogram-evidence/m33-oblique.png).

Tools: `tools/investigate_stage29_renzograms.py`,
`tools/check_stage29_renzograms.py` (maintained `stage29_renzograms` check),
and `tools/review_stage29_renzograms.py`. Disposable outputs/configurations were
under `%TEMP%/FRELLED-stage29-renzograms`, with isolated image repositories and
management settings for exports. User data and production image sets were not
changed. No full suite, extreme-scene benchmark, animation export or linked
multi-scene audit was run. Native captures are development checks rather than
publication layouts. Rhys's interactive review remains the next step.
