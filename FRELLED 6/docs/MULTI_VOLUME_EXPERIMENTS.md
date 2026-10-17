# Multi-volume Step 1 — rendering experiments

13 September 2026. Disposable prototypes only; the working viewer is unchanged. Rhys requested the three-method comparison, including loading and FPS, before choosing a renderer. **No production backend has been selected.** This report completes the bounded experiment step of the [working plan](MULTI_VOLUME_PLAN.md), not Stage 3 or its loading/UI implementation.

## Findings for the decision

| Method | What the experiments establish | Main cost or limitation |
| --- | --- | --- |
| Separate stacks | Independent material controls and eight-volume construction work | Incorrect relative colour order when overlapping whole stacks are drawn. Coincident 2D objects also fail the agreed volume-list priority. Its FPS is not evidence of correct compositing. |
| Interleaved planes | Correct depth/list ordering within measured Eevee precision; independent controls; all eight volumes display in both modes | Geometry, materials, preparation and side-switch work grow with volume count. Eight-volume orbit averages 35 FPS in this fixture. |
| Shared planes with explicit compositor | Correct ordering within measured precision; independent logical controls; fastest valid 2/4-volume 3D orbit | The tested eight-volume shader fails: **34 samplers required, 32 available**. Four-volume palette edits take about 0.88 s. |

Interleaving has the strongest evidence for the requested uncapped list of independent volumes. Shared planes provide a useful speed advantage at lower counts, but would need a further resource strategy before serving that requirement. Packing lookups/controls or composing bounded groups of volumes are possible follow-up experiments, **not implemented or benchmarked solutions**. There is no need to investigate the conditional Dithered fallback yet: a candidate has survived the tested correctness and eight-volume checks.

![Rendered ordering comparison](../work/viewer-checks/multivolume-step1/accuracy-comparison.png)

## Fixtures and measurement conditions

- Eight distinct **100 × 100 × 100** float32 cubes. Smooth clouds, filaments, shells and diffuse emission; **no random noise**. Between **73.5% and 80.8%** of voxels are zero; **87.4–90.1%** are below intensity 0.1. Features overlap and also leave distinct footprints. The first N cubes are used for N=1/2/4/8.
- Each source has all 300 scalar slices, nearest sampling and its own appearance group/parameter texture. Alternating sources use linear/log scalar storage; their live displays initially request linear 0–1. This exercises coexistence of different encodings. Palettes differ by source; 3D overall opacity is 0.12 and 2D overlay opacity 0.75. Velocity mapping is disconnected.
- A second comparison uses two **derived, aligned M33 crops**. The original `(80,270,300)` FITS is read only: take `[:,85:185,100:200]`, append 20 zero channels to make 100³, and apply a smooth spatial intensity weight to create source B on the same grid. These are not two observed tracers and are not a full-M33 benchmark. Live log range is 0.001–1.
- Blender **5.2.1 LTS**, build `9e2066aef7ef`; Windows 10 build 19045; Ryzen 5 4600H, 12 logical CPUs; RTX 2060 **6 GiB**, NVIDIA driver **576.88**. Both benchmark runs report mains power throughout. Window **1100 × 850**, recorded viewport region **900 × 729**.
- Accepted Eevee defaults: Blended emission/transparency, overlap enabled, nearest scalar textures, image half precision disabled; temporal reprojection off, viewport samples 0, render samples 1, shadows/anisotropic filtering off. Standard colour management. Benchmark overlays/gizmos are hidden. All methods use the same framing and paths.
- **48 synthetic benchmark cases**: two passes × four volume counts × two viewing modes × three methods. The second pass reverses counts and method order. Another **12 cases** cover the M33 derivatives. No concurrent Blender render job runs during FPS timing. No earlier single-volume/NGC2903 benchmark suite was repeated.

“Cached ready” below includes new geometry/material/image registration, explicit texture upload, and 12 projection/side preparation draws. It excludes Blender startup, removal of an old assembly, FITS conversion and saving. Preparation includes shader readiness and first draws, plus small timer intervals; it is **not an isolated compiler timing**. OS and NVIDIA shader caches were not flushed. These are fresh assemblies from reusable PNGs, not cold-machine measurements.

Orbit FPS is synchronous `DRAW_WIN_SWAP` throughput including view selection, necessary material ordering and draw. Each pass measures 72 views after 12 warm views. Timed calls exclude the timer's wait interval. This is controlled redraw throughput, not natural mouse FPS. Reported FPS pools both passes' frame times; load times are the median of two observations. No statistical confidence interval is claimed. At one volume, the two passes differ appreciably (roughly 92–111 FPS across candidates); retain the raw ranges rather than interpreting small differences as meaningful.

