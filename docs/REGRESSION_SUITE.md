# Maintained regression suite

The suite reviews **all 293 Python scripts in the `phase-2-complete` baseline**
under `tools/` and `FRELLED 6/tools/`, alongside later tools. It currently schedules
**191 entries from 182 distinct scripts**, including **85 baseline scripts**.
The second basic-query invocation verifies its saved settings in another process.
The [per-script inventory](regression-suite/inventory.json) accounts for all
664 current Python/PowerShell tools. It records each purpose, disposition,
exclusion reason and related maintained checks. Related checks do not imply
identical coverage of an excluded scenario.

The maintained selection is [regression_manifest.json](../tools/regression_manifest.json).
Historical scripts, experiments, benchmarks, reference logs and blends remain
in place. A retained script is not automatically safe to run directly. Some
excluded tools intentionally write templates or earlier evidence directories.

## Run it

Run from this checkout on Windows using the installed Blender scientific Python:

```powershell
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --profile background
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --profile full
```

| Selection | Entries | Requirements |
| --- | ---: | --- |
| `--profile science` | 29 | Bundled scientific Python, offscreen Qt, supplied FITS inputs, Windows workers and Blender for the shutdown observer |
| `--profile background` (default) | 148 | Above plus Blender API checks. Eevee checks still require working graphics |
| `--profile full` | 191 | Above plus a Windows desktop for automated viewport/animation checks |

Background means that a Blender window is unnecessary for that entry. It does
not imply a GPU-free test. Full runs open task-owned Blender windows and close
them automatically. Avoid other demanding graphics tasks during this profile.
No benchmark timings or responsiveness claims are inferred from test durations.

Inspect the selection or run a feature with its prerequisites:

```powershell
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --profile full --list
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --checks flux_results_export
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/run_regressions.py --checks stage21_sph_viewport
& '../blender-5.2.1-windows-x64/5.2/python/bin/python.exe' -B tools/audit_regressions.py
```

Explicit check IDs override the profile selection. Prerequisites are always
included, so an individual invocation rebuilds its own fixture rather than
depending on whichever old blend happens to exist. Unknown IDs, duplicate IDs
and dependency cycles fail validation. Exit code zero means every selected entry
passed. A failed prerequisite blocks dependants and makes the run unsuccessful.
Missing inputs, missing/malformed/failed result files, exceptions, nonzero child
exits and timeouts are failures, not silent skips.

## Environment and outputs

Defaults use the existing adjacent `blender-5.2.1-windows-x64` distribution and
its `5.2/python/bin/python.exe`. No installation is performed. Optional variables:

| Variable | Meaning |
| --- | --- |
| `FRELLED_BLENDER` | Full path to the development Blender executable |
| `FRELLED_TEST_PYTHON` | Full path to its ordinary scientific Python interpreter |
| `FRELLED_TEST_DATA` | Folder containing the required supplied FITS files |
| `FRELLED_WORK_DIR` | External disposable root, following `viewer/work_paths.py` |

The default inputs folder is `../User Stuff/FITS Files/`. Applicable checks read
`M33.fits`, `AGESM33_Smaller.fits`, `NGC2903_CO_21_p2_SN.fits` and
`AGESM33_Smaller_SoFiaMask.fits`. These remain external, read-only inputs. The
suite also generates small deterministic FITS fixtures and the existing
10,000-particle/100-frame synthetic sequence. It never creates an 8k image cube.

Each invocation creates a new `Runs/<12 hex digits>/` using the established
work-path helper. The runner defaults to `../Beta Release Testing/R4/`.
`FRELLED_WORK_DIR` can select another disposable root. An override inside the
installation is rejected. Its contents:

- `results.json`: aggregate statuses, source/manifest hashes, revision, dirty-tree
  flag, durations, logs and result-report paths. Updates are atomic.
- `logs/`: complete per-entry stdout/stderr and successful entry-point markers.
- `config/`, `temp/`: isolated Blender preferences and temporary files. Specialised
  workers may create their own isolated subfolders.
- `legacy/`: rebased historical output layout, allowing declared dependencies to
  find freshly generated products. Other named folders hold current checks.
- Project-owned `Assets/`, analysis products, saved viewers and screenshots.

The runner asserts the configuration location before importing viewer code and
disables preference autosaving. Scripted saves use `viewer.saving.save_project`.
Processes are owned by Windows job objects. Finishing, failing or timing out a
check closes that check's contained children. A hard interruption can leave a
partial aggregate report; absence of a final successful report is not a pass.

The short run prefix avoids making ordinary project paths exceed Windows limits.
It is not general long-path support. Project assets must never be removed as
cache cleanup. After Blender/workers have closed, an entire unwanted suite run
may be removed as disposable test data. The runner never cleans earlier runs or
retained evidence. Review wanted projects before discarding them.

## Coverage

