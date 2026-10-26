# Regression-suite work in progress — 26 October 2026

**Historical shutdown checkpoint.** Work resumed later that day. See the
[completed suite review and validation](regression-suite/README.md) and
[current run guide](REGRESSION_SUITE.md). The unfinished status and temporary
migration helpers described below are historical.

Rhys requested a maintained regression suite after Phase 4 Stage 21, reviewing
the 293 Python scripts at `phase-2-complete` under both tools trees alongside
later checks. He then requested a handoff because the computer needs to shut
down. **The task is unfinished. Do not describe the suite as complete or green.**

## Workspace and scope

Continue in this checkout on `phase3-project-assets`. Changes are saved in the
working tree, **not committed or pushed**. `Roadmap.md` was already modified by
Rhys when this conversation began. It was not read or edited for this task.
Do not include it in a later test-maintenance commit. Stage 21 is complete per
Rhys's current instruction. No Stage 22 development is authorised.

`docs/CURRENT.md` and `docs/BLENDER_WORKFLOW.md` were read. The storage report
and local Git policy were also read. There was no delegation or model switch.
Production changes must remain limited to confirmed bugs encountered here.
No retained benchmarks, prototypes, reference logs, supplied FITS files or
template blends were intentionally changed. Verify the final Git diff before
delivery. All test products are external, under `../User Stuff/Testing/`.

## Implemented, still needing final review

- `tools/run_regressions.py`: manifest-driven Windows runner. Scientific Python,
  background Blender and GUI profiles, prerequisite ordering, fresh output
  folders, isolated preferences, contained processes/timeouts, per-check logs,
  completion markers and required JSON reports. Failures and blocked checks
  make the aggregate run unsuccessful. `--checks` includes prerequisites.
- `tools/regression_manifest.json`: current selection and result contracts.
  `science`, `background` (default), and `full` profiles. The full profile adds
  GPU/animation checks. Inspect this file for the exact current list.
- `regression_execute.py`: child entry point, explicit tools import path for
  Blender, configuration assertion before viewer imports, preference autosaving
  disabled, and completion/report checks. It executes actual source unchanged.
- `regression_paths.py`: rebase old work paths into the new run, resolve supplied
  FITS read-only from `../User Stuff/FITS Files/`, call the maintained project-save
  helper, and establish project folders for checks predating that requirement.
- Many selected older checks have small path/save/setup migrations. Individual
  stale expectations were adapted for current live-log offsets, unit voxels,
  freely placed maps, region-scoped markers/text sizes, opaque renzograms,
  current native help, project-owned assets and current UI layout adapters.
- `prepare_regression_viewer.py` builds a fresh sparse M33 viewer with both modes.
  Retained voxel/heightfield checks use it. The heightfield benchmark is disabled
  without reading or overwriting old benchmark results.
- `check_regression_runner.py` tests dependency and report failure handling.
  `check_spectrum_publication_paths.py` tests the confirmed production fix below.
- `audit_regressions.py` is a **draft** completeness validator. It expects
  `docs/regression-suite/inventory.json`, which has **not yet been written**.
  It is not wired into the runner yet. Do not claim the per-script review ledger
  or omission-prevention audit is finished.

Temporary `_*.py` scripts in tools are one-time migration helpers. **Do not rerun
them**: several would duplicate imports/entries or overwrite later adjustments.
Remove these task-created helpers after using this handoff. `_audit_regression.py`
and `_audit.txt` retain the static source-review extraction (docstrings, paths,
imports and assertion counts). All 293 baseline paths were enumerated and all
current Python sources were AST-inspected, but dispositions have not yet been
persisted in the required per-script inventory. Final exclusion review remains.

## Confirmed production bug

Only `FRELLED 6/viewer/spectrum_job.py` was intentionally changed in production.
`publish_science` appended `.publish` to a valid 255-character product path,
making the temporary hard-link path exceed Windows' limit and fail. The loop
now uses a short indexed temporary name `.publish-N`. Rhys was informed.
The focused near-limit publication/replacement check passed, as did the restored
project-folder worker check after this fix. This is not general long-path support.

The runner output prefix was also shortened to `Testing/Runs/<12 hex digits>/`.
Some Stage 16 checks use short per-run folders rather than nesting another UUID
job beneath an already unique suite run. Earlier overly long suite prefixes
caused fixture-only failures. Do not generalise those failures to science bugs.

## Evidence and actual results

All paths below are relative to `../User Stuff/Testing/`. Each has `results.json`
and `logs/`. Reports record a dirty working tree; do not sum repeated checks as
independent coverage or cite these as one clean full-suite pass.

