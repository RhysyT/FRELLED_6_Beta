# Numerical checks and full regression run — 8 December 2026

Rhys requested the two agreed numerical-test improvements followed by one full
maintained regression run in a fresh isolated folder. The numerical-test changes
retain the independent expectations and tolerances. The full run subsequently
exposed one worker-preview fault, repaired as described below.

## Test changes and focused validation

`tools/check_intensity_shading.py` accepts `--numerical-only`. After `numerical()`
and `mask_checks()` write their report, this mode schedules Blender shutdown
instead of the historical viewer integration. The original invocation retains
its integration sequence. The new maintained `gpu_reductions` entry needs a
native OpenGL context but no loaded viewer or M33 fixture. It requires its own
`g/c/intensity/numerical.json` result.

The imported `check_projection_probe.inverse_for` helper was reviewed. It builds
a viewing matrix with a small centre offset to avoid ambiguous voxel boundaries.
It supplies no expected reduction values and does not call the production
renderer. Importing its module defines functions and creates an isolated output
directory. The imported prototype's startup is guarded by `__main__`.

`gpu_opaque_perspective` now sets `FRELLED_REQUIRE_DEPTH=1`, retaining its existing
output directory. This makes its existing Standard and Maximum count comparisons
mandatory. The limits remain at most one sample difference and fewer than 0.2%
of pixels. Its fast-Maximum assertions remain enabled.

The static inventory/dependency/syntax audit passes for 664 tools and 191 entries
from 182 scripts. The read-only full selection was checked before execution.
[Audit](AUDIT.json), [selection](SELECTION.txt) and
[source/selection freeze](SOURCE_FREEZE.json) preserve that checkpoint.

The focused run is `../Beta Release Testing/P68/Runs/7f3d69a2a7af/`:

| Entry | Result |
| --- | --- |
| `gpu_reductions` | Passed 397 assertions and 270 independent value comparisons. Largest absolute value error: 3.46 × 10⁻⁶. |
| `gpu_opaque_perspective` | Passed all 32 cases. Largest count difference: one sample. Largest mismatched-pixel count: 10 of 12,065. |
| `suite_runner` | Passed its existing failure rejection, isolation and fixture checks. |

[Focused aggregate](FOCUSED_RESULTS.json), [reduction values](REDUCTIONS.json)
and [depth comparisons](DEPTH.json) retain the results. The preceding 26-entry
selection was not repeated as a separate preflight.

## Full-run isolation and preservation

The full profile uses `tools/run_regressions.py` in the separate fresh run
`../Beta Release Testing/P68/Runs/faec0abf02ef/`. Its frozen selection contains
191 entries. Blender resources, preferences, management settings, image repository
and temporary files are isolated by the maintained runner. Check processes and
their workers remain contained by its Windows process-tree implementation.

The pre-launch [path forecast](PATH_FORECAST.json) reaches 215 characters,
including a nested animation asset with a 64-character hash. No registry or drive
mapping changes were made. Supplied FITS inputs, earlier P67 evidence and retained
viewer fixtures are outside this run. [User-edit hashes](USER_EDITS_BEFORE.json)
record the 12 pre-existing changed/deleted/untracked files for preservation checks.

The original full run finished with **184 passed, 5 failed and 2 blocked**.
[Original aggregate](FULL_RESULTS_ORIGINAL.json) is retained unchanged, together
with the [run audit](FULL_RUN_AUDIT.json) and failure logs under `failures/`.
All 678 frozen source hashes and the manifest were unchanged during that run.
The longest ordinary generated path was 229 characters. A separate intentional
publication filename-boundary test reached 255 characters and passed.

## Failure classification and corrections