| Area | Maintained coverage |
| --- | --- |
| FITS and export | Exact small arrays, scaling/BLANK/NaN/Inf, extensions/compression/singletons, percentile levels, PNG orientation and encoding, sparse coverage, serial/parallel pixel agreement, worker failures/cancellation/owner exit |
| Storage | Immutable project exports, index loss/mismatch/corruption, cross-project reuse, Save As/Save Copy, project movement, managed products and collision preservation |
| Display geometry | Unit voxels, sparse 2D playback, projection switching, UV/image preservation, both viewing directions, heightfield functions/I/O/recovery, independent multi-volume settings and paired component rendering |
| Rendering | Independent CPU compositing for native multi-volume/component stacks, channel-labelled images and M33 live transfer values versus Eevee pixels. Direct GPU defaults, mode returns, six intensity methods, velocity, failure handling, editing, depth and figure/animation exports |
| Coordinates and regions | WCS sky/spectral conventions and inverses, rotated/wrapped/missing/degenerate headers, main/region/physical axes, navigation/slice locking, stretch, region topology/visibility/ownership and persistence |
| Scientific maps | Flux/peak/moments, contours, renzograms, isosurfaces, supplied-mask segmentation, colour bars, typography, regeneration/rollback, resource cleanup and offline survey alignment |
| Analysis | FITS masks/cubelets/header editing, editable flux voxel maps, independent flux sums, ASCII result snapshots/export, operation histories and project routing |
| Spectra | Synthetic extraction, baseline fitting/clipping, smoothing, position/line measurements, masking, Quick/Full products, plots/offscreen Qt, failures/cancellation/renaming/reopen, M33 historical reference comparisons |
| Catalogues | Offline query footprints/filtering, ADQL rules, exact integer/masked table serialization, portable HTML downloads, suppression, markers, cached results, mocked TAP retry/async/cleanup and UI save/reopen |
| Figures and animation | Fonts/annotations, region visibility, cameras/export/clip precedence and transforms, recording, interpolation, external display files and templates, worker cancellation/failure/relocation, actual GPU output and Timeline navigation |
| Particles and vectors | N-body/SPH readers, coordinates/radii/colours, static and variable-count sequences, runtime lifecycle, saved state, SPH radial profile/opacity/depth/overlap/playback/undo. Static regional vectors and animated component overlays, anchor filtering/suppression, stretch, history, ownership, GPU appearance, shared playback, undo/redo and reopen |

Assertions are executed from authoritative external source. They are not replaced
with stubs to obtain a green suite. Offline service checks deliberately mock
transport boundaries. Synthetic expectations and historical comparison tolerances
are retained where applicable. Two entries (`catalogue_html` and
`catalogue_conditions`) use assertion-only completion because their assertions
directly verify the generated HTML or Blender state; the rest require JSON
result artifacts as well. Aggregate entry counts are not assertion counts.

The [final three focused checks](regression-suite/2026-11-13/FINAL_CHECKS.md)
add single-plane/activation rollback, automatic worker selection and actual Blender
exit during export. Their 35, 29 and 5 assertions passed without application changes.
The clean 173-entry full run predates these additions. The
[21 November shader preflight](regression-suite/2026-11-21/PREFLIGHT.md) adds the
self-contained production lookup and colour-state checks and accounts for newer
packaging/prototype tools without scheduling installation sweeps. The expanded
178-entry profile was subsequently run as one complete selection on 21 November:
174 passed, four failed, zero blocked. The four failures passed after test-code
corrections and focused reruns. [Full run and resolved evidence](regression-suite/2026-11-21/README.md)
record all 178 current passing entries and 24 browser assertions without claiming
a clean single full-profile pass. No regression entries ran during the preflight.

The [8 December source review](regression-suite/2026-12-08/README.md) revisits all
maintained entries for output/resource safety and current renderer assumptions.
It adds a fresh M33 GPU fixture and eleven native GPU checks, makes the affected
Eevee tests explicit about their renderer, and corrects trusted GUI startup and
counted-failure handling. Only affected checks and necessary fixtures are run
during that review. It does not establish a new full-profile pass.

The maintained `gpu_reductions` invocation runs only the independent numerical
section of `check_intensity_shading.py`. It checks 270 reduction combinations
against NumPy and finite masks against generated FITS files, then exits before
the historical viewer integration. `gpu_opaque_perspective` also requires the
existing Standard/Maximum depth comparisons using `FRELLED_REQUIRE_DEPTH=1`.
Their scientific expectations and tolerances are unchanged.

The [8 December full run and focused repairs](regression-suite/2026-12-08/full-run/README.md)
record the 191-entry run (184 passed, five failed, two blocked), corrections to
stale test setups and an unattended GPU-preview repair. Focused follow-ups account
for passing results for all 191 entries with matching current entry-source hashes.
The original aggregate is retained. The full profile was not repeated after
those repairs.

