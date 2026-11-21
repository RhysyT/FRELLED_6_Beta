# Full regression and focused corrections — 21 November 2026

**All 178 maintained entries have passing results**, after four test-code
corrections. The separate offline browser check passed **24 assertions**.
No production application code or scientific tolerance changed. Windows and
Linux release ZIPs were not rebuilt. Gallifrey review remains pending Monday.

This is a completed full selection plus focused corrections, **not a clean
single 178-entry full-profile pass**. The original aggregate is preserved:
**174 passed, four failed, zero blocked**. Each failed entry then passed a fresh
focused run. The edge-case fixture owner was also rerun alongside its affected
science check. All 178 selected check-script hashes match current source in the
[resolved evidence](resolved-results.json).

## Run and evidence

- Full run: `d25d73a59069`, `--profile full`, approximately **35 minutes 53 seconds**
  (not a benchmark). [Original full aggregate](full-results.json).
- Source checkpoint: `5f80dc0`, with the resource-isolation correction already
  present in the working tree. Subsequent test corrections and reruns are
  recorded individually. The dirty flag also includes Rhys's existing edits.
- Environment: established Windows Blender 5.2.1 LTS and its scientific Python.
  No dependency installation or Blender reinstall was performed.
- Selection: 178 entries from 170 scripts, with all 576 tools accounted for by
  the static inventory audit. The [preflight](PREFLIGHT.md) records selection
  changes and exclusions.
- [Resolved results and output accounting](resolved-results.json) identify which
  run supplies each passing entry. [Assertion reports](checks/) retain the
  selected JSON reports. [Focused aggregates/logs](focused-results/) and
  [initial failures/crash trace](initial-failures/) preserve the follow-ups.
- [Browser result](browser-checks.json): 24 assertions, zero JavaScript errors,
  using the fresh full-run HTML fixture in headless Edge.

Runtime logs, generated projects and remaining output stay under
`../Beta Release Testing/R3/Runs/d25d73a59069/`. R2 retains focused runs and R1 the
interrupted attempt. The combined new output is approximately **485 MB**, below
the 5 GB alert threshold. The ordinary forecast was 230 characters. The longest
actual path was 255 characters in the deliberately constructed, passing
publication-path boundary fixture.

## Test corrections

The [file-by-file correction report](FIXES.md) records:

| Check/file | Failure and correction | Fresh result |
| --- | --- | --- |
| `check_stage31_survey_backups_blender.py` | Old worker-argument substitution bypassed the current bootstrap. Substitute only its payload. | Passed with prerequisite in `979aabe8b6de` |
| `check_advanced_edges.py` / `advanced_science` | Shared `tiny.fits` path held different cube shapes. Give the edge check a separate output folder. | Both passed together in `db697cfbcaa4` |
| `check_live_log_m33.py` | Missing current `scene` keyword argument. Supply the existing scene. | Passed in `aef416a0fe94` |
| `check_particle_appearance.py` | Native crash from retaining an RNA item reference across collection growth. Reacquire by UID before the schema reset. | Passed in two fresh processes, `8b6ff153157e` and `bf82e6342d3b` |

Expected scientific arrays and render tolerances remain unchanged. The passing
full entries include production lookup/domain/fallback checks, encoding and
precision, storage, maps, coordinates, regions, spectra, queries, actual animation
workers, rendered component/multivolume comparisons, particle/vector lifecycle
and native viewport cases.

## Isolation incident and preservation

The first attempt had insufficient isolation beyond `BLENDER_USER_CONFIG`.
Blender cleared the normal generated extension dependency directory. That run
was stopped and is [retained separately](interrupted-results.json), not counted
as clean regression evidence. The [incident report](ISOLATION.md) describes the
runner/wrapper correction and its focused verification.

All **301 installed FRELLED package files**, including **24 wheel archives**,
matched the retained Windows setup ZIP. The removed generated dependencies are
recoverable from these wheels. Development source/template had no Git changes,
and its separate scientific Python imported the inspected dependencies normally.
Rhys independently confirmed that “User Stuff” looked intact.

After the correction, all **306 post-incident package/configuration hashes**
remained unchanged. [Preservation result](preservation.json). This is not a
pre-incident snapshot of personal files. Normal extension dependency preparation
has not been restored or tested here. No system settings, durable image assets,
supplied FITS inputs or normal preferences were intentionally changed.

## Visual inspection and limits

Inspected the fresh [loading viewport](loading.png), [flight display](flight.png),
[SPH foreground-depth case](sph-depth.png) and [exported M33 figure](figure.png).
The SPH screenshot shows the sharp green foreground particle occluding the red
halo, consistent with its numerical assertions. The figure retains labels,
axes and its colour bar. These are representative checks, not inspection of
every generated image or a new review of the accepted interface styling.

The maintained [acceptance scope](../2026-11-13/ACCEPTANCE_SCOPE.md) still applies.
No live-service sweep, installation matrix, new performance benchmark, capacity
stress test or 8k image cube was run. Native Gallifrey/GPU and fuller manual
testing remain separate. No publication or push was performed. Next: Rhys's
documentation work and the requested release-package rebuild when resumed.
