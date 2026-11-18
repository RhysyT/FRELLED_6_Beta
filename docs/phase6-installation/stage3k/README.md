# Phase 6, Stage 3K — update and reinstall preservation

**Windows and native Mint passed all 163 assertions.** See the
[native assessment](NATIVE_RESULT_2026-11-18.md). The next bounded batch is
[Stage 3L dependency preflight](../stage3l/README.md).
The original native handoff below is retained as reproduction history.
[Stage 3J's native result](../stage3j/NATIVE_RESULT_2026-11-18.md) passes all
137 managed-dependency assertions. This batch tests replacement of an installed
experimental extension and recovery of its project after removal/reinstallation.

## Scope and construction

The [builder](../../../tools/stage3k_bundle.py) snapshots the existing installed
viewer harness. The [runner](../../../tools/stage3k_runner.py) uses a new isolated
profile and the unchanged 22 Stage 3C non-Qt wheels. It constructs two experimental
versions with identical scientific code/dependencies: version `0.0.1` carries a
`baseline` wrapper marker, and `0.0.2` carries `updated`. No production viewer
source, algorithm, accepted pin, external setup or existing profile changes.

The baseline installs through Blender's extension manager, starts and saves an
empty project. The test then builds/validates the second version and uses
`extension install-file -e` to replace the installed package at the same location.
A fresh GUI process executes the original saved launcher. The observer verifies
the new build marker from the loaded extension module, managed origins/pins and
restored project state. This prevents a successful reopen from merely proving
that the old build remained loaded.

The extension is then removed, a fresh process checks absence, and version
`0.0.2` is reinstalled. Another fresh GUI process uses the same original launcher.
An owned worker checks managed imports on baseline start and after reinstall.
The observer never supplies a scientific import path.

The saved project, generated launcher, `workspace.json` and a retained working
file are hashed after the baseline save. Their exact bytes must remain unchanged
before and after both later GUI phases. Project/workspace marker restoration
and retained jobs are also checked through the viewer APIs.

## Actual Windows checks

The final job is `Stage3K/Jobs/k-kiy5_x9o`, Windows harness r1:

- **46 baseline assertions:** installed startup, marker, managed packages,
  worker ownership/discovery and supported project save.
- **45 updated assertions:** replacement marker, original-launcher reopening,
  managed packages and project/profile byte preservation.
- **24 removal assertions:** registration/extension and managed metadata absent
  on a fresh start, with stock packaging retained.
- **48 reinstalled assertions:** updated marker, original-launcher reopening,
  managed worker imports and the same protected bytes retained.

The [summary](evidence/summary.json), [full report](evidence/WINDOWS_STAGE3K_UPDATE_REPORT.txt)
and [receipt](evidence/receipt.json) retain the results. A separate final disk
check confirms all four hashes and reads installed manifest version `0.0.2`.
The three GUI trees exited empty. Preferences, 88 checked stock/old-private-site
metadata files and predecessor bundles were unchanged. No test processes remained.
The final experimental extension stays installed only in this new disposable
profile, with its observation startup module disabled after the final GUI check.

The updated-viewer screenshot was reviewed and shows expected FRELLED panels.
All three Windows screenshot PNGs are byte-identical, consistent with the unchanged
empty layout. Build-marker/API checks establish which code was active. The images
do not establish scientific rendering or animation behaviour.

Windows removal again logs loaded native-file deletion warnings. The intervening
fresh removal-check process and later reinstall/start passed. This retains the
restart boundary established in Stage 3J. No manual deletion or wheel rewrite
was used. No completed FITS, Qt, capacity, lifecycle-only or full regression suite
was repeated. Only the lifecycle transitions needed to create/update/reinstall
this fresh fixture were exercised.

## Native Linux handoff

The package is `../Beta Release Testing/Packages/FRELLED_Linux_Stage3K_Update_r1.zip`,
792,840 bytes (about 774 KiB). SHA-256:
`e03631d4783c191e0187c089d1f3a84a705cd7c97db9a8f2a5429b8afb9d3599`.
All 220 ZIP members passed CRC/hash verification. All 219 harness files match
Windows, with platform-specific wheel selections recorded separately. It extracts
under the stage-named `FRELLED_Linux_Stage3K_Update_r1` directory.

To run it, extract beside retained `FRELLED_Linux_Stage3J_Managed_r1` and
`FRELLED_Linux_Stage3C`, keeping earlier jobs/dependencies. From the new folder:

```sh
python3 RUN_UPDATE_TEST.py /home/rhys/Programs/blender-5.2.1-linux-x64/blender
```

No clicks/downloads are needed. Return `LINUX_STAGE3K_UPDATE_REPORT.txt`,
`first-viewer.png`, `updated-viewer.png` and `reinstalled-viewer.png`.
[Full instructions](INSTRUCTIONS.txt) describe optional predecessor locations.

## Stage 3 closeout boundary

The basic install/start/save/reopen/remove path now has native Windows/Mint
evidence. Update/reinstall adds another concrete lifecycle boundary, but the
test markers are not a user-facing updater or a migration policy for future
scientific schema changes. Fixed installation/profile/Blender paths remain.

Before closing Stage 3, missing-dependency/activation-failure handling and targeted
installed science/animation entry points still need attention. Qt/native-library
release policy remains experimental. Native-dialog, broader GPU/Mac scope must
be either tested or explicitly deferred. No automatic authorisation for every
remaining platform experiment is inferred from this list. Licensing/notices,
distribution packaging and RTD remain later Phase 6 work.
