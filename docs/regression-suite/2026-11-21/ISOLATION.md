# Regression resource-isolation correction

21 November 2026. The first full-suite attempt was stopped after its first two
entries passed. Its `production_lookup` log showed Blender trying to remove
managed wheels under the normal user extension resource directory. The final
site-packages directory was empty. The incomplete run `8b512ec4079f` is not a
clean full-suite result.

## `tools/run_regressions.py`

The old runner set `BLENDER_USER_CONFIG` but inherited other Blender user-resource
locations. That was insufficient after an extension had been installed in the
ordinary profile. Registration/save/reopen can trigger Blender's wheel
synchronisation even with factory startup.

The runner now uses the existing `launch_profile.environment` helper to create
and select all resource, application-data, cache and temporary directories under
the disposable run. It retains its historical `run/config` contract, explicit
FITS input override and ordinary source-save/reopen semantics. It does not set
the installed/profile-launcher identity for source checks.

## `tools/regression_execute.py`

Before importing viewer code, Blender checks now assert that CONFIG, SCRIPTS,
DATAFILES and EXTENSIONS all resolve to the explicitly selected directories.
Windows extended-path prefixes are normalised through the existing helper.
The wrapper adds the source directory explicitly because Blender does not use
the supplied PYTHONPATH by default. The first verification attempt caught this
missing import path and failed before executing either lookup checker.

## `tools/check_regression_runner.py`

Added a hostile-inheritance check: ordinary extension/profile paths must be
replaced by existing directories inside the disposable root. Explicit FITS input
selection and ordinary source-session semantics are also checked.

The corrected focused verification `c29e72d320be` passed `suite_runner`,
`production_lookup` and `lookup_refinements` (three entries, zero failures).
The preceding import-path failure remains in `9525cee423e8`. Both are retained
under `../Beta Release Testing/R2/Runs/`. The full suite was then restarted from
the beginning in a new R3 run.

## Observed effect and recovery evidence

The [incident receipt](isolation-incident.json) records the affected normal
dependency directory and recovery evidence. All **301 installed FRELLED package
files**, including all **24 wheel archives**, matched the retained Windows
beta.1 setup ZIP byte for byte. The installed beta.1 correctly predates the new
lookup module. Its absence there is not file loss.

The development runtime and viewer template had no Git changes, and its bundled
Python successfully imported NumPy, SciPy, Astropy, scikit-image, PySide6 and
OpenImageIO from its own separate scientific installation. Normal configuration
files remained present. Rhys independently checked that “User Stuff” looked
intact. There was no pre-incident snapshot of all personal files, so complete
preservation is not claimed.

The removed generated dependency files are recoverable from the retained wheels.
The ordinary extension's dependency preparation has not been repaired or tested
by this task. No manual reinstall, system-Python change or preference rewrite
was performed. A post-incident snapshot of 306 package/configuration files is
retained for comparison after the corrected suite.

The [final comparison](preservation.json) found all 306 post-incident files
unchanged after the full run and focused reruns. It does not establish the
pre-incident state or restore the cleared generated dependency directory.
