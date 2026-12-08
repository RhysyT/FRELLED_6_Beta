# Stage 40 — two numerical checks, then the full regression run

Prepared 8 December 2026 at Rhys's request for a fresh conversation. This
handoff does not implement changes or execute tests.

## Agreed next scope

Rhys accepted the recommendation to make two small test improvements, validate
them, then run the complete maintained regression suite in a fresh isolated
folder. Preserve scientific expectations and tolerances. No release ZIP rebuild,
installed-extension update, push or further roadmap stage is included.

At conversation startup, read `AGENTS.md` and `docs/CURRENT.md`. Read
`docs/BLENDER_WORKFLOW.md` before executing Blender. This handoff and the linked
review provide the needed context. Other historical reports need not be loaded
unless a concrete failure requires them. Before editing technical documentation,
follow the current external TechGuide location specified by AGENTS.

## Starting checkpoint

The test-review implementation is committed locally as `dff2cc2`. The maintained
selection has **190 entries from 181 scripts**, with **664 tools** inventoried.
All 190 entries received a source safety/relevance review. **26 affected entries**
have passing results matching their final source hashes. The other **164 entries
were not run**. This is not a full-profile pass.

[Review and corrections](README.md), [resolved results](RESOLVED.json) and
[per-entry source record](SOURCE_REVIEW.json) contain the evidence. Runtime work
is retained under `../Beta Release Testing/P67/`. Do not overwrite or clean it.

The suite now has explicit Eevee fixtures for native numerical/overlay checks,
trusted GUI startup, corrected panel captures, positive-failure-count rejection
and fresh M33 GPU fixtures. GPU defaults, mode returns, velocity, failure handling,
editing, depth, figures and animation workers are covered. No production code or
scientific tolerance changed during that review.

## Improvement 1: independent reduction values

Give the existing numerical section of `tools/check_intensity_shading.py` a
standalone maintained entry, for example `gpu_reductions`. Its `numerical()`
function compares the production renderer against independent NumPy Maximum,
Minimum, Mean, Median and Sum results for **270 combinations** of storage,
projection and ray variants. It includes invalid samples, sparse slices,
clipping, depth stopping and perspective. Tiny synthetic arrays force multiple
texture pages. `mask_checks()` separately checks finite masks against generated
FITS fixtures, including scaling/BLANK and singleton dimensions.

Currently `run_numerical()` writes `OUT/numerical.json` and automatically
schedules `begin_integration()`. That older integration section contains a
superseded Eevee-default assertion. Introduce a narrowly scoped numerical-only
invocation which writes the required report and exits cleanly. Preserve the
independent expectations and tolerances. Review the imported
`check_projection_probe.inverse_for` helper before using it.

Wire this numerical-only mode into `tools/regression_manifest.json` as a native
GPU-context check with isolated output and a mandatory result artifact. It needs
neither P55 nor a loaded M33 viewer. Update its existing inventory disposition
and check IDs. Standard accumulation already has separate compositing coverage.

## Improvement 2: mandatory depth assertions

`tools/check_opaque_perspective.py` records independent count/depth comparisons
for Standard accumulation and Maximum. Their existing assertions execute only
when `FRELLED_REQUIRE_DEPTH=1`. The maintained `gpu_opaque_perspective` entry
currently omits this variable. Make those existing comparisons mandatory for
the maintained invocation, retaining its current output-directory environment.

The saved report, `checks/gpu_opaque_perspective-0.json`, contains 32 cases.
The largest count discrepancy is one sample and the largest mismatched-pixel
count is 10 out of 127 × 95 pixels. These satisfy the existing limits of at most
one sample and less than 0.2% of pixels. Do not relax those limits merely to
obtain a pass. Existing fast-Maximum assertions also remain.

## Validation and full run

1. Re-run the static inventory/dependency/syntax audit and read-only selection.
   Validate the two new/strengthened invocations and any genuinely affected
   harness checks. Do not repeat the preceding 26-entry selection by default.
2. Freeze the resulting selection, then run `--profile full` once in a new
   disposable root under `../Beta Release Testing/`. The expected total is 191
   if one entry is added. Derive and report the actual total from the manifest.
3. Use `tools/run_regressions.py`, its resource isolation and process containment.
   Choose a short root and check expected ordinary paths, including nested worker
   hashes/product names, before starting Windows tests. Keep normal preferences,
   shared image assets, supplied FITS inputs and earlier evidence separate.
4. Preserve the original aggregate and failures. Classify failures as stale test
   assumptions/setup or possible application faults before changing anything.
   Do not weaken scientific assertions to hide a discrepancy. Follow AGENTS for
   any apparent production bug and report actual validation limits.
5. Inspect the affected screenshots needed for any visual correction. Record
   the full-run outcome, focused follow-ups and source hashes. Update CURRENT
   concisely and make local commits. Stop before package building or pushing.

The established Windows executables are
`../blender-5.2.1-windows-x64/blender.exe` and its scientific interpreter,
`../blender-5.2.1-windows-x64/5.2/python/bin/python.exe`. No dependency reinstall
is planned. The runner defaults to `../Beta Release Testing/R4/`; an explicit
`FRELLED_WORK_DIR` can select another fresh short root. An example full invocation
after preparing that environment is the scientific Python with
`-B tools/run_regressions.py --profile full`.

Keep the accepted exclusions: no live-service sweep, capacity/FPS benchmark,
8k image cube, development-era compatibility campaign or expanded machine/GPU
matrix. Linux and installation/package validation remain separate scopes.

## Preserve the existing working tree

Rhys has uncommitted changes to AGENTS, Roadmap, several help/manual files and
`DisplayControls.png`, a deletion of `docs/TechGuide.md`, and an untracked
`FRELLED 6/docs/manual/index.md.backup`. Inspect current Git status rather than
assuming this list is exhaustive. Leave these edits intact and outside the
test-change commit unless Rhys asks otherwise. Do not edit Roadmap.

Stage 40 remains open pending this validation and Rhys's acceptance.