## Loading and 3D performance

Each entry is **cached ready seconds / orbit FPS**. Separate-stack timings are retained as a performance control despite their colour-order failure.

| Method | 1 volume | 2 volumes | 4 volumes | 8 volumes |
| --- | ---: | ---: | ---: | ---: |
| Separate stacks | 2.38 / 100.6 | 4.64 / 86.4 | 9.46 / 62.5 | 22.76 / 39.5 |
| Interleaved planes | 2.22 / 102.7 | 4.52 / 83.3 | 9.70 / 56.9 | 22.65 / 35.3 |
| Shared planes | 2.39 / 99.0 | 4.20 / 102.0 | 8.06 / 84.1 | **Shader failure; timings excluded** |

At four volumes, shared planes give about **48% greater orbit throughput** than interleaving in this fixture. They also reduce geometry/material construction: 1.54 s versus 2.49 s. Upload is approximately 1 s for either method because the scalar-image count is unchanged. First-view preparation is 5.52 s versus 6.26 s.

At eight interleaved volumes, the 22.65 s load comprises approximately **8.57 s construction, 1.98 s upload and 12.10 s first-view preparation**. Orbit p95 is **114 ms**, while mean live-range-edit redraw is **20.3 ms**. Thus the average FPS hides occasional projection/order-change pauses. The fast accepted single-volume switching behaviour should not be assumed to scale unchanged to eight times the materials.

The stock external exporter was timed independently with its normal ten-worker policy. Complete all-projection conversion took **3.09–4.01 s per synthetic source**, including coordinator startup, FITS read, encoding and PNG creation. Sequential preparation totals were **6.22 s for two**, **12.78 s for four**, and **27.13 s for eight**. All methods reuse these identical files. These common costs are additional to the cached loads above; their sum is not presented as a measured end-to-end UI load. Fixture generation itself is excluded.

![Loading and FPS](../work/viewer-checks/multivolume-step1/performance.png)

## 2D overlays and live controls

2D uses simultaneous alpha overlays over black. Each entry supplies its own opacity transfer; this intentionally differs from the existing opaque single-file slice viewer. With Grey and linked intensity, colour and coverage both depend on intensity, making faint emission darker. Ordinary single-file 2D behaviour was not changed.

| Method | 2-volume cached ready | 4-volume cached ready | 8-volume cached ready | Warm playback FPS: 2 / 4 / 8 |
| --- | ---: | ---: | ---: | --- |
| Separate stacks | 0.46 s | 0.59 s | 0.88 s | 67.2 / 46.1 / 27.5, with incorrect ordering |
| Interleaved planes | 0.43 s | 0.58 s | 0.83 s | 68.5 / 47.1 / 27.8 |
| Shared planes | 0.43 s | 0.63 s | Failed | 68.1 / 50.9 / unavailable |

Stationary-slice 2D orbit/redraw is approximately 133–147 FPS for valid multi-volume cases. **Playback is slower** because image bindings change. First playback of frames 35–50 includes lazy image registration/upload; the second pass uses the same retained images. For eight interleaved volumes these rates are **24.9 and 27.8 FPS** respectively. Only the visible projection updates during playback; changing projection synchronizes its quad to the shared frame. No production timeline or GUI was added.

All candidates preserve independent range/log, colour range/log, palette/tint, opacity, brightness/contrast, Clip Alpha and visibility through their own groups. Tests changed one entry while leaving another's parameter image unchanged. Colour-only changes produced **exactly zero alpha difference** in both modes, with unchanged object/plane/material counts. Mixed encodings, linked/independent colours, reversed stretches, optional brightness/contrast alpha effects and hiding one volume were rendered against the reference. No live edit invokes an exporter or rebuilds geometry. New palettes may create a small remembered lookup image.

| 3D edit, mean update + draw | Separate stacks | Interleaved planes | Shared planes |
| --- | ---: | ---: | ---: |
| Range, 2 volumes | 10.1 ms | 10.4 ms | 9.4 ms |
| Range, 4 volumes | 12.1 ms | 13.7 ms | 10.0 ms |
| Range, 8 volumes | 16.0 ms | 20.3 ms | Failed |
| Palette, 2 volumes | 229 ms | 227 ms | 481 ms |
| Palette, 4 volumes | 241 ms | 256 ms | 880 ms |
| Palette, 8 volumes | 267 ms | 281 ms | Failed |

Palette tests alternate hot/viridis four times per pass; they include initial allocation when needed and shader/material invalidation. They are not slider latencies. The shared compositor references every volume's appearance from each slice material, increasing the cost of a palette change. Logical controls can nevertheless be presented through the same compact UI as independent materials; a complicated user-facing blend-mode interface is unnecessary.

