# Phase 6, Stage 3C — bounded non-Qt Windows/Mint checks complete

**16 November 2026: complete for the bounded non-Qt Windows/Mint scope.**
The returned native report passed all nine worker launches, all 22 version pins,
48 exact map arrays and the accompanying library/levels/particle checks. Its
manifest hash matches the delivered bundle and all 188 files were verified by
the runner. No correction or repeat execution was needed on receipt.
The retained reproducible handoff is
`../Beta Release Testing/Packages/FRELLED_Linux_Stage3C.zip`, containing its runner,
source snapshots, pinned wheels and [instructions](INSTRUCTIONS.txt).
The full viewer, Qt and broader science workflows remain outside this completion.

The final ZIP is **86,918,070 bytes (82.89 MiB)**, SHA-256:

`4524c1ea28e4ca89137d5a924322ccb6cf69b39e349b167801670dc84d443fa1`

## Scope and contents

This batch follows the passing [Windows/Mint lifecycle checks](../stage3b/README.md).
It tests representative libraries and actual scientific workers through the
existing runtime-location service, child bootstrap and ownership backend.
It does not install the full viewer or exercise Blender's extension manager.

The bundle supplies **22 unmodified pinned wheels**, retaining Stage 1 versions
and excluding NumPy and all four Qt distributions. It requires stock NumPy 2.3.4
and OpenImageIO 3.1.13.1 from the selected Blender, matching the
[native baseline](../linux-handoff/BASELINE_2026-11-16.md). Core module origins are
checked. Pinned `packaging` 25.0 may come from Blender's identical stock copy or
the private site, with its origin recorded.

Ten Linux binary wheels were fetched from version-specific PyPI metadata,
matching recorded filenames, sizes and SHA-256 values. Twelve compatible pure
wheels were reused from the verified cache. All Linux wheel tags fit this
probe's glibc 2.31 baseline, and the scientific imports below now have native
Mint execution evidence. The full release's Qt floor and package pins have not changed.

There are also **163 maintained viewer Python files**, two test programs and a
manifest. No supplied FITS, blends, projects, settings or durable image repository
is included. A separate Windows harness uses the recorded Windows wheels.
[stage3c_bundle.py](../../../tools/stage3c_bundle.py) builds the archives outside
Git. [stage3c_runner.py](../../../tools/stage3c_runner.py) verifies every supplied
file before using isolated Blender to discover bundled Python. Its controller
syntax supports Python 3.8, without claiming native 3.8 execution. Worker tests
use bundled Python 3.13 regardless of the controller interpreter.

## Isolation and extraction

All outputs use a fresh `Beta Release Testing` job beside the runner. A bundle
inside Blender's distribution is rejected. Blender resources, temporary files,
XDG/AppData directories, Astropy configuration/cache and Matplotlib configuration
are redirected explicitly. Background Blender disables embedded scripts and
network mode. The library probe disables IERS downloads.

The preparer checks wheel hashes and rejects traversal paths and symlinks.
Wheel roots and purelib/platlib data use a private import site. Other data is
retained under job-owned directories, without installing headers, man pages or
command wrappers into Blender. The Linux set has one such entry: fonttools'
man page. This is private import-test extraction, not a complete installer.
No pip or prefix edit occurs. Extracted Linux libraries total about 250 MiB.

The site uses the expected managed-wheel location under the private extension
resource root. Workers use unchanged `worker_command()` and `ProcessTree` APIs.
The driver checks that child work preserves Blender's existing import state.
Windows keeps its kernel cap and Linux retains its monitored process budget.

## Actual local checks

The final Windows run used the separate Stage 2 Blender 5.2.1 at
`Stage3C/FRELLED_Windows_Stage3C_Harness/Beta Release Testing/stage3c-6icz4ro9`.
All nine worker launches passed:

