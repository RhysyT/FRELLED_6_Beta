# Live-range logarithms — 2026-09-14

Implemented Rhys's approved fix for the [export-dependent logarithmic display](LOG_OFFSET_DIAGNOSIS.md). Export encoding and live display scaling are now separate. The original cache offset is used only to decode its stored scalar. Each live opacity/colour range determines its own logarithmic curve.

For the numerically lower live endpoint L and upper endpoint H, the forward curve is `log1p((x-L)/start) / log1p((H-L)/start)`, clamped at the endpoints. `start=L` for L>0, giving ordinary log(x); otherwise `start=1e-10`, equivalent to shifting the lower live endpoint to that small positive value. The calculation avoids cancellation in L+offset for negative L. Reversed ranges use the same curve with output reversed; equal endpoints give zero. Independent colour and opacity controls use separate coefficients. Existing encoded-zero masking, brightness/contrast, Clip Alpha, palettes, velocity colours and component source roles are retained.

## Implementation

- `viewer/transfer.py`: export-coordinate endpoints are linear after decoding; independent live log coefficients and numerical reference.
- `viewer/shader_transfer.py`: decode stored logarithmic samples to normalised linear scalars; apply each live log after range mapping. Stable small-span/large-span forms avoid forming enormous exponentials.
- `viewer/display_parameters.py`: packed control image grows from four to six pixels, holding both live curves. Slider/log/range values are texture uniforms; no per-slider graph rebuild is introduced.
- `viewer/geometry.py`, `volumes.py`: appearance groups upgrade from v5 to **v6** in place, including inactive modes/entries. Existing meshes, scalar images and appearance banks remain. `components.py` reconnects exposed output sockets after an in-place group rebuild.
- `viewer/jobs.py`: only stored logarithmic encoding needs export-log validation. `ui.py`: Log opacity help describes the live lower endpoint.

The exporter and scalar cache format are unchanged. Existing caches can be used; restart with the normal launcher so saved viewers upgrade. The master blend and supplied FITS files were not changed. Old screenshots saved under the previous fixed-offset rule can intentionally change appearance when reopened.

## M33-only checks

Scripts: `tools/check_live_log_m33.py`, `check_live_log_migration_m33.py`, `check_live_log_stack_m33.py`. Evidence: `work/viewer-checks/live-log-m33/`; logs `work/live-log-m33.log`, `work/live-log-migration.log`, `work/live-log-stack.log`.

- Fourteen Eevee renders of actual M33 slice voxels: linear/log storage, export minima 0/−1, positive/negative live limits, reversed limits, equal endpoints, small log spans, independent colour ranges and opaque 2D-style materials. Independent mathematical reference using decoded stored samples: maximum RGBA error <0.000488. Independent colour changes left rendered alpha pixel-identical.
- Without quantisation, actual M33 samples with both encodings and export minima 0/−1 agree with ordinary live log(x) to <1.6e-12. This isolates the corrected curve from storage precision.
- Real M33 worker imports at 0–100 and −1–100, logarithmic storage, XY only, sparse factor 4 (20 planes each). Both used live .0001–100 and opacity .1. Full 300×270 front-view stack renders matched independent compositing references to maximum RGBA error 0.00534/0.00422 respectively. The inspected `standard-stack.png` and `negative_export-stack.png` show comparable brightness and structure, rather than the earlier radically dimmer negative-export result. Disposable review blends are retained alongside them.
- An existing M33 two-entry/both-mode viewer upgraded without changing object/mesh/material/group/image counts. Both entries/modes update correctly. Live slider edits kept resource counts and graph links unchanged. Component output reconnection, component save/reopen, appearance-bank preservation and six-pixel packed controls passed.

The first full-stack harness put the far planes beyond its camera's clip distance; extending that test camera's clipping range resolved the mismatch. The quantisation diagnostic initially included NaNs from M33; it now measures finite samples only. These were test-harness corrections, not reasons to change the renderer or supplied data.

## Remaining precision limits

The curve is export-independent, but the reconstructed values still have the cache's 16-bit precision. In the sampled M33 plane, ordinary positive log storage at 0–100 had maximum live-transfer quantisation error ~0.0000152, while shifted log storage at −1–100 reached ~0.074 for live .0001–100. Linear storage over these broad intervals also loses faint-value detail. Shifted live ranges can amplify errors near their lower endpoint further. These are normalised transfer errors, not rendered-image error bounds.

Therefore the earlier conclusion that quantisation was extremely small in the tested narrow ranges is not a universal guarantee for broad/negative exports. This implementation removes the large systematic curve change, but cannot recover values lost in storage, undo export clipping, or promise pixel-identical exports for arbitrary ranges. No storage-format change, dense-data performance suite, other dataset/GPU or Cycles test was performed. Stage 4 remains open for Rhys's feedback; 2D heightfield remains deferred.