## Accuracy and capacity

The float64 reference starts from the **quantized scalar arrays actually exported**, then applies the production transfer/palette definitions. It composites premultiplied colours front over back. Geometric depth dominates; **volume 0 has front priority at coincident positions regardless of viewing side**. Interleaving reverses depth groups while preserving the tied volume order. No artificial geometric offsets are used.

The main suite contains **150 renders**, plus two explicit unsupported-case records for shared eight-volume shaders. It covers 1/2/4/8 counts, both modes, six principal directions for multi-volume cases, one oblique direction per method at two volumes, control edits and 2D frames 0/25/99. There were also 18 pilot renders, 29 M33/endpoint/two-source renders and three corrected opaque-endpoint renders: **200 renders total**. Accuracy uses 100², 32-bit EXR output; this storage does not make Eevee's internal blending float64.

| Principal-view 3D comparison | Maximum RGB error | Mean absolute RGB error | Maximum alpha error |
| --- | ---: | ---: | ---: |
| One-volume control, all methods | 0.00778 | 0.000243 | 0.01160 |
| Two separate stacks | **0.65357** | **0.026783** | 0.01497 |
| Two interleaved volumes | 0.00880 | 0.000489 | 0.01463 |
| Two shared volumes | 0.00649 | 0.000295 | 0.01165 |
| Four interleaved volumes | 0.01125 | 0.000963 | 0.01597 |
| Four shared volumes | 0.00508 | 0.000386 | 0.01165 |
| Eight interleaved volumes | 0.01041 | 0.001362 | 0.01756 |

Errors are scene-linear values on a 0–1 scale; maxima run over the listed views, while mean RGB errors average them. The interleaved/shared residuals are consistent with the existing finite-precision display path: the one-volume control already shows accumulated differences, and one isolated slice agrees within **0.000488**. This does **not** prove every remaining error is caused solely by a particular GPU rounding operation. Oblique nearest-sampling comparisons have maximum RGB errors 0.01439/0.01365 for interleaved/shared, versus 0.36129 for separate stacks; their mean errors remain 0.000383/0.000232 versus 0.018712.

Thin 2D interleaved RGB error reaches 0.00125 at eight volumes; shared planes remain about 0.000488 through four. The separate-object 2D tie order does not match the reference (up to 0.80383 at four). Hiding one volume removes the major colour-order discrepancy. Opaque and zero-coverage regions were checked explicitly. The first endpoint attempt used an overly faint XY slice and did not reach alpha=1; an XZ-only correction reached both 0 and 1 for all candidates. Original results remain recorded rather than being described as a passed opacity endpoint.

For eight shared volumes, the GUI log reports `EEVEE: Material Shared_slice_forward_mesh uses too many samplers. (34/32)`. Both 3D and 2D screenshots are blank. Blender continued emitting draw timings without a Python exception; **all four affected benchmark cases are excluded**, including their misleadingly high FPS. No seven-volume boundary search or workaround was attempted. The precise count is specific to this graph, Eevee configuration and tested backend; it is not a universal eight-volume limit.

## M33 and two-source proof

The M33 derivatives reproduce the performance ordering: separate/interleaved/shared 3D cached readiness **4.69 / 4.49 / 4.21 s**, orbit **86.7 / 84.4 / 101.9 FPS**. Across the three principal rendered views, maximum RGB error is **0.6211 / 0.00760 / 0.00536**. 2D warm playback is **64.7 / 67.6 / 71.5 FPS**. These crop results support the synthetic comparison; they do not predict full-size multi-volume FITS performance.

A small shader proof connects **source A only to alpha and source B only to colour**, in both modes, without generating combined images. The sources use different scalar encodings. Changing B's colour range/log/palette changes RGB while leaving A's alpha exactly unchanged. Changing B's unused opacity or A's unused colour leaves the rendered output pixel-identical. Maximum reference RGB error is 0.00806 in 3D and 0.000487 in 2D, comparable to the ordinary single-volume control. This supports the planned separate two-file mode, but does not implement its loading, UI, persistence or source-role validation.

## Resources and structural edits

All three methods retain **300N scalar images** for N fully prepared 3D volumes and N appearance groups. For the initial 2D frame they use 3N scalar images, growing only as new frames are read.

| Method | 3D objects | 3D planes / materials | Initial 2D objects | 2D planes / materials |
| --- | ---: | ---: | ---: | ---: |
| Separate stacks | 3N | 300N / 300N | 3N | 3N / 3N |
| Interleaved planes | 3 | 300N / 300N | 3 | 3N / 3N |
| Shared planes | 3 | 300 / 300 | 3 | 3 / 3 |

