# Stage 39B optional renderer integration

27 November 2026. **The optional single-volume renderer is integrated and ready
for review following focused Windows checks.** “Renderer” now shares a row with
the single-column “Viewport pixel size” dropdown in “Encoding and performance
controls”. The renderer choice is saved per scene and defaults to **Eevee**.
Selecting “Direct GPU” retains that request when an unsupported combination
temporarily uses Eevee. The panel reports the active route and fallback reason.

**Large-file follow-up, 27 November:** Rhys encountered the prototype's fixed
128 MiB scalar-page refusal with larger data. That hard limit and the combined
per-window refusal are removed. The subsequent projection-switching follow-up
also removes inactive-projection eviction. All available loaded projections are
prepared before initial custom drawing, with progress in the panel, and retained
for rotation. Preparation continues while idle. This moves scalar upload work
to activation and increases retained GPU memory. Allocation failures still
restore Eevee. Reopening FRELLED loads the updated modules.

Rhys reports a substantial apparent improvement within each projection, pending
a more robust comparison. The switching follow-up addresses the upload delay
between projections. It does not establish large-file capacity or measured
interactive performance on Gallifrey.

## Implemented scope

Direct GPU supports one visible, full-precision PNG8/PNG16 3D cube with the
production lookup appearance. The tested colour configuration is Standard/sRGB,
Look None, exposure 0 and gamma 1, with curves and white balance disabled. All
scene viewports must use Material Preview or Rendered and the Eevee engine.
“Automatic” pixel size means 1× for the custom pass. Explicit pixel sizes use the
same saved Blender property and reduce the floating accumulation dimensions.

The existing shader handles 2D, TIFF32/EXR32, half precision, velocity colouring,
multiple volumes/paired components, VR, unsupported colour management and clipped
views. Preparation jobs also use native drawing. Missing or hidden FITS falls
back without discarding the requested renderer. Native object hiding and local
view exclusions are respected. Mixed native objects remain visible, with the
accepted **limited occlusion**: the custom volume can cover objects or attenuate
wire outlines that Eevee would put in front. Broader coexistence and custom
clipping remain 39C work.

The original cube objects, meshes, materials and scalar images remain in use.
Bounds display suppresses native slice surfaces. Mouse picking works at the
bounds edge and the original object retains a selection outline when selectable.
The centre/interior click did not select that Bounds object in the focused check.
Other scientific regions retain their existing selection machinery.

## Source and resource ownership

- [slice_gpu.py](../../FRELLED%206/viewer/slice_gpu.py) promotes the validated 39A
  scalar-page/batch implementation. It reads production mesh UVs and physical
  positions. Object transforms are applied at draw time, so spectral stretch does
  not require new scalar pages. CPU packing arrays are released after upload.
- [direct_gpu.py](../../FRELLED%206/viewer/direct_gpu.py) owns callbacks, eligibility,
  suppression, cached resources and the corrected floating-point composition.
  Resources belong to scene/window/region/view-layer/object contexts. All loaded
  projections are prepared and retained, without a scalar retention ceiling.
  Stale data/context entries are pruned. Every projection object uses Bounds
  before initial activation, avoiding native slice surfaces on the first turn.
  The separate 128 MiB accumulation-target guard remains.
  Scalar pages normally use 4096 dimensions, expanding for a wider/taller slice
  when the device supports it. Hardware dimension checks remain.
  Native textures, lookup textures and driver overhead are additional memory.
- Appearance signatures update only the small lookup texture. Quiet navigation
  does not upload scalars, rebuild the lookup or read pixels back. Geometry
  fingerprints are recalculated after updates to cached meshes. Native slot
  reversal preserves physical image bindings and therefore reuses the atlas.
- Copied scenes use the existing encoding-control binding isolation without
  changing their chosen precision. Scalar images can remain shared, while
  appearance/control ownership becomes independent. Shared object bindings that
  cannot be isolated retain Eevee.
- Transient original-display markers restore Bounds objects on switching,
  failure, save, load, undo/redo, dataset disposal and unregister. Supported saves
  serialize original native display types rather than GPU handles or Bounds
  suppression. Autosaved/copied markers are recovered defensively.
- GPU allocation/drawing errors restore native surfaces and latch a failure for
  the current dataset and its projection meshes. Redraws and rotations do not
  repeatedly allocate after a failure, including failure during preparation.
  Switching to Eevee and back to Direct GPU explicitly retries.

[encoding_controls.py](../../FRELLED%206/viewer/encoding_controls.py) adds the saved
choice, tooltip and two-column layout. The narrow label uses two lines so
“Viewport pixel size” remains readable. The existing help has only a Renderer
placeholder for Rhys to fill. [Registration](../../FRELLED%206/viewer/__init__.py)
includes transactional cleanup. Dataset disposal explicitly releases caches.