| Check | Windows result |
| --- | --- |
| Versions and origins | All 22 pins matched. Required stock/private roots, isolated child and no `bpy` verified |
| Library operations | FITS/Pillow roundtrips, SciPy filter, scikit-image contours/surfaces and HEALPix passed |
| Headless Matplotlib | Agg PNG generated without Qt |
| Actual exporter | 12 maps each in PNG8, PNG16, TIFF32 and EXR32. All 48 arrays exactly matched expected oriented values |
| Parallel PNG16 | Maintained spawn/export route completed with two requested workers |
| Actual levels worker | Automatic levels and celestial-WCS status passed |
| Actual particle worker | Exact two-row text and 59-finite-voxel FITS results passed |
| Scalar scratch | Removed after completed exports |
| Blender import state | Existing path/module identities retained. Probed libraries stayed in children |
| Preservation | Normal preference enumeration/hashes and 40 selected test-Blender metadata files matched |

The final Linux ZIP passed CRC checks and all **188 file hashes** matched its
manifest. Its runner/check programs equal the tested source. No Linux binary
was loaded on Windows. Final process enumeration found no test-installation
processes. This task changed only test tools/docs. Runtime science code, UI and
blends were untouched. No completed extension lifecycle, broad regression or
benchmark suite was repeated.

Evidence: [Linux ZIP receipt](evidence/linux-x64-bundle.json),
[manifest](evidence/linux-x64-manifest.json),
[download receipts](evidence/linux-x64-downloads.json),
[Windows receipt](evidence/windows-receipt.json),
[library checks](evidence/windows-library-checks.json),
[map verification](evidence/windows-verify-checks.json),
[preservation](evidence/windows-preservation.json) and [logs](evidence/logs).
Wheels, ZIPs, libraries and generated products remain outside Git.

## Native Mint result

Rhys returned [LINUX_STAGE3C_REPORT.txt](evidence/LINUX_STAGE3C_REPORT.txt) from
Mint 20.2 x86_64, kernel 5.4.0-132 and glibc 2.31. The controller used conda-forge
Python 3.13.13. Worker execution used Blender's separate bundled Python 3.13.13.
The observed module origins match the intended stock/private roots, rather than
the controller's environment.

| Native check | Actual result |
| --- | --- |
| Bundle identity | Delivered manifest hash matched. All 188 files verified |
| Current source identity | Runner, checks and all 163 viewer snapshots still match the recorded hashes |
| Versions | All 22 pinned distribution versions matched |
| Library operations | FITS/Pillow roundtrips, SciPy filter, contours/surfaces, HEALPix and headless Agg plotting passed |
| Maintained exporter | All 48 arrays exact: 12 each in PNG8, PNG16, TIFF32 and EXR32 |
| Parallel PNG16 | Two spawned workers completed within the POSIX four-process budget |
| Levels | Automatic statistics and celestial-WCS status passed in a one-process worker |
| Particles | Exact two-row text and 59-finite-voxel FITS results passed |
| Isolation | Blender import state retained. Astropy/Matplotlib configuration and caches remained in the job |
| Preservation | Reported normal preferences and 36 checked stock-Blender metadata files unchanged |

All nine launches returned zero, with `passed: true` and no recorded failure.
The test job was outside Blender at
`/home/rhys/Programs/BlenderTests/FRELLED_Linux_Stage3C/Beta Release Testing/stage3c-il95tt4_`.
The [receipt](evidence/linux-receipt.json) records the original report SHA-256,
manifest identity and verified totals. The [structured worker results](evidence/linux-checks.json)
are retained separately. The report was treated as data, copied byte for byte,
and no commands from it were executed. No runtime source changed in this review.
No repeat of the completed baseline, lifecycle or science checks was needed.

This establishes the tested non-Qt import/I-O and worker subset on this Mint
machine. It retains the Linux monitored-budget distinction documented in Stage 3B.

## Remaining scope and next recommendation

This does not test parity on supplied astronomical cubes, full animations, GPU
display, catalogue/survey services, Qt windows, installed viewers or macOS.
Recommend a bounded Qt compatibility audit next, before changing versions or
support floors. The pinned Qt 6.11.2 wheels require glibc 2.34, while this machine
has 2.31. A matched compatible Qt candidate or a newer Linux test environment
needs a separate decision and native window checks. Official packaging, platform
launchers and working-folder integration remain later assignments.
