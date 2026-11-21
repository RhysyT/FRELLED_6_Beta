# Corrections found during the full regression run

21 November 2026. These changes affect regression infrastructure and fixtures.
No production application code or scientific tolerance was changed.

## `tools/run_regressions.py`, `regression_execute.py`, `check_regression_runner.py`

The first attempt exposed incomplete user-resource isolation. The runner now
uses the existing isolated-environment helper, the Blender wrapper asserts all
four user-resource locations, and the runner check exercises hostile inherited
paths. [Incident, recovery evidence and focused checks](ISOLATION.md).

## `tools/check_stage31_survey_backups_blender.py`

The offline worker substitution assumed the former `[python, script, ...]`
command. The current command includes `-I -B`, the private bootstrap and optional
managed dependency paths. The old substitution removed part of that bootstrap
and failed to import `worker_bootstrap`, leaving no result file.

The test now preserves the command and replaces only the worker payload after
the bootstrap's `--` separator. It still blocks network access and executes the
real survey worker, containment, cache, rollback and save/reopen assertions.
Focused run `979aabe8b6de` passed this entry and its fresh backup-cache prerequisite.

## `FRELLED 6/tools/check_advanced_edges.py`

This recently added check and `check_advanced_science.py` both used
`legacy/viewer-checks/advanced/tiny.fits`. The edge check wrote a 6×8×10 cube.
The science check expected its own 5×8×11 cube but deliberately reused an existing
file. The expanded full selection therefore compared unrelated fixtures.

The edge check now uses `viewer-checks/advanced-edges`, preserving the established
science check's output contract. Focused run `db697cfbcaa4` passed both entries
together, including exact exported-pixel equality and independent transfer
expectations. No exporter change or tolerance relaxation was needed.

## `FRELLED 6/tools/check_live_log_m33.py`

`volumes.update_group` now requires keyword-only `scene`, allowing lookup routing
to respect scene precision and component state. The old test call omitted it.
The call now supplies its existing test scene. This was the only such stale call
found in the tools search.

Focused run `aef416a0fe94` passed the M33 numerical and Eevee comparisons with the
existing tolerances unchanged. The production lookup is exercised for eligible
cases and opaque display retains its fallback path.

## `tools/check_particle_appearance.py`

The full run and an unchanged focused reproduction both terminated with native
access violation `0xc0000005`. The crash trace identifies `set_columns` at the
test's final schema-reset operation, after adding another particle component.
The test retained the first component's RNA reference across collection growth.

The test now retains its UID and reacquires the component from the current
collection after adding the second component. It also checks that the existing
column choices survived before resetting them. The production add operator
already acquires the newly added item directly and was not changed.

Two fresh background runs, `8b6ff153157e` and `bf82e6342d3b`, passed all assertions
after this correction. The original crash and failed reproduction are retained.
This supports the stale test-reference diagnosis without suppressing a native
error or removing the save/reopen/schema-reset coverage.
