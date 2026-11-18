# Phase 6, Stage 3L — dependency checks before installed startup

[Stage 3L's native result](NATIVE_RESULT_2026-11-18.md) now passes all 143 assertions.
Its report records safe refusal, preservation and successful restoration/reopen.
The remaining Stage 3 closeout scope is listed in that assessment. Original
handoff details below retain the experiment's history.

[Stage 3K's native assessment](../stage3k/NATIVE_RESULT_2026-11-18.md) passes
163 assertions. **Windows and native Mint Stage 3L passed 143 assertions.**
Stage 3 remains open. This batch adds a dependency check before
the installed launcher starts Blender, with a controlled missing-package test.

## Implementation and boundary

The installed branch of [launch_profile.py](../../../FRELLED%206/launch_profile.py)
starts the selected Blender's bundled Python with `-I -B`, using the existing
child-only worker bootstrap to add the managed scientific site. The
[installed_dependencies.py](../../../FRELLED%206/installed_dependencies.py) probe
checks the installed lock's versions and imports core FITS/scientific modules.
Its 22-package lock is generated from the same verified Stage 3C selections when
the experimental extension is built. Ordinary source launches skip this branch.

Missing metadata, wrong versions and scientific import failures return a failed
probe. The launcher records a failed launch receipt, names the package/problem
and explains that reinstalling the extension in this profile should restore its
packages. The expected failure exits nonzero without a Python traceback in the
launcher console. The main Blender GUI/file load is after this check. The probe
has a 45-second timeout and writes no project or dependency files itself.

This handles dependency readiness before GUI startup. It does not roll back an
unexpected error midway through Blender class/handler registration, repair damaged
packages automatically, or validate every optional feature. Timeout/OS-level
exception presentation remains a separate limitation. Qt is excluded and remains
experimental. There is no system Python, preference or scientific-algorithm change.

## Controlled test

The runner installs a new isolated managed non-Qt profile, then starts and saves
an empty viewer. It stops all owned GUI processes before temporarily moving
exactly SciPy's metadata directory into a quarantine directory inside the same
new test job. Both paths are resolved and checked beneath the owned job before
the move. The actual generated launcher must refuse with nonzero exit, identify
SciPy in its failed receipt, and leave project/launcher/workspace bytes unchanged.
The quarantined directory is restored in a `finally` block.

The test then reopens through the original launcher. Successful dependency
receipts must record all 22 pins checked. The restored viewer must retain its
marker/profile/keymap/workspace, managed libraries and active runtime. The
existing cycle/removal checks finish the new profile. No earlier profile or old
private scientific site is altered. Source metadata is read only for preservation
comparison. The test-only observer injects no scientific path.

The initial Windows r1 integration passed. The final r2 changes the expected
failure output to plain text, avoiding raw JSON/traceback output. Its focused
run repeats only the integration needed to validate that final error route.
No completed FITS, Qt, capacity or full regression suite is repeated.

The final Windows job is `Stage3L/Jobs/l-w_l3hgiy`: 46 first-start, four expected
refusal, 44 restored-reopen, 25 cycle and 24 removal assertions. The
[summary](evidence/summary.json), [full report](evidence/WINDOWS_STAGE3L_PREFLIGHT_REPORT.txt)
and [refusal log](evidence/missing-dependency.log) retain the evidence.
The failed receipt names SciPy, the console has no traceback, and there is no
file-load message in that failed invocation. Both GUI trees and the failure tree
exited empty. Preferences, 88 metadata files and bundles were unchanged. No test
processes remained. All 220 Linux/Windows harness files match.

## Handoff

The Linux package is
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3L_Preflight_r1.zip`,
795,876 bytes (about 777 KiB). SHA-256:
`24c939cee177b5a0c8b95a207b88a958682c54f561379644aed74e51a0adcd9c`.
All 221 ZIP members passed CRC/hash verification. It has a stage-named root.
No wheels or science data are duplicated in this transfer ZIP. It reuses the
verified Stage 3C wheel folder.

To run it, extract beside retained `FRELLED_Linux_Stage3K_Update_r1` and
`FRELLED_Linux_Stage3C`, keeping all earlier jobs/dependencies. From the new folder:

```sh
python3 RUN_PREFLIGHT_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

No clicks/downloads are needed. Return `LINUX_STAGE3L_PREFLIGHT_REPORT.txt`,
`first-viewer.png` and `reopen-viewer.png`. [Instructions](INSTRUCTIONS.txt)
describe optional earlier-folder arguments. Native Mint remains pending.

The [Installation Roadmap](../../../Installation%20Roadmap.md) now records
Stages 3H–K and this next batch. Stage 4 should follow Stage 3 closeout rather
than being marked ready from empty-viewer lifecycle evidence alone. Targeted
installed scientific/animation entry points and an explicit disposition of
activation failures and remaining platform checks are still needed.