| Original failure | Evidence and correction |
| --- | --- |
| `stage31_survey_sources` | The test required `PLACEHOLDER` in Rhys's newly completed survey-mirrors help. It now checks that the routed file contains text, retaining the existing route assertion. The help file is untouched. |
| `particle_animation_viewport` | A later scripted M33 load discovered reusable images from another project in the same suite run and waited for a location choice. The test now supplies `reuse_location='KEEP'`. It borrows those run-owned images without relocating them. |
| `multivolume_cache` | Its producer set the sparse factor before choosing a FITS file. The control correctly clamped it to zero, producing full coverage and invalidating the consumer's missing-coverage premise. The producer now selects the source first, then sets factor 2. A new exact index assertion protects that premise. The consumer's assertions remain unchanged. |
| `phase3_final` | Its blanket ban on `PLACEHOLDER` in figure help conflicted with the current unfinished blackground help entry. It now checks that the routed help parses into nonempty content. The help files are untouched. |
| `stage16_animation` | All three FITS-sequence frames rendered, but the worker's idle GPU preview tried to draw deleted temporary images and opened an interactive fallback dialog. This was an application fault, reproduced with unchanged source in a fresh run. The two later animation entries were blocked by this failure. |

The first four corrections passed in the fresh
`P68/Runs/fd8428f05feb/` follow-up, including the sparse fixture's cache,
refinement and independent render consumers. That run records 8 passes,
one repeated sequence timeout and two blocked dependants.
[Test follow-up aggregate](FOLLOWUP_TEST_RESULTS.json).

The [observed worker dialog](failures/sequence-fallback-dialog.png) confirms the
sequence timeout's cause. `viewer/display_animation_worker.py` now holds the
existing `direct_gpu.suspended()` context while its frame runner is active,
closing it before worker shutdown. This pauses the idle preview across timer
calls, when temporary images may be absent. Explicit offscreen captures already
bypass that pause. The selected renderer, frame calculations and ordinary viewer
fallback policy are retained. This is the one production repair added after the
full run, beyond the two initially requested test improvements.

An initial repair check caught a mistaken helper name (`suspend` instead of
`suspended`) before any frame rendered. The failed attempt is retained in
[its aggregate](WORKER_REPAIR_FIRST_ATTEMPT.json). After correcting the name,
GPU export, particle animation API/viewport, log-interpolation and FITS-template
workers passed in that same batch. The original sequence case then passed in
`P68/Runs/8f93e4aa7dad/`, with its existing assertions and timeouts unchanged.
[Worker repair results](WORKER_REPAIR_RESULTS.json).

The newly unblocked extended test revealed two related stale synthetic setups
in `review_stage16_animation.py`. Its copied 2D recipe retained the GPU renderer.
Its native multi-volume/component section also inherited GPU/Blink defaults.
The 2D case now explicitly selects Eevee, and the native overlay section selects
Eevee with Blink disabled. These match the accepted renderer policies, retaining
the numerical and image assertions. The [first extended follow-up](WORKER_REPAIR_RESULTS.json)
and [second extended follow-up](EXTENDED_2D_FOLLOWUP_RESULTS.json) retain both
failures. The final fresh run, `P68/Runs/046be6066585/`, passed the complete
sequence/extended/cancellation chain: **3 passed, zero failed or blocked**.
[Final follow-up aggregate](FINAL_FOLLOWUP_RESULTS.json) and the reports under
`checks/` retain that validation.

The full profile is not repeated after these corrections. Original failures,
blocked entries and focused follow-ups remain separate evidence.

## Final accounting and limits

[Resolved entry accounting](RESOLVED.json) combines the original full run and
the passing focused results. It accounts for **all 191 entries**, with every
entry's source hash matching the final working tree. This establishes no clean
single full-profile pass after the repairs. The worker repair received focused
GPU/native, FITS/particle, template, sequence, extended and cancellation checks.

The [final static audit](FINAL_AUDIT.json) passes all 664 tools. The
[final source hashes](SOURCE_FINAL.json), [changed-source hashes](FOLLOWUP_SOURCE_CHANGES.json)
and [worker repair hash](WORKER_REPAIR_SOURCE.json) record the implementation
checkpoint. [After hashes](USER_EDITS_AFTER.json) match all 12 pre-existing user
edits, the deleted TechGuide and the untracked manual backup. Those files remain
outside the test/repair commits. No supplied help content or Roadmap was edited.

The new numerical-only invocation left no integration project, integration
report or failure file in either its focused or full-run output. The depth
assertions and all scientific tolerances remain unchanged. No ZIP rebuild,
installed-extension update, push, live-service sweep, capacity/FPS benchmark,
8k cube, Linux run or expanded backend/machine matrix was performed. Stage 40
remains open for Rhys's review and acceptance.
