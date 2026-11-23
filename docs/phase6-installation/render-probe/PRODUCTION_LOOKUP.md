# Production Eevee lookup integration

**Manual Gallifrey follow-up, 23 November 2026:** Rhys reports highly competitive
results with the production lookup shader, viewport pixel size **2** and sparse
factor **1**. Performance remains below his ideal, but he considers it sufficient
to proceed towards a limited beta of himself plus three others after finishing
documentation and requesting final small changes. This is a practical manual
assessment, not a new matched benchmark. Direct-to-GPU shading work is planned
alongside beta testing. No implementation of that next stage is authorised by
this result alone.

20 November 2026. The lookup is integrated into the production viewer, with
focused Windows/RTX 2060 checks passing. The next useful review is the complete
viewer on Gallifrey. The earlier [prototype result](LOOKUP_GALLIFREY_RESULT.md)
establishes a performance benefit there for the controlled probe, not for this
integrated viewer. No new performance claim is made from the integration checks.

## Production changes

`FRELLED 6/viewer/lookup_transfer.py` enumerates all 65,536 PNG16 scalar values
through authoritative `transfer.remap` and `palettes.table`. Its float32 RGBA image
holds transferred colour and final opacity, including brightness/contrast, tint,
independent ranges/logarithmic choices, zero masking and opacity cutoff. PNG8 uses
the same table's exact subset at indices `257*n`. Both linear and logarithmic
stored encodings retain the existing decoding definition.

The module appends the small lookup branch to the existing appearance group. The
original graph stays available behind an "Existing appearance" reroute. Only the
selected branch feeds "Shader". Original node identities and the spectral and
component interfaces remain available. Geometry, slice ordering, scalar images,
materials and projection selection are retained.

Lookup is selected for **single-volume, full-precision PNG8/PNG16 3D display**.
The existing shader handles:

- TIFF32 and EXR32.
- Half-precision FITS textures.
- Velocity colouring.
- Paired components and multiple volumes.
- Opaque 2D display.

A nonfinite or unrepresentable calculated table also retains the existing route.
The integration does not resample arbitrary float images onto the finite PNG grid.

`geometry.set_appearance` and `volumes.update_group` update the table when its
encoding or appearance signature changes. Ordinary navigation/projection changes
do not calculate a new table. Opacity changes write existing image pixels rather
than rebuilding the graph. Precision changes immediately reconsider the route,
including the independently owned groups of copied scenes. New images carry the
existing dataset ownership tag, participate in construction rollback/disposal,
and are packed by `saving.prepare_images` through supported project saves.

`encoding_controls.py` renames the panel to **Encoding and performance controls**
and exposes `scene.render.preview_pixel_size`. A separate label keeps "Viewport
pixel size" readable in narrow panels. There is no new default assignment or
duplicate setting. `panel_help.py` changes the window title while retaining
`management-encoding.md`. The help file is left for Rhys to edit.

## Validation

Retained machine-readable reports are under
[evidence/production-lookup](evidence/production-lookup/production.json).

- [Production](evidence/production-lookup/production.json): **53 passing
  assertions**, including real-worker PNG8/PNG16/TIFF32/EXR32 loads, route
  transitions, unchanged-transfer reuse, opacity updates, packed save/reopen,
  adding lookup to an existing v6 graph, 2D/3D changes, copied-scene precision,
  multivolume/component composition and dataset disposal/registration.
- The same report includes **14 full PNG16-domain renders**, exposing old/new
  RGB and alpha separately for every scalar. Eight presets plus opacity 0/1,
  negative brightness without opacity adjustment, zero contrast, collapsed ranges
  and a narrow logarithmic interval were checked. Maximum RGB and alpha errors
  were each 0.0004883 on the 0–1 scale, within the declared 0.0005 tolerance.
  The CPU tables match the checked prototype exactly for these configurations.
  Earlier [independent narrow-range evidence](LOOKUP_GALLIFREY_RESULT.md) remains
  relevant. No algorithm correction was introduced here.
- [Existing encoding/lifecycle check](evidence/production-lookup/encoding.json):
  **92 passing assertions**, including separate mode variants, regeneration,
  precision warnings, failed activation rollback, packed switching without
  external FITS/images, Save As/Copy and linked/full scene copies.
- [Native M33](evidence/production-lookup/gui.json): **ten passing checks** using
  all 80 XY planes through production loading. Greyscale and Viridis figure
  comparisons differed by mean absolute values of about 0.0000234 and 0.0000104
  respectively on the 0–255 byte scale. Clipped lookup matches clipped fallback,
  clipping changes the footprint, temporary capture resources are restored, and
  successive opacity frames change both the table and captured output.
- [Source animation](evidence/production-lookup/animation.json): **nine passing
  checks**, reusing the accepted two-frame source-route preparation/rendering
  smoke. Frames have the requested dimensions, differ visibly and leave no
  transient worker configuration. Historical Stage 3M evidence was not rewritten.
- [Panel layouts](evidence/production-lookup/panel.json): normal **509-pixel** and
  narrow **301-pixel** sidebars preserve the existing "Automatic" pixel size.
  Both screenshots were inspected after the label adjustment.
- [Repeated saves](evidence/production-lookup/resave.json): two edited, already
  packed tables survive supported save/reopen cycles with exact pixel equality.
- Changed Python files passed syntax parsing and scoped Git whitespace checks.
  The release builder's existing Python glob includes the new module, without a
  release rebuild. No full regression or installation sweep was run.

Visually inspected: [M33 lookup](evidence/production-lookup/m33-lookup.png),
[Viridis figure](evidence/production-lookup/viridis-lookup.png),
[clipped figure](evidence/production-lookup/clipped-lookup.png), and the final
[normal](evidence/production-lookup/panel-normal.png) /
[narrow](evidence/production-lookup/panel-narrow.png) layouts.

## Working output and test-driver findings

All new runtime output is beneath `../Beta Release Testing/LI1/`, using
`viewer.work_paths` and isolated resources/configuration/repositories. Supplied
M33 was read only. No 8k cube, large stress dataset, dependency installation or
release package was generated. The initial expected long-path sample was 194
characters. The final [budget record](evidence/production-lookup/budget.json)
retains measured bytes, actual longest path and report locations. Output stayed
well below Rhys's 5 GB alert threshold. Earlier test artifacts were not deleted.

The first GUI driver used an invalid region name. The second retained a context
override across timer yields, which Blender did not preserve for the next capture.
The final driver uses a valid region and a fresh override for each capture. The
disk monitor also encountered a worker directory being renamed between listing
and stat. It now tolerates that race. The encoding child completed all 92 checks
despite its outer monitor exiting early. These were test-driver corrections, not
production bug fixes. The native run reported a small shutdown allocation
diagnostic (about 0.7 kB) after passing, with no rendering failure. No test-owned
Blender process remained at the final check.

## Limits and next review

The full viewer's speed and panel responsiveness still need Rhys's bounded
Gallifrey review. Unsupported combinations intentionally keep their existing
performance. Broader platform/driver coverage, direct GPU rendering, prolonged
animation and capacity stress remain outside this pass. No push or publication
is authorised.