The [9 December closing-warning follow-up](release-candidate-2026-12-09/closing-warnings/README.md)
extends `advanced_edges` to cover a native panel removed before viewer teardown,
original panel callbacks and another enable/disable cycle. Its 42 assertions
pass after the small shutdown guard. The complete profile was not repeated for
this cleanup-only change.

## Exclusions and remaining gaps

The inventory describes coverage and historical migration decisions. Exclusion
does not itself create an acceptance requirement. Rhys's
[13 November scope decisions](regression-suite/2026-11-13/ACCEPTANCE_SCOPE.md)
supersede older outstanding-work descriptions. Excluded scripts remain preserved.

- **Superseded or duplicate:** early centred geometry, old export-dependent live
  logs, unimplemented panel scaffolds, fixed placeholder-help snapshots and
  wrappers that only rerun another check into a different folder. Current tests
  exercise the accepted contracts. Rewriting a historical wrapper is unnecessary.
- **Benchmarks/prototypes:** older backend comparisons, memory/orbit/FPS studies,
  reusable 8,000-plane masters and Phase 4 feasibility experiments. No settled
  performance experiment was rerun.
- **Live services:** public TAP/catalogue/survey/browser endpoint checks are
  excluded from deterministic runs. Expected behavior when available is already
  established. Rhys does not require retesting availability. Mirrors address
  changing availability, which another test cannot guarantee permanently.
- **Unavailable reference:** original Virgo MIRIAD comparisons require the
  hash-matched `AGESVC1_Virgo_h3_p2.fits` and some old saved products. The supplied
  differently named subset is not substituted. Both maintained reference checks
  explicitly select `--m33-only`, including the expected pathological fit rejection.
  Rhys's [new Virgo/original-mbspect pair](regression-suite/2026-11-13/VIRGO_COMPARISON.md)
  shows very close spectra and small fit differences. The bounded report records
  the known solver/covariance differences without claiming exact parity.
- **Rendered axes:** the older six-face automated scenario remains excluded.
  Rhys confirms axes behave exactly as expected, closing that manual concern.
- **Development-era compatibility:** adoption of old saved projects is not
  required. Revisit compatibility policy if needed after beta release. Other
  historical exclusions do not automatically become acceptance work.
- **Hardware and UX:** other-machine/GPU coverage and broader UX feedback belong
  to beta release. Rhys's practical interaction checks are satisfactory so far.
  Request manual testing only for a specific identified interaction. Old
  specialised UI reviews remain outside the maintained automated profile.
- **Performance:** long playback and capacity stress tests are not required.
  Typical-use benchmarks belong to Phase 6. A full NGC2903 display import remains
  excluded, with numerical coordinate/spectrum/flux coverage already present.
- **VR:** Rhys confirms basic functionality and will investigate further testing.

## Maintenance

Add a manifest entry with a stable ID, runtime, profile, dependencies, timeout and
required report. Output locations must resolve under the fresh run. Add a row to
the inventory for every new tool, including utilities and intentionally excluded
checks. The audit runs before suite execution and rejects unreviewed/removed
scripts and inventory/manifest disagreement, helping prevent silent omissions.

Check an old assertion against current accepted behaviour before changing it.
Record substantive contract adaptations in the validation report. Avoid raw
low-level Blender saves and hard-coded example output paths. Do not rerun the
one-time migration helpers from the interrupted work; they were removed.

The [validation report](regression-suite/README.md) records the restored 118-entry selection. [Stage 22](phase4-particles/stage22/README.md) records the two added entries and focused regression runs. These focused runs do not establish a new full-profile pass.
The [12 November 2026 report](regression-suite/2026-11-12/README.md) records the
173-entry full run and focused harness corrections: initial checkpoint outcomes
were 162 passed and 11 failed, with none blocked. The separate browser check
passed 24 assertions.
Subsequent corrections and focused results are recorded in
[small fix batches](regression-suite/2026-11-12/FIXES.md).
The [13 November repeat](regression-suite/2026-11-13/README.md) then passed the
fresh full profile: **173 passed, zero failed or blocked**, plus **24 passing
browser assertions**. No application or test changes were needed in that repeat.
The validation reports record actual runs, test
adaptations, the confirmed production fix and visual inspection. The earlier
[shutdown handoff](REGRESSION_HANDOFF_2026-10-26.md) is historical work-in-progress
context, not the current run instructions.

Stage 27 replaces the maintained `asset_store` and `phase3_projects` implementations
with shared-storage checks and adds `stage27_management_gui`. The earlier scripts
remain as superseded historical evidence. All runner processes receive isolated
image-repository and management-settings paths.

The 12 November 2026 inventory update adds the recent loading, recreation and
Stage 31 checks, including native project prompts and casual analysis. Optional
live modes are not selected. The companion
`tools/check_stage31_table_display.cjs` browser check is run separately against
the freshly generated `stage31_table_display` fixture, using bundled Node,
Playwright and headless Edge. It is not included in the 173 Python/Blender entries.