[figure_export.capture_state](../../FRELLED%206/viewer/figure_export.py) now suspends
the custom pass and restores native display types around the existing capture
context. This guard also applies to the shared animation capture state. It
preserves the saved renderer request. This pass verifies a native figure smoke
and suspension recovery, not full animation/image-export parity for 39C.

## Validation

**67 focused assertions pass across two final native runs**, not a full regression
profile: [b3, 51 checks](evidence/b3/report.json), and
[b5, 16 follow-up checks](evidence/b5/report.json).

The promoted backend passes every PNG16 scalar and lookup RGBA entry exactly,
including the PNG8 subset, asymmetric tiles, page boundaries, reversed alpha
composition and sparse physical positions. The integrated M33 comparison at
pixel size 1 meets the predeclared displayed-RGB mean limits. Its mean differences
are **0.000798** over the crop, **0.00258** in signal and **0.00337** in faint
signal. The largest individual difference is **0.0941**, so this is not pixelwise
rendering identity. [Eevee](evidence/b3/eevee.png) and
[Direct GPU](evidence/b3/direct.png) were inspected.

Checks cover opacity updates without atlas reconstruction, spectral stretch,
all three projections and reuse, pixel sizes, visibility, precision/velocity/colour
fallbacks, 2D switching and allocation failure without repeated retries. Copied
appearance, scene switching, undo, supported packed save/reopen with bound image
paths unavailable, figure capture, two regions, separate windows, context closure,
dataset replacement/disposal and unregister/re-register have passing evidence.
Mouse picking selects the original object. A local view excluding FITS remains
empty while its peer still draws the custom volume.

The follow-up performs a real production-worker PNG8 M33 export/load, checks its
eligibility and disposal of the old dataset entries, and verifies all new products
stay inside that job. An independent [PNG audit](evidence/b5/png8-audit.json)
confirms 8-bit greyscale bytes. The supplied FITS and retained packed fixture
hashes are unchanged. No durable repository or earlier fixture was relocated.

The original [six memory-limit checks](evidence/b6/report.json) established
removal of the scalar refusal. Their inactive eviction behaviour is superseded.
The latest [11 projection-retention checks](evidence/b9/report.json) cover an
unallocated 513 MiB layout, hardware dimension acceptance/refusal, idle
preparation of all three projections, suppression before rotation, six switches
without new scalar allocations, retained live buffers, native restoration, and
failure while preparing another projection without retries on rotation. GPU
data remains M33, with each projection's accounting enlarged to 256 MiB
(768 MiB total). This verifies the software policy, not physical capacity for
Rhys's larger files. The initial failure check needed repeated redraws. The
manager now schedules preparation redraws through its existing timer, and the
final check allows activation and failure to finish without driver redraws.
The [51-check integration rerun](evidence/b10/report.json) also passes after this
change, including the same displayed-RGB comparison, save/reopen, copies,
multiple views and cleanup. The latest [Direct GPU crop](evidence/b10/direct.png)
was visually inspected. These checks do not time projection-switch latency.

Visually inspected: final [normal](evidence/b5/panel-normal.png),
[300-pixel sidebar](evidence/b5/panel-narrow.png),
[specific fallback status](evidence/b5/panel-fallback.png),
[mouse-picked cube](evidence/b5/picked.png),
[local view](evidence/b5/local-view.png), packed reopen and native figure capture.
The initial narrow label clipped and was adjusted before these final captures.

All 23 Stage 39 jobs through `G39/b10` retain about **356 MB decimal**, without
cleanup. Final [preparation](evidence/b9/budget.json),
[integration rerun](evidence/b10/budget.json), [main](evidence/b3/budget.json) and
[follow-up](evidence/b5/budget.json) budgets retain actual paths, byte counts and
process results. The longest new follow-up path was 110 characters against a
195-character preflight sample. The test-owned Blender processes have exited.

The first reference comparison failed with inherited automatic viewport sampling.
Matched pixel size 1 plus a repeated stable native frame passed. The initial
offline assertion used a path-based image enumerator after intentionally changing
those paths. It was corrected to inspect the actual bound packed image nodes.
These were driver corrections. Normal/narrow layouts, colour-curve wording and
native visibility guards were refined during this pass. No dependency, installer,
global preference or release change was made. Scoped syntax/whitespace checks pass.
The release builder's existing Python-file glob includes the two new modules.

## Next review

Eevee remains the default. No integrated interactive performance benefit has been
measured on Gallifrey. A bounded native comparison is now useful before committing
to broader 39C coexistence work, with identical appearance/view/pixel settings and
initial compilation allowed to settle. No new installer or Gallifrey package was
built. Source launchers use this checkout; existing installed beta packages do
not acquire these changes automatically.