Eight interleaved volumes therefore use **3 objects, 2,400 planes/materials and 2,400 scalar images**, plus 16 small palette/control images before additional palette choices. A shared shader saves geometry and material datablocks, not scalar storage or independent per-volume transfer calculations.

The structural experiment rebuilds a complete new assembly while retaining the previous one, prepares its views, then retires the old resources. This is an intentionally straightforward prototype, **not an optimized Add/Remove operator**: sources are re-registered rather than deduplicated between assemblies. Each transition was measured once, with six preparation draws rather than the main load test's twelve.

| Method | Add 2→4: ready / retire old | Remove 4→2: ready / retire old |
| --- | ---: | ---: |
| Separate stacks | 10.62 / 4.93 s | 6.51 / 7.01 s |
| Interleaved planes | 10.67 / 4.79 s | 6.21 / 6.63 s |
| Shared planes | 7.90 / 3.21 s | 4.61 / 3.91 s |

Final resource counts return to the expected target counts. These timings expose cleanup as a real implementation concern: incremental source reuse, efficient retirement and cancellable staging need attention in Step 2. They do not establish production cancellation or rollback behaviour.

An initial Windows memory probe incorrectly returned zero because of its process-handle declaration; those main-benchmark fields are **invalid and unused**. The corrected M33/staging probe records nonzero values. At the staged pre-commit samples, process working set reaches about **1.1 GiB** and private committed memory about **2.6 GiB**, including Blender and retained old/new assemblies. Sequential allocator/driver caching prevents treating these as isolated per-backend memory costs. No reliable per-case peak VRAM measurement or memory-capacity extrapolation is claimed.

## Evidence, reproduction and remaining work

Authoritative experiment scripts are in [`tools/multivolume_experiment/`](../tools/multivolume_experiment/): `fixtures.py`, `engine.py`, `pilot.py`, `benchmark.py`, `accuracy.py`, `m33_fixtures.py`, `operations.py`, `supplement.py`, `endpoints.py`, `summarize.py`. They import existing viewer helpers but do not register or change the production viewer.

Evidence directory: [`work/viewer-checks/multivolume-step1/`](../work/viewer-checks/multivolume-step1/). Key files:

- [`tables.md`](../work/viewer-checks/multivolume-step1/tables.md): full load breakdown, p95, controls and playback tables; [`summary.json`](../work/viewer-checks/multivolume-step1/summary.json) retains repeat ranges.
- `benchmark.json` / `m33-benchmark.json`: all raw frame samples, conditions and resource counts; corresponding logs preserve shader errors. Invalid shared-eight timing records remain in raw evidence, not the summaries.
- `fixtures.json`, `m33-fixtures.json`: source recipes, measured export times, manifests and paths.
- `accuracy.json`, `accuracy-summary.json`, `supplement.json`, `endpoints.json`: numerical results and control invariants. `accuracy/` holds EXRs and paired actual/reference arrays.
- `operations.json`: staged rebuild/retirement and corrected memory observations. `benchmark-*.png` / `m33-benchmark-*.png` preserve actual GUI views.

Run fixture generators with Blender's standalone Python. Run `pilot.py`, `accuracy.py`, `supplement.py` and `endpoints.py` through Blender `--background --factory-startup`. Run `benchmark.py` (and `-- --m33`) and `operations.py` in separate foreground test windows with `--factory-startup -p 40 40 1100 850`, using the project's isolated `BLENDER_USER_RESOURCES` as in `docs/BLENDER_WORKFLOW.md`. Do not run other GPU workloads alongside benchmarks. Run `summarize.py` with standalone Python after results are complete. No exporter or FITS edits are needed to replay renderer comparisons from these fixtures.

Remaining uncertainty: other GPUs/backends, cubes larger than these fixtures, more than eight independent stacks, realistic multi-tracer mixtures, extra oblique/boundary cases, unaligned or differently sampled inputs, natural mouse interaction, and scientific suitability of the chosen list-priority overlay. Pure shader-compiler time and per-case peak VRAM remain unmeasured. Production source registry, compact GUI, add/remove/cancel transactions, shared-image ownership, migration, save/reopen and mode snapshots belong to subsequent steps. The existing opaque single-volume viewer is untouched; it was not re-benchmarked here as a regression suite.

The supplied/reference FITS files and master blend were not edited. The master SHA-256 remains `B307D7F9CFA53906AAC24E635B2AF946670114AEEDC95560AA5EA7BDAF9529AA`. **Next action: Rhys reviews these trade-offs and chooses the rendering direction before Step 2.**
