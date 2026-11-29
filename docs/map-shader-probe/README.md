# VC1 map arithmetic shader probe

29 November 2026. Isolated feasibility/performance work requested by Rhys.
No production viewer, GUI, template, installer or scientific input was changed.
The synthetic maps are test inputs, not noise or continuum estimates.

**Assessment:** the arithmetic approach appears worth pursuing. Its cost is
measurable, particularly in Eevee, and these results do not establish a penalty
on Gallifrey. Most measured variable-map division cases added no more than about
17% in Direct GPU or 23% in Eevee. A higher short Eevee result and its focused
repeat are retained below. Production integration remains separate work.

## Scope

The existing VC1 PNG16 cache contains **620 × 139 × 1,543 voxels**. Every
plane and pixel was used, with one projection resident at a time. The three
stacks contain 1,543 XY, 139 XZ and 620 ZY planes. No new cube or PNG cache was
generated. The supplied FITS file was not needed for this experiment.

The baseline is the existing production PNG16 colour/opacity lookup. The two
main candidates decode the logarithmic scalar to flux, then either divide by a
spatial map or subtract a second spatial map before dividing. They encode the
result back onto the original lookup domain, retaining the baseline colour and
opacity settings. This measures the whole correction, including decoding and
re-encoding, rather than just an isolated division instruction.

The gain map varies smoothly between approximately 0.7 and 1.3. The subtraction
map varies between approximately −0.0003 and +0.0003 in the stored flux units.
Both are shared 620 × 139 maps, sampled by sky position in every projection.
The division represents an rms map expressed relative to a reference rms, or a
normalised primary-beam map. Changing the physical normalisation would also
require corresponding display ranges in a finished feature.

## Method

Blender 5.2.1, OpenGL, NVIDIA GeForce RTX 2060. Two fixed views per projection
(face-on and oblique) occupy substantial target area. Axis scales deliberately
frame each orientation, rather than reproducing a particular saved science view.
All tests use fixed transfer settings, 0.08 opacity and RGBA16F targets at
**1,200 × 800** and **600 × 400** pixels. The smaller target models the cube
raster workload of a 1,200 × 800 viewport at pixel size 2. It is not a measurement
of the complete native viewport at that setting.

Direct GPU uses the unchanged production scalar packing, batches, ordering,
clipping interface and accumulation code in `viewer/slice_gpu.py`, with only
the experiment's shader substituted. Seven alternating blocks of 12 passes
follow shader/allocation warm-up. One-pixel synchronous reads at block
boundaries wait for completed drawing. Preparation and texture uploads are
outside the timed blocks. The reported interval includes CPU submission and
GPU accumulation, not native scene drawing or final overlay composition.

Eevee uses the production appearance/lookup group and the existing PNGs on native
slice materials. A correction graph is inserted ahead of the lookup index.
Five alternating blocks of four complete `GPUOffScreen.draw_view3d` draws follow
warm-up. A tiny alternating view translation forces new draws, with one Eevee
sample and a one-pixel completion read per draw. Shader selection and its
warm-up draws are excluded. This interval includes the native Eevee pipeline.

These are completed offscreen draw intervals, **not presented FPS, mouse latency
or a direct comparison of the renderers' complete interactive frame rates**.

## Direct GPU results

The final arithmetic comparison (`a3`) measured the following demanding XY stack:

| View / target | Baseline | Divide | Subtract then divide |
| --- | ---: | ---: | ---: |
| Face / 1,200 × 800 | 33.12 ms | 38.61 ms (+17%) | 41.66 ms (+26%) |
| Face / 600 × 400 | 9.73 ms | 11.24 ms (+16%) | 12.05 ms (+24%) |
| Oblique / 1,200 × 800 | 17.43 ms | 20.23 ms (+16%) | 21.83 ms (+25%) |
| Oblique / 600 × 400 | 5.67 ms | 6.57 ms (+16%) | 7.23 ms (+28%) |

Across all 12 cases, division ranged from negligible change to about **17%**
extra time. Subtraction plus division ranged from negligible change to about
**28%**. Small negative measurements at the short end are timing variation, not
evidence that adding correction makes drawing faster. The largest absolute
increases were 5.49 ms for division and 8.55 ms for the combined correction.

The matching XY neutral-map control (`a4`) retained the composite exactly. At
600 × 400 it measured 9.95 → 11.40 ms (+15%) for face-on division and 12.14 ms
(+22%) for combined correction. The oblique view measured 5.70 → 6.45 ms (+13%)
and 7.28 ms (+28%), respectively. Thus the added work has a measurable cost
even when the displayed colour and transparency remain identical.

The initial candidate comparison (`a2`) also tried a separate 65,536-entry
decoding texture in place of exponential decoding. That version was slower on
this GPU: approximately 5–58% extra time for division and 5–71% for combined
correction across the tested cases. The arithmetic candidate is the useful
direction from this comparison. This is a device-specific observation.

## Eevee results

The matched-target variable-map run (`e2`) measured:

| XY view / target | Baseline | Divide | Subtract then divide |
| --- | ---: | ---: | ---: |
| Face / 1,200 × 800 | 109.38 ms | 134.37 ms (+23%) | 150.90 ms (+38%) |
| Face / 600 × 400 | 38.91 ms | 47.37 ms (+22%) | 51.92 ms (+33%) |
| Oblique / 1,200 × 800 | 59.03 ms | 72.71 ms (+23%) | 80.54 ms (+36%) |
| Oblique / 600 × 400 | 24.05 ms | 37.94 ms (+58%) | 34.36 ms (+43%) |

