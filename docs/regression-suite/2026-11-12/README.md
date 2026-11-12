# Phase 5 regression run — 12 November 2026

The complete maintained Windows profile ran to completion. At the initial
checkpoint, **162 of 173 entries
passed across the full run and focused follow-ups. Eleven entries remain failed,
with none blocked.** This is not a clean full-profile pass. The separate portable
table browser regression passed **24 assertions** in headless Edge.

Only test wiring, fixtures, diagnostics and regression documentation changed
before that checkpoint. Application code was not modified then. Phase 5 remains open.

Subsequent [small fix batches](FIXES.md) record authorised corrections after this
checkpoint. Batch 1 resolves the converter import failure with 30 focused
assertions passed. Batch 2 aligns the SPH test with accepted recovery behaviour,
with 36 SPH and 22 recovery assertions passed. Batch 3 corrects the viewport
fixture's asynchronous timing, with all 20 original assertions passed.
Batch 4 corrects first-cube stretch initialisation, with five focused entries passed.
Latest recorded outcomes are 166 passed and 7 failed, with none blocked. These follow-ups do not establish
a new clean full-profile pass. Rhys requested deferring that run until the
initial failures are resolved.

## Runs and evidence

Blender 5.2.1 LTS and its scientific Python were used, starting from revision
`58b2eda35af58d8ea70f0dca5c89185574556534` with local test-maintenance changes.
The audit now accounts for 451 Python/PowerShell tools and schedules 173 entries
from 165 distinct scripts. The 293-script Phase 2 baseline remains inventoried.

| Run | Passed | Failed | Blocked | Evidence |
| --- | ---: | ---: | ---: | --- |
| Full profile, `78abe890e5ad` | 149 | 21 | 3 | [Aggregate](full-results.json) |
| Harness follow-up, `2d8450700445` | 12 | 0 | 0 | [Aggregate](harness-rerun-results.json) |
| Fixture follow-up, `5c1eb893c6c7` | 3 | 2 | 0 | [Aggregate](fixture-rerun-results.json) |
| SPH diagnostic, `1b2e38959f8b` | 0 | 1 | 0 | [Aggregate](sph-diagnostic-results.json) |
| Latest outcome for each full-profile entry | 162 | 11 | 0 | [Reconciled results](latest-results.json) |

Follow-ups include prerequisites, so their counts must not be added directly to
the first row. The reconciled file uses the latest outcome per entry and retains
its source run. [Browser evidence](browser-checks.json) is additional to these
173 entries. The full profile took approximately 35 minutes. This duration is
not a performance benchmark.

Complete generated projects, per-entry logs and successful assertion reports
remain under `%TEMP%/FRELLED-regression-20261112/Runs/<run ID>/`. Failed-entry
logs, the SPH pixel diagnostic and affected animation-worker logs are retained
in [failures/](failures/) alongside these aggregate reports.

## Failures requiring investigation

| Entries | Observed failure and next investigation |
| --- | --- |
| `particle_template`, `stage16_display_files`, `stage16_fits_template` | Animation preparation reached “Choose where to keep the existing images…” in a worker that should operate from its explicit configuration/destination. The workers then exited without results. Investigate reuse of existing shared images during noninteractive preparation. |
| `stage16_cancellation` | Rendering the copied prepared scene failed before the cancellation scenarios, reporting “Original cube PNGs are missing. Load data again.” Investigate copied animation/image references. Later cancellation assertions were not reached. |
| `multivolume_refinements` | The initial import-only load failed its expected spectral stretch of 9/5. Investigate first-import stretch initialisation. Later assertions in this entry were not reached. |
| `stage21_sph` | A four-column negative-radius source had `size_source='COLUMN_4'` and status `Particle radii must be non-negative.`, but `loaded` remained `True`. Investigate failed-load state and retention of the preceding runtime component. |
| `stage21_sph_viewport` | The fuzzy-first/opaque-foreground depth assertion failed. The sampled foreground centre was red, approximately `[0.250158, 0, 0]`, where the test expected green. Radial-profile, half-opacity and overlap assertions had already passed. Investigate draw order/depth with GPU particle components. |
| `particle_images` | `convert_gadget_particle_snapshot.convert` loads `particle_io.py` without package context. Its relative `safety_policy` import raises `ImportError`. The converter assertions after this point were not reached. |

Rhys reported closing two unresponsive Blender windows during the full run.
The affected animation-worker logs end at the image-location choice. These are
interrupted failures, not successful checks or proof of a renderer crash. The
main animation, logarithmic interpolation and extended animation entries passed,
including the extended cancellation/failure cases. They do not cover the failed
copied-scene path above.

Three further entries require harness review before attributing a product defect:

| Entry | Remaining mismatch |
| --- | --- |
| `stage10b` | Expects routine Astropy repair warnings to be absent from `warnings.catch_warnings(record=True)`. Current diagnostic handling can retain them internally while suppressing console output. Check the intended capture/output boundary before changing the assertion. |
| `stage10c_history` | The old fixture mocks browser opening but not the newer asynchronous SIMBAD server check. It starts another query while the first remains pending. Update the offline async fixture and verify history completion. |
| `stage13_region_figures` | After updating the renzogram builder call, it advances to its synthetic 2D slice fixture. That fixture assigns a dataset token without a manifest. Current channel filtering then raises a missing-manifest error. Supply a valid bounded slice fixture and rerun the remaining assertions. |

## Test maintenance and recovered coverage

The initial audit stopped on 16 unreviewed recent tools. Fourteen were added to
the maintained selection with 16 invocations, including background/native casual
analysis and project prompts. Two live survey probes were explicitly inventoried
as excluded from deterministic execution. Optional live modes remain unselected.

The loading UI invocation now enables event simulation. Repository inspection
has its own image repository, so earlier loading tests cannot alter its exact
fixture row count. Four recent survey checks now use `regression_paths.isolated_job`
to avoid excessive nested UUID paths on Windows. Their ordinary standalone
behaviour retains the existing unique-job helper. All affected entries passed.

The spectrum-control expectation now uses the accepted minimum-minus-10%-range
lower limit. Loading shortcuts preserve initially unchecked FITS visibility.
The catalogue column-selection fixture bypasses the availability probe and uses
its mocked TAP fetch. Its first run inadvertently reached the new network probe
and mirror path, so the complete first run should not be described as entirely
offline. The corrected follow-up passed without that probe. Spectrum refinements
and integration, initially blocked, also passed.

The synthetic minimum-range manifest now declares its empty projections. The
legend fixture supplies `reverse=False`. Both passed. The region-figure fixture
uses the current combined-renzogram builder, exposing the later slice-fixture
gap above. The SPH test retains its original four-column assertion. Its final
diagnostic rerun records the loaded/error inconsistency without changing the
expected radius validation.

Representative recreation panel/flight, catalogue HTML and corrected loading UI
captures were inspected. Automated numerical/pixel checks do not establish manual
interaction quality, other-GPU behaviour, live provider availability or headset
functionality. No settled benchmark or 8k image cube was run. Supplied FITS,
normal preferences, durable images and user projects were preserved.

Next: investigate the animation reuse dialog, copied animation assets, SPH load
state/depth, first-import stretch and converter import. Repair the three remaining
harness scenarios, run focused checks, then obtain a clean full-profile result
before Phase 5 acceptance.