| Run | Passed / failed / blocked | Meaning |
| --- | --- | --- |
| `Jobs/regression/c71f256b11b64318b469c2262de7d2d8` | 16 / 2 / 1 | First scientific pass. Old live-log expectation and absent prototype-exporter fixture. Both test issues were addressed later. |
| `Jobs/regression/24ce3c62dbce4a8e8292fea34bff30f7` | 54 / 40 / 5 | First broad pass. Included runner import-path and many obsolete-fixture failures. |
| `Jobs/regression/94ada655690240c0b6ea840a4f62e077` | 10 / 11 / 1 | Geometry/height checks passed. Some tests ran while setup migrations were being edited. |
| `Jobs/regression/f6fe5513a106481e93bc8ec6895abfc9` | 82 / 19 / 1 | Broad background pass before the final fixture/assertion adjustments. |
| `Jobs/regression/cdf49779b3fc4ad697eef4ea4bfb6c38` | 7 / 2 / 0 | Figure/camera GPU export and Timeline passed. SPH probe and long Stage 16 fixture prefix failed. |
| `Runs/423224012f76` | 16 / 8 / 2 | Focused retries. Scientific maps, spectrum integration, flux, project folders, publication fix and runner checks passed. |
| `Runs/4352bfcfbd1e` | 6 / 2 / 0 | Stage 16 interpolation, display files/rendering, integration, extended checks and cancellation passed. Earlier SPH probe and FITS template assertions failed. |
| `Runs/2165365f1d17` | 16 / 1 / 0 | Latest focused run: remaining restored checks, both M33 reference comparisons and SPH viewport passed. Stage 10b final still failed. |

Every listed run reached a final aggregate result. No further runs should be
started for this handoff. The runner closes its owned process trees after each
check. Poll the existing terminal sessions only if needed, not to rerun tests.

The latest focused run passed loading shortcuts, mapping refinements, queries
including save/reopen, renzograms/UI, histories, slice navigation, surveys,
M33 reference spectra/measurements, and the SPH viewport. Earlier numerical
passes covered FITS operations, coordinates, spectra/plots, catalogue transport,
maps, segmentation, voxel/heightfield geometry and worker containment.

## Outstanding failures and review

1. `check_stage10b_final.py`: latest failure `raised_min_live_high`. Its old exact
   UI soft-range assertion may conflict with accepted remembered-minimum rules.
   Step-size capping was already adapted. Inspect current `geometry.set_appearance`
   and `check_stage10b_minimum_range.py` before deciding whether this is another
   stale expectation or a production defect. Do not weaken it without evidence.
2. `check_stage16_fits_template.py`: assertion at about line 112, "FITS-only
   rendering produces changing JPEG frames with the default output location".
   Template rendering completed, but the combined size/change/location assertion
   failed. Inspect individual values and artifacts under `Runs/4352bfcfbd1e/s16-template/`.
   This has **not** been diagnosed as a test problem or production bug.
3. The SPH probe needed the maintained template and a 1600×1000 GUI window.
   Its capture is now restricted to the intended region, with settling matrices
   deferred. Latest numerical viewport checks passed in `Runs/2165365f1d17`.
   Screenshots from the new suite have **not yet been visually inspected**.
4. M33 historical MIRIAD reference checks run with `--m33-only`. Virgo comparisons
   need the original hash-matched `AGESVC1_Virgo_h3_p2.fits`, not the differently
   named supplied subset. Do not substitute that cube. Live providers, older
   interactive GUI reviews, historical backend/performance comparisons and
   omitted legacy fixtures need explicit exclusions or coverage-gap entries.
5. Review all current manifest dependencies and report contracts. Three early
   checks used assertions-only completion contracts. Verify these are deliberate.
   The new audit validator checks declarations but is not yet runnable.
6. Finish the baseline/current per-script inventory with reasons, replacement
   checks where justified, and explicit gaps. Preserve excluded scripts/evidence.
   Obsolete `check_viewer_blender.py`, `check_mapping_shell.py` and
   `check_stage10c_help.py` were restored to HEAD and excluded: their old centered
   geometry/scaffold/placeholder-help assumptions are superseded.
7. Write `docs/REGRESSION_SUITE.md` with commands, profiles, dependencies, coverage,
   exclusions and limitations. Add a short link in EVIDENCE_INDEX. Finish CURRENT
   and archive displaced historical context if necessary. Run the inventory audit,
   review changes, and run one final applicable suite after resolving failures.
8. Remove temporary migration helpers. Check no protected/evidence files changed.
   Commit only this task's files locally, excluding Rhys's Roadmap changes. No push.

## Resume commands

Use the existing external scientific Python and Blender. Example from this repo:

```powershell
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --list
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --checks stage10b_final
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --checks stage16_fits_template
```

The second command rebuilds its M33 fixture. The third includes the interpolation
fixture dependency and uses generated current-run artifacts. Never rerun against
retained evidence folders. The final background/full commands are the same runner
with `--profile background` or `--profile full`, but **do not start them until the
remaining test-maintenance work is ready**. Windows workers/GUI and Testing writes
may require normal tool escalation. No dependency reinstall is needed.