The other eight cases measured approximately 6–22% extra time for division and
12–31% for combined correction. The small angled XY division result is an
outlier requiring a focused repeat: its five blocks ranged from 35.12 to
47.17 ms, whereas baseline blocks were mostly around 24 ms. It is retained in
the evidence, rather than discarded or treated as a universal penalty.

The focused neutral-map control (`e3`) uses maps of ones and zeros. It executes
the additional texture sampling and arithmetic while retaining the rendered XY
composite within 0.001 on the linear 0–1 RGBA scale. Longer blocks (12 timed draws
and 12 warm-up draws after each switch) measured:

| XY view / 600 × 400 | Baseline | Divide | Subtract then divide |
| --- | ---: | ---: | ---: |
| Face | 39.59 ms | 46.33 ms (+17%) | 49.20 ms (+24%) |
| Oblique | 24.74 ms | 28.40 ms (+15%) | 31.20 ms (+26%) |

The longer-block variable-map repeat (`e4`) measured **24.21 → 29.73 ms (+23%)**
for division and **32.01 ms (+32%)** for subtraction plus division. The initial
58% division result was not reproduced. Its cause has not been established.
The neutral control changes both map contents and sampling duration, so it does
not by itself identify the cause of the original high result. Short-run
variability remains relevant when interpreting these numbers.

## Checks and limits

The final Direct GPU run passed **27 assertions**. Independent CPU calculations
check variable map correction and sky-coordinate sampling in all three
orientations, including signed subtraction. Encoded scalar error must remain
below 0.000002 (less than one PNG16 code). Neutral maps also preserve all 65,536
PNG16 lookup colours and alpha values exactly for the arithmetic candidates.
Real VC1 composites must visibly change under division and subtraction.
The full Eevee variable-map run passed seven assertions (isolated configuration
and visible division/subtraction effects in all three projections). The neutral
Eevee run adds the unchanged-composite check. These are not an independent
full-domain numerical validation of Blender's node graph.

The extra Direct GPU storage is about 0.33 MiB per R32F spatial map, compared with
roughly 509–526 MiB for one projection's scalar pages. The decoding-texture
candidate adds another 0.25 MiB. Eevee uses Blender image textures for the maps.
Driver overhead and total process/GPU memory were not benchmarked.

These checks establish map arithmetic feasibility and its cost for this stored
positive/logarithmic PNG16 VC1 cache. They do not implement rms estimation,
continuum modelling, primary-beam metadata, invalid-noise handling, GUI controls,
packed-project lifecycle or S/N analysis/export. A spatial continuum map is
constant along each spectrum. A wavelength-dependent median-filter continuum
model would need a richer representation. No Gallifrey or native Linux result
is implied by these Windows measurements.

## Reproduction and retained work

The experiment sources are [launcher](../../tools/run_map_shader_probe.py),
[Direct GPU probe](../../tools/probe_map_shader.py) and
[Eevee probe](../../tools/probe_map_shader_eevee.py). From the checkout on Windows,
using an unused simple job name for each run:

```powershell
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_map_shader_probe.py --job new-direct --engine direct-extra
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_map_shader_probe.py --job new-eevee --engine eevee
```

The launcher prepares separate existing resource/configuration directories under
`../Beta Release Testing/MS/<job>/p`. New disposable outputs use `work_paths`
under that job's `w` folder. Ordinary anticipated paths are 193 characters.
It opens an isolated factory-startup Blender instance, without viewer registration
or trusted template execution, and closes only that instance.

Retained external jobs: `a1` (initial test colour-scheme identifier correction),
`a2` (completed candidate comparison), `a3` (completed arithmetic comparison),
`e1` (deliberately stopped resolution diagnostic) and `e2` (matched Eevee run).
Focused follow-ups are `e3` (neutral maps), `e4` (longer variable-map repeat)
and `a4` (matching Direct GPU neutral maps).
The `draw_view3d` diagnostic did not give the expected workload reduction from
`preview_pixel_size`; final tests therefore use explicit target dimensions with
that property fixed at 1. Earlier output is retained without cleanup.

All eight task-owned Blender PIDs were absent at closeout. Retained external
outputs total about **10.2 MB**, with a longest measured path of 105 characters.
All three experiment scripts passed syntax parsing and scoped whitespace checks.
The three PNG stack digests and slice counts match between the full Direct GPU
and Eevee runs. [Closeout validation](evidence/validation.json) records the
completed native reports and case counts. No full scientific regression suite
was needed for these experiment-only files.

Raw paired blocks and preparation records are in the retained
[Direct GPU arithmetic report](evidence/direct-arithmetic.json),
[initial decoding comparison](evidence/direct-candidates.json),
[Eevee variable-map report](evidence/eevee-variable.json) and
[Eevee neutral control](evidence/eevee-neutral.json), plus the
[longer Eevee repeat](evidence/eevee-repeat.json) and
[Direct GPU neutral control](evidence/direct-neutral.json).
Representative inspected channel-stack images are
[Direct GPU baseline](evidence/direct-XY-baseline.png) /
[corrected](evidence/direct-XY-corrected.png) and
[Eevee baseline](evidence/eevee-XY-baseline.png) /
[corrected](evidence/eevee-XY-corrected.png).
